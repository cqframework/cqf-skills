#!/usr/bin/env python3
"""Audit an IG template folder against the trusted template rules.

Usage: python audit_template.py TEMPLATE_DIR [--json]

TEMPLATE_DIR is the folder you publish as the template package (the one holding config.json and
package/package.json). Findings are printed as

    ERROR A04 scripts/ant.xml:52 rule 1: style="scripts/x.xslt" is relative ...

Checks (rule numbers are those of AUTHOR-RULES.md in HL7/ig-template-base2, 23 rules):
    A01  config.json: script, targets and otherScripts                         (rule 2)
    A02  every ant file is registered and lives in scripts/                    (rules 1, 2)
    A03  stylesheets are .xslt in scripts/; includes and imports too           (rule 3)
    A04  what a script runs or reads is named from ${ig.scripts}               (rules 1, 5, 6)
    A05  <exec> and <java>: fixed program, fixed arguments                      (rules 4, 6)
    A06  <loadproperties> of a generated file: names fixed, values escaped     (rule 8)
    A07  inline JavaScript in an ant file only joins strings, sets properties  (rule 9)
    A08  pre-process transforms: your own single-file .xslt                    (rule 12)
    A09  no Jekyll plugins or configuration, Gemfiles, symlinks, server files  (rule 13)
    A10  <get>: fixed URL (or a rule 11 download), gated on ig.networkprohibited (rules 11, 22)
    A11  stylesheets in scripts/ use no extension functions or side outputs    (rules 6, 12)
    A12  a value the publisher didn't set, in a path or written to a file      (rules 7, 10)
    A13  Liquid: IG values escaped, nothing in scripts, includes not from IG   (rule 14)
    A14  pages: no inline scripts; a script src is relative or an allowed host;
         fhir-publisher-scripts.js beside fhir-table-scripts.js               (rules 15, 16, 17)
    A15  no event handlers; the content security policy first in <head>       (rule 18)
    A16  no URL that runs script, <base>, srcdoc or data: frame; files that
         aren't pages: no xml-stylesheet, nothing untyped starting with <    (rule 19)
    A17  .js files: jsonify in front matter, no markdownify, no HTML inserted
         from data (innerHTML, .html()); no markdownify in data files        (rules 14, 20, 21)

The audit is static and errs towards reporting: a WARN is something to look at, not necessarily wrong.
It can't follow every way Ant builds a path, or see what a script does in the browser; a clean audit is
not a review (rule 23).
Exit status: 1 if any ERROR, else 0.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
import xml.parsers.expat
from dataclasses import dataclass, field
from pathlib import Path

XSL = "http://www.w3.org/1999/XSL/Transform"
SAFE_ROOT = "${ig.scripts}/"
# Properties a script may use to build a path or argument. Anything else may come from IG content.
FIXED_PROPS = {"ig.scripts", "ig.template", "ig.temp", "ig.root", "basedir"}
# Extension namespaces that let a stylesheet call code or write other files.
EXTENSION_NS = re.compile(r"^(xalan://|java:|http://xml\.apache\.org/(xalan|xslt)/java|"
                          r"http://xml\.apache\.org/xalan/redirect|http://exslt\.org/common/document|"
                          r"org\.apache\.xalan\.xslt\.extensions\.Redirect|http://saxon\.sf\.net/)")
REPLACEABLE = ("content", "includes", "layouts", "data", "translations", "config", "liquid")
JS_DANGER = re.compile(r"\b(eval|Function|load|loadWithNewGlobal|importClass|importPackage|Packages|"
                       r"Runtime|ProcessBuilder|exec|java\.)\b")
PROP_RE = re.compile(r"\$\{([^}]+)\}")
# A URL whose scheme and host are literal: a property may appear only after the first / of the path (A10, rule 11)
FIXED_HOST_RE = re.compile(r"^https?://[^/$@{}]+/")
# Attributes that name a file or folder a task writes, reads or lists (A12). <get> is A10's.
PATH_ATTRS = {
    "copy": ("file", "tofile", "todir"), "move": ("file", "tofile", "todir"), "mkdir": ("dir",),
    "delete": ("file", "dir"), "xslt": ("in", "out", "destdir"), "style": ("in", "out", "destdir"),
    "concat": ("destfile",), "zip": ("destfile", "basedir"), "unzip": ("src", "dest"), "echo": ("file",),
    "echoxml": ("file",), "replace": ("file", "dir"), "fileset": ("dir", "file"), "touch": ("file",),
}
# The publisher sets <target>.ig.source and <target>.ig.dest for each target it calls.
PUBLISHER_PROP_RE = re.compile(r"^[\w.\-]+\.ig\.(source|dest)$")
# Liquid (A13)
LIQUID_OUT_RE = re.compile(r"\{\{-?(.*?)-?\}\}", re.S)
ESCAPING_FILTER_RE = re.compile(r"\|\s*(escape|escape_once|url_encode|uri_escape|cgi_escape|xml_escape|"
                                r"slugify|size|plus|minus|times|divided_by|modulo|round|date_to_xmlschema|"
                                r"number_of_words)\b")
# {% include <file> … %}: group 1 is the file name (the parameters after it may hold values safely)
INCLUDE_RE = re.compile(r"\{%-?\s*include(?:_relative)?\s+(\S+)")
# {{[id]}}, {{[lang]}}…: placeholders the publisher fills in per page before Jekyll runs, not Liquid values
PLACEHOLDER_RE = re.compile(r"\{\{\[\w+\]\}\}")
SCRIPT_RE = re.compile(r"<script\b([^>]*)>(.*?)</script\s*>", re.S | re.I)
LIQUID_FOLDERS = ("includes", "layouts", "content", "_includes", "_layouts")

# The pages' scripts (A14 to A17), as IG Publisher 3.0.11 checks them
DATA_SCRIPT_TYPES = {"application/json", "application/ld+json", "text/plain"}
ALLOWED_SCRIPT_SOURCES = {"https://hl7.org/fhir/history-cm.js", "https://hl7.org/fhir/assets-hist/js/jquery.js",
                          "https://hl7.org/fhir/plain-lang.js"}
GOOGLE_ANALYTICS_RE = re.compile(r"^https?://(www\.)?googletagmanager\.com/gtag/js\?id=G-[A-Z0-9]{1,20}$")
# A start tag, and its attributes (values quoted or not)
TAG_RE = re.compile(r"<([A-Za-z][\w:.-]*)((?:[^<>\"']|\"[^\"]*\"|'[^']*')*)/?>")
ATTR_RE = re.compile(r"([^\s=/>\"']+)(?:\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s>\"']+)))?")
URL_ATTRIBUTES = {"href", "src", "action", "formaction", "data", "xlink:href", "poster", "cite", "longdesc",
                  "background", "codebase", "manifest", "ping", "lowsrc", "dynsrc"}
ACTIVE_SCHEMES = ("javascript:", "vbscript:", "livescript:")
FRAMES = {"iframe", "frame", "object", "embed"}
# The content security policy first in <head>, after whitespace and comments (rule 18)
HEAD_RE = re.compile(r"<head\b[^>]*>", re.I)
LEADING_COMMENTS_RE = re.compile(r"(?:\s+|<!--.*?-->|\{%-?\s*comment\s*-?%\}.*?\{%-?\s*endcomment\s*-?%\})*", re.S)
CSP_FIRST_RE = re.compile(r"\{%-?\s*if\s+site\.data\.fhir\.csp\s*-?%\}\s*<meta\s+http-equiv=[\"']Content-Security-Policy"
                          r"[\"']\s+content=[\"']\{\{\s*site\.data\.fhir\.csp\b", re.I)
# Files a web server runs or reads as configuration (rule 13): any extension in the name counts
SERVER_CONFIG_NAMES = {"web.config", ".htaccess", ".htpasswd", ".htgroup", ".user.ini", "php.ini", "global.asa",
                       "global.asax"}
SERVER_SIDE_EXTENSIONS = {"php", "php3", "php4", "php5", "php7", "php8", "pht", "phtml", "phar", "phps", "asp", "aspx",
                          "ascx", "ashx", "asmx", "asax", "axd", "cshtml", "vbhtml", "svc", "soap", "rem", "shtml",
                          "shtm", "stm", "jsp", "jspx", "jspf", "cgi", "cfm", "cfml", "cfc"}
# How a browser reads a file by its extension (rule 19)
PAGE_EXTENSIONS = {"html", "htm", "xhtml", "xht", "svg"}
XML_EXTENSIONS = {"xml", "xsl", "xslt", "xsd", "sch", "wsdl", "rdf", "owl", "rss", "atom", "mml", "kml", "gpx", "xlf",
                  "xliff", "xbl", "xul", "dtd"}
INERT_EXTENSIONS = {"txt", "json", "ndjson", "jsonld", "csv", "tsv", "ttl", "nt", "css", "js", "mjs", "map", "png",
                    "jpg", "jpeg", "gif", "webp", "bmp", "ico", "tif", "tiff", "avif", "pdf", "zip", "tgz", "gz",
                    "jar", "woff", "woff2", "ttf", "otf", "eot", "mp4", "webm", "mp3", "wav", "sig"}
JEKYLL_CONFIGS = ("_config.yml", "_config.yaml", "_config.toml")
# A script that inserts HTML (rule 21), and what the content security policy refuses (rule 18)
HTML_SINKS_RE = re.compile(r"\.(?:innerHTML|outerHTML)\s*\+?=(?!=)|\binsertAdjacentHTML\s*\(|\bdocument\.write(?:ln)?\s*\(|"
                           r"\.html\s*\(\s*[^)\s]")
# eval( and new Function( as calls, not in a regular expression such as /eval(?:cmd)?/
EVAL_RE = re.compile(r"\beval\s*\((?!\?)|\bnew\s+Function\s*\(")
HANDLER_IN_STRING_RE = re.compile(r"[\"'`][^\"'`\n]*<[A-Za-z][^\"'`\n]*\son[a-z]+\s*=")
MARKDOWNIFY_RE = re.compile(r"\{\{[^}]*\|\s*markdownify\b")
DATA_FOLDERS = ("data", "_data")


# ---------------------------------------------------------------------------------------------
# A small XML tree with line numbers (ElementTree drops them)

@dataclass
class Node:
    tag: str            # "{ns}local" or "local"
    attrib: dict
    line: int
    children: list = field(default_factory=list)
    text: str = ""
    parent: "Node | None" = None
    nsdecls: dict = field(default_factory=dict)

    @property
    def local(self) -> str:
        return self.tag.rsplit("}", 1)[-1]

    @property
    def ns(self) -> str:
        return self.tag[1:].split("}", 1)[0] if self.tag.startswith("{") else ""

    def iter(self):
        yield self
        for c in self.children:
            yield from c.iter()

    def ancestors(self):
        n = self.parent
        while n is not None:
            yield n
            n = n.parent


def parse_xml(path: Path) -> Node | None:
    p = xml.parsers.expat.ParserCreate(namespace_separator="}")
    root: list[Node] = []
    stack: list[Node] = []
    pending_ns: dict = {}

    def fix(name: str) -> str:
        return "{" + name if "}" in name else name

    def start_ns(prefix, uri):
        pending_ns[prefix or ""] = uri

    def start(name, attrs):
        n = Node(fix(name), {fix(k): v for k, v in attrs.items()}, p.CurrentLineNumber,
                 parent=stack[-1] if stack else None, nsdecls=dict(pending_ns))
        pending_ns.clear()
        if stack:
            stack[-1].children.append(n)
        else:
            root.append(n)
        stack.append(n)

    def end(name):
        stack.pop()

    def chars(data):
        if stack:
            stack[-1].text += data

    p.StartNamespaceDeclHandler = start_ns
    p.StartElementHandler = start
    p.EndElementHandler = end
    p.CharacterDataHandler = chars
    try:
        p.Parse(path.read_bytes(), True)
    except xml.parsers.expat.ExpatError:
        return None
    return root[0] if root else None


# ---------------------------------------------------------------------------------------------
# Findings

@dataclass
class Finding:
    level: str
    code: str
    where: str
    rule: str
    message: str

    def __str__(self):
        return f"{self.level} {self.code} {self.where} rule {self.rule}: {self.message}"


class Audit:
    def __init__(self, root: Path):
        self.root = root
        self.findings: list[Finding] = []

    def rel(self, p: Path, line: int | None = None) -> str:
        r = p.relative_to(self.root).as_posix()
        return f"{r}:{line}" if line else r

    def error(self, code, where, rule, msg):
        self.findings.append(Finding("ERROR", code, where, rule, msg))

    def warn(self, code, where, rule, msg):
        self.findings.append(Finding("WARN", code, where, rule, msg))


# ---------------------------------------------------------------------------------------------
# Helpers

def files(root: Path):
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = [d for d in dirnames if d not in (".git", "node_modules")]
        for d in dirnames:
            yield Path(dirpath) / d
        for f in filenames:
            yield Path(dirpath) / f


def props(value: str) -> set[str]:
    return set(PROP_RE.findall(value))


def fixed_prop(name: str) -> bool:
    """A property the publisher sets: ig.scripts…, basedir, or <target>.ig.source/.ig.dest."""
    return name in FIXED_PROPS or bool(PUBLISHER_PROP_RE.match(name))


def anchored(value: str) -> bool:
    return value.startswith(SAFE_ROOT)


def under_replaceable(value: str) -> bool:
    m = re.match(r"^\$\{ig\.template\}/([^/]+)/", value)
    return bool(m) and m.group(1) in REPLACEABLE


def scripts_path(root: Path, value: str) -> Path | None:
    """${ig.scripts}/x/y -> root/scripts/x/y; ${ig.template}/scripts/x -> root/scripts/x."""
    for prefix in (SAFE_ROOT, "${ig.template}/scripts/"):
        if value.startswith(prefix):
            return root / "scripts" / value[len(prefix):]
    return None


def in_scripts(root: Path, path: Path) -> bool:
    """Whether path is an existing file inside root/scripts."""
    try:
        return path.is_file() and path.resolve().is_relative_to((root / "scripts").resolve())
    except OSError:
        return False


def is_ant(node: Node | None) -> bool:
    return node is not None and node.tag == "project"


# ---------------------------------------------------------------------------------------------
# Checks

def check_config(a: Audit, config: dict) -> tuple[list[str], list[dict]]:
    """A01. Returns the registered ant files and the pre-process entries."""
    where = "config.json"
    registered: list[str] = []
    script = config.get("script")
    if script is not None:
        registered.append(script)
        if "targets" not in config:
            a.error("A01", where, "2", "names a script but no targets (the publisher refuses this)")
        if "otherScripts" not in config:
            a.error("A01", where, "2", "names a script but no otherScripts; list every ant file the script "
                                       "imports, directly or indirectly (use [] if there are none)")
        if not (a.root / script).is_file():
            a.error("A01", where, "2", f"script {script!r} does not exist")
    elif "targets" in config:
        a.warn("A01", where, "2", "has targets but no script")
    others = config.get("otherScripts", [])
    if not isinstance(others, list):
        a.error("A01", where, "2", "otherScripts must be an array")
        others = []
    for s in others:
        registered.append(s)
        if not (a.root / s).is_file():
            a.error("A01", where, "2", f"otherScripts names {s!r}, which does not exist")
    pre = config.get("pre-process", [])
    return registered, pre if isinstance(pre, list) else []


def check_ant_files(a: Audit, registered: list[str]) -> dict[Path, Node]:
    """A02. Every ant project is registered and in scripts/. Returns the parsed ant files."""
    ants: dict[Path, Node] = {}
    for f in files(a.root):
        if f.is_file() and f.suffix.lower() == ".xml":
            node = parse_xml(f)
            if is_ant(node):
                ants[f] = node
    reg = {Path(r).as_posix() for r in registered}
    for f in ants:
        rel = a.rel(f)
        if rel not in reg:
            a.error("A02", rel, "2", "an ant file that config.json doesn't register; add it to otherScripts "
                                     "(or delete it). A child template could replace it unnoticed")
        if not rel.startswith("scripts/"):
            a.error("A02", rel, "1", "ant files belong in scripts/")
    for r in reg:
        if not r.startswith("scripts/"):
            a.error("A02", "config.json", "1", f"{r} is registered outside scripts/")
    return ants


def path_attr_problem(value: str) -> str | None:
    """Why a path a script runs or reads is unsafe, or None."""
    if "{$" in value:
        return "contains '{$' (a mistyped ${...}): Ant leaves it as text, so the path is relative to the IG root"
    if anchored(value) or value.startswith("@{"):
        return None
    if value.startswith("${ig.template}/scripts/"):
        return None
    if under_replaceable(value):
        return "is outside scripts/, where a child template can replace it (rule 5)"
    if not value.startswith("${"):
        return "is relative, so it resolves against the IG's root folder: the IG chooses the file"
    if value.startswith("${ig.root}") or value.startswith("${basedir}"):
        return "is in the IG's folder: the IG chooses the file"
    return "doesn't start with ${ig.scripts}/"


def property_defs(node: Node) -> dict[str, str]:
    """Properties the ant file sets to a literal value (<property name value|location>)."""
    defs = {}
    for n in node.iter():
        if n.tag == "property" and "name" in n.attrib:
            v = n.attrib.get("value", n.attrib.get("location"))
            if v is not None and n.attrib["name"] not in defs:
                defs[n.attrib["name"]] = v
    return defs


def expand(value: str, defs: dict[str, str]) -> str:
    """Replace ${p} by the ant file's own definition of p, until only the publisher's are left."""
    for _ in range(8):
        new = PROP_RE.sub(lambda m: defs.get(m.group(1), m.group(0)), value)
        if new == value:
            break
        value = new
    return value


def check_ant(a: Audit, f: Path, node: Node, generated_by: dict[str, str]) -> None:
    """A03-A07 and A10 for one ant file."""
    macros_with_get: dict[str, list[Node]] = {}
    targets = {n.attrib.get("name"): n for n in node.children if n.tag == "target"}
    defs = property_defs(node)

    for n in node.iter():
        where = a.rel(f, n.line)
        tag = n.tag
        # A04: paths to things the script runs or reads
        checks = {
            "xslt": ["style"], "style": ["style"],
            "import": ["file"], "include": ["file"] if n.parent is node else [],
            "ant": ["antfile"], "subant": ["antfile"],
            "loadfile": ["srcfile", "srcFile"], "loadproperties": ["srcfile", "srcFile"],
            "property": ["file"], "loadresource": [], "taskdef": ["file"], "typedef": ["file"],
            "java": ["jar"], "exec": ["executable"], "apply": ["executable"],
        }.get(tag, [])
        for attr in checks:
            v = n.attrib.get(attr)
            if v is None:
                continue
            if tag in ("loadproperties", "loadfile") and v in generated_by:
                continue  # built from IG content: A06
            why = path_attr_problem(expand(v, defs))
            if why and tag == "loadfile" and "rule 5" in why:
                a.warn("A04", where, "5", f'<{tag} {attr}="{v}"> reads a file a child template can replace. If '
                                          "the script reads it as configuration (like groupings.txt), move it to "
                                          "scripts/ (rule 1); otherwise use the property only as text")
            elif why:
                rule = "5" if "rule 5" in why else ("4" if tag in ("java", "exec", "apply") else "1")
                a.error("A04", where, rule, f'<{tag} {attr}="{v}"> {why}')
            if tag in ("xslt", "style") and attr == "style" and not v.lower().endswith(".xslt"):
                a.error("A03", where, "3", f'stylesheet {v!r} is not a .xslt file')
        # A12: a value the publisher didn't set, in a path, or written into a file
        for attr in PATH_ATTRS.get(tag, ()):
            v = n.attrib.get(attr)
            loose = sorted(x for x in props(expand(v or "", defs)) if not fixed_prop(x))
            if loose:
                a.error("A12", where, "7", f'<{tag} {attr}="{v}"> builds a path from ${{{", ".join(loose)}}}: '
                                           "if any of it can come from the IG or a child template, check it against "
                                           "a strict pattern (letters, digits, '.', '-', '_', at most 100 characters, "
                                           "not starting with '.') and that the resolved path stays in your own "
                                           "folder under temp; rule 11 allows only a fixed prefix and extension in "
                                           "the IG root")
        if tag in ("echo", "echoxml") and "file" in n.attrib:
            loose = sorted(x for x in props(expand(n.attrib.get("message", "") + n.text, defs)) if not fixed_prop(x))
            if loose:
                a.warn("A12", where, "10", f'<{tag}> writes ${{{", ".join(loose)}}} into {n.attrib["file"]!r}: '
                                          "escape it for that file (XML, properties, HTML) and check it")
        # A05: programs and their arguments
        if tag in ("exec", "apply"):
            a.warn("A05", where, "4", f"<{tag}> runs a program: check it is a fixed file in scripts/ with fixed "
                                      "arguments")
        if tag == "java" and "jar" not in n.attrib:
            a.warn("A05", where, "4", "<java> without jar=: check the classpath is only jars in scripts/")
        if tag in ("exec", "java", "apply"):
            for arg in (x for x in n.iter() if x.tag == "arg"):
                for attr in ("value", "line", "file", "path"):
                    v = expand(arg.attrib.get(attr, ""), defs)
                    loose = props(v) - FIXED_PROPS
                    if loose:
                        a.error("A05", a.rel(f, arg.line), "6",
                                f"argument uses ${{{', '.join(sorted(loose))}}}: make sure no part of it comes from "
                                "the IG; arguments are fixed")
                    elif "${ig.root}" in v or "${basedir}" in v:
                        a.warn("A05", a.rel(f, arg.line), "6",
                               "the program reads files from the IG's folder: it must treat them as hostile "
                               "content (no includes, no fetching, no code)")
        # A06: loadproperties of a generated file
        if tag == "loadproperties":
            v = n.attrib.get("srcfile", n.attrib.get("srcFile", ""))
            if v in generated_by:
                check_properties_stylesheet(a, where, generated_by[v])
            elif not anchored(v):
                a.warn("A06", where, "8", f"<loadproperties> of {v!r}: if it is built from IG content, the "
                                          "stylesheet that writes it must fix every property name")
        # A07: inline JavaScript
        if tag in ("script", "scriptdef"):
            body = n.text
            m = JS_DANGER.search(body)
            if m:
                a.error("A07", where, "9", f"inline JavaScript uses {m.group(1)!r}; it may only join strings and "
                                           "set properties")
            if "executeTarget" in body and "getProperty" in body:
                a.warn("A07", where, "9", "inline JavaScript runs a target chosen from a property: check the "
                                          "property can't come from IG content")
        # A10: <get>
        if tag == "get":
            src = expand(n.attrib.get("src", ""), defs)
            loose = props(src) - FIXED_PROPS
            if loose and FIXED_HOST_RE.match(src):
                a.warn("A10", where, "11", f"<get src> puts ${{{', '.join(sorted(loose))}}} in the path of a fixed "
                                           "URL: allowed only for a download the template is designed to make, with "
                                           "the value checked as in rule 7 (a URL path may also have '/', but no '..' "
                                           "or '//'), and the download optional"
                                           + ("" if n.attrib.get("ignoreerrors") == "true" else
                                              " (this <get> has no ignoreerrors=\"true\")"))
            elif loose:
                a.error("A10", where, "22", f"<get src> uses ${{{', '.join(sorted(loose))}}}; URLs are fixed or "
                                            "built from fixed parts")
            dest = expand(n.attrib.get("dest", ""), defs)
            if dest and not dest.startswith(("${ig.", "@{")):
                a.warn("A10", where, "6", f"<get dest={dest!r}>: check the IG can't choose where it writes")
            owner = next((x for x in n.ancestors() if x.tag in ("target", "macrodef")), None)
            if owner is not None and owner.tag == "macrodef":
                macros_with_get.setdefault(owner.attrib.get("name", ""), []).append(n)
            elif owner is not None and not gated(owner):
                a.error("A10", where, "22", f'<get> in target {owner.attrib.get("name")!r}, which is not gated '
                                            'with unless="${ig.networkprohibited}"')
        # if/unless by name
        if tag == "target":
            for attr in ("if", "unless"):
                if n.attrib.get(attr) == "ig.networkprohibited":
                    a.error("A10", where, "22", f'{attr}="ig.networkprohibited" tests whether the property is '
                                                'set, and the publisher always sets it; use '
                                                f'{attr}="${{ig.networkprohibited}}"')

    # <get> inside a macro: every target that uses the macro must be gated
    for macro, gets in macros_with_get.items():
        users = [t for t in targets.values() if any(x.tag == macro for x in t.iter())]
        for t in users:
            if not gated(t):
                a.error("A10", a.rel(f, t.line), "22", f"target {t.attrib.get('name')!r} uses <{macro}>, which "
                                                       'calls <get>, and is not gated with '
                                                       'unless="${ig.networkprohibited}"')


def gated(target: Node) -> bool:
    return target.attrib.get("unless", "").replace(" ", "") == "${ig.networkprohibited}"


def reads_document(select: str) -> bool:
    """Whether an XPath expression reads the input document, not only variables, parameters and literals."""
    rest = re.sub(r"'[^']*'|\"[^\"]*\"", "", select)      # string literals
    rest = re.sub(r"\$[\w.\-]+", "", rest)                 # $variables and $parameters
    rest = re.sub(r"[A-Za-z_][\w.\-]*\s*\(", "(", rest)     # function names
    rest = re.sub(r"\b\d+(\.\d+)?\b", "", rest)            # numbers
    return bool(re.search(r"[A-Za-z_@/.*]", rest))


def check_properties_stylesheet(a: Audit, where: str, style: str) -> None:
    """A06: a stylesheet that writes a properties file must not copy a value with its line breaks or backslashes."""
    path = scripts_path(a.root, style)
    node = parse_xml(path) if path and path.is_file() else None
    if node is None:
        a.warn("A06", where, "8", f"<loadproperties> of a file built by {style!r}, which couldn't be read; "
                                  "check it fixes every property name and escapes the values")
        return
    reads = False
    for n in node.iter():
        if n.ns == XSL and n.local in ("value-of", "copy-of", "apply-templates", "with-param"):
            sel = n.attrib.get("select", "")
            if n.local in ("value-of", "with-param") and not reads_document(sel):
                continue
            reads = True
            if n.local not in ("value-of", "with-param") or not re.search(r"normalize-space|translate", sel):
                a.error("A06", where, "8", f"{a.rel(path, n.line)} writes <xsl:{n.local} select={sel!r}> into a "
                                           "properties file; wrap IG values in normalize-space() so a line "
                                           "break can't add a property")
    if reads and "\\\\" not in path.read_text(encoding="utf-8", errors="replace"):
        a.warn("A06", where, "8", f"{a.rel(path)} doesn't seem to double backslashes: a value ending in \\ joins "
                                  "the next line onto it, and \\ starts an escape; write every \\ as \\\\ "
                                  "(see PROBES-2026-12-03)")


def check_stylesheets(a: Audit) -> None:
    """A03 (stylesheets are .xslt, includes resolve in scripts/) and A11 (no extensions)."""
    for f in files(a.root):
        if not f.is_file() or f.suffix.lower() not in (".xml", ".xslt", ".xsl"):
            continue
        node = parse_xml(f)
        if node is None or node.ns != XSL or node.local not in ("stylesheet", "transform"):
            continue
        rel = a.rel(f)
        if f.suffix.lower() != ".xslt":
            a.error("A03", rel, "3", "a stylesheet must be .xslt: other extensions can be replaced by a child "
                                     "template unnoticed")
        if not rel.startswith("scripts/"):
            a.error("A03", rel, "1", "stylesheets belong in scripts/")
        for n in node.iter():
            where = a.rel(f, n.line)
            if n.ns == XSL and n.local in ("include", "import"):
                href = n.attrib.get("href", "")
                if not (href.endswith(".xslt") and "://" not in href and in_scripts(a.root, f.parent / href)):
                    a.error("A03", where, "3", f"xsl:{n.local} href={href!r} must name a .xslt file in scripts/")
            if n.ns == XSL and n.local == "result-document":
                a.error("A11", where, "12", "xsl:result-document: a stylesheet produces its main output and "
                                           "nothing else")
            for prefix, uri in n.nsdecls.items():
                if EXTENSION_NS.match(uri):
                    a.error("A11", where, "6", f"declares the extension namespace {uri!r} (prefix "
                                               f"{prefix or '(default)'}): no extension functions or elements")
            if n.ns and EXTENSION_NS.match(n.ns):
                a.error("A11", a.rel(f, n.line), "6", f"uses an extension element <{n.local}>")


def check_preprocess(a: Audit, pre: list) -> None:
    """A08."""
    for i, e in enumerate(pre):
        if not isinstance(e, dict) or "transform" not in e:
            continue
        t = e["transform"]
        where = f"config.json pre-process[{i}]"
        if not (t.startswith("template/scripts/") and t.endswith(".xslt")):
            a.error("A08", where, "12", f"transform {t!r} must be one of your own .xslt files, "
                                       "template/scripts/<name>.xslt")
            continue
        path = a.root / t[len("template/"):]
        if not path.is_file():
            a.error("A08", where, "12", f"transform {t!r} does not exist in this template")
            continue
        node = parse_xml(path)
        for n in (node.iter() if node else []):
            if n.ns == XSL and n.local in ("include", "import"):
                a.error("A08", a.rel(path, n.line), "12", f"xsl:{n.local} fails in a pre-process transform "
                                                          "(external stylesheet access is off): make it one file")
            if "document(" in " ".join(n.attrib.values()):
                a.error("A08", a.rel(path, n.line), "12", "document() fails in a pre-process transform, and "
                                                          "transforms must not read files")


def server_side(name: str) -> bool:
    """Whether a web server would run the file, or read it as configuration (every extension counts)."""
    n = name.lower().strip()
    return n in SERVER_CONFIG_NAMES or any(x.strip() in SERVER_SIDE_EXTENSIONS for x in n.split(".")[1:])


def check_jekyll(a: Audit) -> None:
    """A09: Jekyll plugins and configuration, and files a web server runs (rule 13)."""
    for p in files(a.root):
        rel = a.rel(p)
        if p.is_file() and server_side(p.name):
            a.error("A09", rel, "13", "a file a web server runs or reads as its configuration: the publisher stops "
                                      "any build whose output has one")
        if p.is_symlink():
            a.error("A09", rel, "13", "symbolic link: Jekyll doesn't follow them, and they can point anywhere")
        elif p.is_dir() and p.name == "_plugins":
            a.error("A09", rel, "13", "no Jekyll plugins")
        elif p.is_file() and p.name in ("Gemfile", "gems.rb", "Gemfile.lock"):
            a.error("A09", rel, "13", f"{p.name}: Jekyll runs without your gems")
        elif p.is_file() and p.suffix.lower() == ".rb":
            a.error("A09", rel, "13", "Ruby file: Jekyll plugins aren't allowed")
        elif p.is_file() and p.name.lower() in JEKYLL_CONFIGS:
            plugins = False
            for n, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                if re.match(r"^(plugins|gems|whitelist|plugins_dir)\s*:", line):
                    plugins = True
                    a.error("A09", a.rel(p, n), "13", f"{line.split(':')[0]} in {p.name}: no Jekyll plugins")
            if not plugins:
                a.warn("A09", rel, "13", f"{p.name}: from IG Publisher 3.0.10 a template's Jekyll configuration is "
                                         "ignored (the publisher gives Jekyll its own); remove it")


def check_liquid(a: Audit) -> None:
    """A13: layouts and includes escape what they write, keep values out of scripts, and include fixed files."""
    for p in files(a.root):
        rel = a.rel(p)
        if not (p.is_file() and p.suffix.lower() in (".html", ".htm") and rel.split("/")[0] in LIQUID_FOLDERS):
            continue
        raw = p.read_text(encoding="utf-8", errors="replace")
        # blank out the publisher's placeholders, keeping offsets (and so line numbers) the same
        text = PLACEHOLDER_RE.sub(lambda m: " " * len(m.group(0)), raw)
        line_of = lambda i: text.count("\n", 0, i) + 1  # noqa: E731
        for m in INCLUDE_RE.finditer(text):
            if "{{" in m.group(1):
                a.warn("A13", a.rel(p, line_of(m.start())), "14", "the file to include is built from a value: "
                                                                    "allowed only from values the publisher or the "
                                                                    "template sets (the page's intro or notes, the "
                                                                    "language, the format), never one the IG "
                                                                    "supplies directly")
        # an inline script that runs is A14's (rule 15); a value in a data block can still end the block
        scripts = [(m.start(2), m.end(2), runs_as_script(tag_attrs(m.group(1)))) for m in SCRIPT_RE.finditer(text)]
        unescaped = []
        for m in LIQUID_OUT_RE.finditer(text):
            inside = [runs for s, e, runs in scripts if s <= m.start() < e]
            if inside and not inside[0]:
                a.error("A13", a.rel(p, line_of(m.start())), "14", f"{{{{{m.group(1).strip()}}}}} is written into a "
                                                                     "<script> data block, which a value can end: put it "
                                                                     "in an escaped data- attribute and read that from "
                                                                     "your .js file instead")
                continue
            if inside:
                continue
            line = text.splitlines()[line_of(m.start()) - 1]
            if not ESCAPING_FILTER_RE.search(m.group(1)) and "<!--" not in line and "comment" not in line:
                unescaped.append(line_of(m.start()))
        if unescaped:
            a.warn("A13", a.rel(p, unescaped[0]), "14", f"{len(unescaped)} value(s) written without escape or "
                                                        "url_encode: escape IG values, and comment the ones that are "
                                                        "HTML the publisher produced or FHIR markdown passed to "
                                                        "markdownify")


def tag_attrs(attrs: str) -> dict[str, str]:
    """The attributes of a start tag, by lower-case name, with character references decoded (as a browser
    reads them: href="java&#9;script:" is a javascript: URL)."""
    res = {}
    for m in ATTR_RE.finditer(attrs):
        name = m.group(1).lower()
        if name not in res:
            res[name] = html.unescape(next((v for v in m.group(2, 3, 4) if v is not None), ""))
    return res


def runs_as_script(attrs: dict[str, str]) -> bool:
    """A browser runs a <script>'s content unless its type is a data type (json, json-ld, text)."""
    t = attrs.get("type")
    return t is None or t.split(";")[0].strip().lower() not in DATA_SCRIPT_TYPES


def browser_url(url: str) -> str:
    """A URL as a browser reads it: no tabs or line breaks anywhere, no spaces or controls at the ends."""
    u = re.sub(r"[\t\n\r]", "", url)
    return u.strip("".join(chr(c) for c in range(33)))


def script_src_problem(src: str) -> tuple[str, str] | None:
    """(level, why) if the publisher would refuse a <script src> (rule 16), or it can't be told; else None."""
    if "{{" in src or "{%" in src:
        if "googletagmanager" in src.lower():
            return "WARN", ("a Google Tag Manager script with an id from a value: only gtag/js with a G- id is allowed "
                            "(a GTM- container runs any script); check the id is a G- id")
        return None  # a prefix such as {{site.data.info.assets}}: can't tell; relative in fhir2.base.template
    u = browser_url(src)
    lu = u.lower()
    if lu.startswith(("//", "\\", "/\\")):
        return "ERROR", "is on another host (a scheme-relative URL)"
    scheme = re.match(r"^([a-z][a-z0-9+.\-]*):", lu)
    if scheme:
        if scheme.group(1) not in ("http", "https"):
            return "ERROR", f"has the scheme {scheme.group(1)}:, which never loads a script from the IG"
        if u in ALLOWED_SCRIPT_SOURCES or GOOGLE_ANALYTICS_RE.match(u):
            return None
        if "googletagmanager.com" in lu:
            return "ERROR", ("is Google Tag Manager other than gtag/js with a G- id: a GTM- container runs whatever "
                             "JavaScript its owner sets up")
        return "ERROR", ("is on another host: only https://hl7.org/fhir/history-cm.js, assets-hist/js/jquery.js, "
                         "plain-lang.js and Google Analytics (gtag/js?id=G-...) are allowed")
    if u.startswith("/"):
        return "ERROR", "starts with '/', so it resolves against the server's root, not the IG: make it relative"
    if "%" in u:
        return "ERROR", "is percent-encoded: a browser decodes it and the publisher doesn't; write it plainly"
    return None


def check_pages(a: Audit) -> None:
    """A14 to A16 over the layouts, includes and pages: what the publisher checks in every page (rules 15 to 19)."""
    loads_publisher_scripts = False
    heads = []
    for p in files(a.root):
        rel = a.rel(p)
        if not (p.is_file() and p.suffix.lower() in (".html", ".htm") and rel.split("/")[0] in LIQUID_FOLDERS):
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        line_of = lambda i: text.count("\n", 0, i) + 1  # noqa: E731
        srcs = []
        # A14: scripts (rules 15, 16)
        for m in SCRIPT_RE.finditer(text):
            attrs = tag_attrs(m.group(1))
            where = a.rel(p, line_of(m.start()))
            if "src" in attrs:
                srcs.append(attrs["src"])
                bad = script_src_problem(attrs["src"])
                if bad:
                    (a.error if bad[0] == "ERROR" else a.warn)("A14", where, "16", f'<script src="{attrs["src"]}"> '
                                                                                   f"{bad[1]}")
            elif runs_as_script(attrs) and m.group(2).strip():
                a.error("A14", where, "15", "an inline <script>: a page may have none, whoever wrote it (fatal on the "
                                            "ci-build). Put the code in a .js file in content/ and give the values it "
                                            "needs in escaped data- attributes")
        # A14: the publisher's script beside fhir-table-scripts.js (rule 17)
        names = [s.split("?")[0].rsplit("/", 1)[-1] for s in srcs]
        if "fhir-publisher-scripts.js" in names:
            loads_publisher_scripts = True
        elif "fhir-table-scripts.js" in names:
            a.error("A14", rel, "17", "loads fhir-table-scripts.js but not fhir-publisher-scripts.js: without it the "
                                      "publisher's tables, buttons and boxes don't work")
        # A15 and A16: attributes (rules 18, 19)
        for m in TAG_RE.finditer(text):
            name = m.group(1).lower()
            attrs = tag_attrs(m.group(2))
            where = a.rel(p, line_of(m.start()))
            if name == "base":
                a.error("A16", where, "19", "<base> moves every relative link and script elsewhere")
            for an, v in attrs.items():
                if an.startswith("on") and len(an) > 2:
                    a.error("A15", where, "18", f'the event handler {an}="...": use data-fhir-action (with its arguments '
                                                "in other data- attributes) and handle it in your .js file")
                elif an == "srcdoc":
                    a.error("A16", where, "19", "srcdoc is a whole page in an attribute")
                elif an in URL_ATTRIBUTES:
                    u = re.sub(r"[\x00-\x20]", "", v).lower()
                    if u.startswith(ACTIVE_SCHEMES):
                        a.error("A16", where, "19", f'{an}="{v[:40]}" runs script')
                    elif u.startswith("data:") and name in FRAMES and an in ("src", "data"):
                        a.error("A16", where, "19", f"a data: URL as the content of <{name}> can run script")
            if name == "meta" and "http-equiv" in attrs:
                content = re.sub(r"[\x00-\x20]", "", attrs.get("content", "")).lower()
                if "javascript" in content or "vbscript" in content:
                    a.error("A16", where, "19", "a <meta http-equiv> with script in it stops any build at once")
        # A15: the content security policy first in <head> (rule 18)
        for m in HEAD_RE.finditer(text):
            heads.append(rel)
            rest = text[m.end():]
            rest = rest[LEADING_COMMENTS_RE.match(rest).end():]
            if not CSP_FIRST_RE.match(rest):
                a.error("A15", a.rel(p, line_of(m.start())), "18",
                        "<head> doesn't start with the content security policy: put {% if site.data.fhir.csp %}"
                        '<meta http-equiv="Content-Security-Policy" content="{{site.data.fhir.csp | escape}}"/>'
                        "{% endif %} straight after it (the ci-build stops on a page without it)")
    if heads and not loads_publisher_scripts:
        a.warn("A14", heads[0], "17", "no page loads fhir-publisher-scripts.js: load it beside fhir-table-scripts.js on "
                                      "every page")


def check_published_files(a: Audit) -> None:
    """A16: files in content/ that aren't pages, as a browser would read them (rule 19)."""
    content = a.root / "content"
    if not content.is_dir():
        return
    for p in files(content):
        if not p.is_file():
            continue
        name = p.name.lower()
        ext = name.rsplit(".", 1)[1] if "." in name.lstrip(".") else ""
        rel = a.rel(p)
        if ext == "svgz":
            a.error("A16", rel, "19", "compressed SVG isn't allowed (a browser would run script in it, and it can't be "
                                      "checked): use .svg")
        elif ext in XML_EXTENSIONS:
            head = p.read_bytes()[:4096].decode("utf-8", errors="replace")
            if "<?xml-stylesheet" in head:
                a.error("A16", rel, "19", "an xml-stylesheet: a browser that opens the file applies it, and it can make "
                                          "a page with script")
        elif ext not in PAGE_EXTENSIONS and ext not in INERT_EXTENSIONS and ext not in ("md", "yml", "yaml", "liquid"):
            start = p.read_bytes()[:512].decode("utf-8", errors="replace").lstrip("﻿ \t\r\n")
            if start.startswith("<"):
                a.warn("A16", rel, "19", "starts with '<' and its extension gives it no type, so a browser may read it "
                                         "as HTML: give it an .html or .txt extension")


def check_js(a: Audit) -> None:
    """A17 (rules 14, 20, 21), and A15 for the HTML a script builds (rule 18)."""
    for p in files(a.root):
        if not p.is_file():
            continue
        rel = a.rel(p)
        top = rel.split("/")[0]
        suffix = p.suffix.lower()
        if top in DATA_FOLDERS and suffix in (".json", ".yml", ".yaml", ".js", ".csv", ".xml"):
            text = p.read_text(encoding="utf-8", errors="replace")
            for m in MARKDOWNIFY_RE.finditer(text):
                a.error("A17", a.rel(p, text.count("\n", 0, m.start()) + 1), "14",
                        "markdownify in a data file: kramdown can make script, and nothing checks data")
            continue
        if suffix != ".js" or top == "scripts":
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        line_of = lambda i: text.count("\n", 0, i) + 1  # noqa: E731
        for m in MARKDOWNIFY_RE.finditer(text):
            a.error("A17", a.rel(p, line_of(m.start())), "20", "markdownify in a .js file: kramdown can make script, "
                                                               "and nothing checks it here; use the HTML the "
                                                               "publisher renders (descriptionHtml) instead")
        if text.startswith("---"):
            bare = [line_of(m.start()) for m in LIQUID_OUT_RE.finditer(text)
                    if not re.search(r"\|\s*jsonify\s*$", m.group(1).strip()) and "markdownify" not in m.group(1)]
            if bare:
                a.warn("A17", a.rel(p, bare[0]), "20", f"{len(bare)} value(s) written into a .js file with front matter "
                                                       "without jsonify as the last filter: write each with jsonify")
        if p.name.lower().endswith(".min.js"):
            continue  # a minified library: too dense to say anything useful
        sinks = [line_of(m.start()) for m in HTML_SINKS_RE.finditer(text)]
        if sinks:
            a.warn("A17", a.rel(p, sinks[0]), "21", f"{len(sinks)} place(s) insert HTML (innerHTML, .html(), "
                                                    "insertAdjacentHTML, document.write): data from the IG goes in as "
                                                    "text (textContent, .text()); HTML only if the publisher rendered "
                                                    "it. If this is a library you ship unchanged, say so in the review")
        handlers = [line_of(m.start()) for m in HANDLER_IN_STRING_RE.finditer(text)]
        if handlers:
            a.warn("A15", a.rel(p, handlers[0]), "18", f"{len(handlers)} string(s) of HTML with an event handler: "
                                                       "the publisher can't check these, and the content security "
                                                       "policy refuses them; use data-fhir-action or addEventListener")
        evals = [line_of(m.start()) for m in EVAL_RE.finditer(text)]
        if evals:
            a.warn("A15", a.rel(p, evals[0]), "18", f"{len(evals)} use(s) of eval or new Function: the content "
                                                    "security policy allows no eval, so this fails on the ci-build")


def generated_files(ants: dict[Path, Node]) -> dict[str, str]:
    """out= of every <xslt> -> its style, to recognise properties files built from IG content."""
    out = {}
    for node in ants.values():
        for n in node.iter():
            if n.tag in ("xslt", "style") and "out" in n.attrib and "style" in n.attrib:
                out[n.attrib["out"]] = n.attrib["style"]
    return out


def audit(root: Path) -> list[Finding]:
    a = Audit(root)
    config: dict = {}
    cfg = root / "config.json"
    if cfg.is_file():
        try:
            config = json.loads(cfg.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            a.error("A01", "config.json", "2", f"not valid JSON: {e}")
    registered, pre = check_config(a, config)
    ants = check_ant_files(a, registered)
    gen = generated_files(ants)
    for f, node in sorted(ants.items()):
        check_ant(a, f, node, gen)
    check_stylesheets(a)
    check_preprocess(a, pre)
    check_jekyll(a)
    check_liquid(a)
    check_pages(a)
    check_published_files(a)
    check_js(a)
    return a.findings


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("template", type=Path)
    ap.add_argument("--json", action="store_true", help="print findings as JSON")
    args = ap.parse_args(argv)
    if not args.template.is_dir():
        print(f"not a folder: {args.template}", file=sys.stderr)
        return 2
    findings = audit(args.template.resolve())
    if args.json:
        print(json.dumps([f.__dict__ for f in findings], indent=2))
    else:
        for f in findings:
            print(f)
        errors = sum(f.level == "ERROR" for f in findings)
        print(f"{errors} error(s), {len(findings) - errors} warning(s)")
    return 1 if any(f.level == "ERROR" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
