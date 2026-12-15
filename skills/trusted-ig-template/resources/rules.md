# The Trusted Template Rules, and How to Follow Them

Baseline: `AUTHOR-RULES.md` in HL7/ig-template-base2 at 7d30085, the rules in fhir2.base.template 1.1.1 (23 rules, dated Dec 4, 2026); IG Publisher 3.0.11; Ant 1.10.18.
Sources: BASE2-1.1.1, PUB-3.0.11, PROBES-2026-11-17, PROBES-2026-11-24, PROBES-2026-12-03

The rules are short. This file says what each one asks of a template's files, shows the safe form,
and names the `scripts/audit_template.py` check that looks for it (A01 to A17).

**Where the rules are.** Until 2026-11-30 they were `trusted-template-rules.md` in the IG Publisher's
repository (12 rules when added, 14 at IG Publisher 3.0.5). That file was deleted, and the rules are now
`AUTHOR-RULES.md` in HL7/ig-template-base2, the source of `fhir2.base.template`: 16 rules in 1.0.0
(2026-12-02), and 23 from 1.1.0 (2026-12-09), which added rules for the JavaScript in the pages. The
numbers have changed twice:

| Now (23) | 16 rules | 14 rules | Change |
| --- | --- | --- | --- |
| 1 to 5 | 1 to 5 | 1 to 5 | |
| 6 | 6 | 6 | Names its exceptions: rules 7, 8 and 11 (16 rules) |
| 7 | 7 | (in 9) | **New in 16**: the strict check for a file name taken from IG content |
| 8 | 8 | 7 | Values must also have their line breaks and `\` escaped (16) |
| 9 | 9 | 8 | Says it is about JavaScript in an ant file (23) |
| 10 | 10 | 9 | The strict pattern is rule 7's (16) |
| 11 | 11 | none | **New in 16**: files and downloads a template is designed to produce |
| 12 | 12 | 10 | |
| 13 | 13 | 11 | No Jekyll configuration either, and no files a web server runs (23) |
| 14 | 14 | 12 | `mailto:` links, includes built from publisher or template values, the template's own data (16); kramdown is not trusted (23) |
| 15 to 21 | none | none | **New in 23**: JavaScript in the pages |
| 22 | 15 | 13 | |
| 23 | 16 | 14 | Reviewed by another person and by AI (16); `.js` files too (23) |

## The threat model

A trusted template runs its Ant scripts and its pre-process transforms on the ci-build, and its
JavaScript runs in the browser of everyone who reads an IG built with it. Two kinds of people you don't
control build on it [src: BASE2-1.1.1 AUTHOR-RULES.md:5] [src: BASE2-1.1.1 AUTHOR-RULES.md:20]:

| Who | What they control | What they can't do |
| --- | --- | --- |
| The author of a **child template** (one with your template as `base`) | Any of your files with a harmless extension, by shipping a file at the same path: `content/`, `includes/`, `layouts/`, `data/`, `translations/`, `.xml`, `.txt`, `.json` files… | Add code: a child that adds code isn't trusted, and its build runs no scripts. A `.js` file it ships isn't loaded by the pages on the ci-build (see [publisher-trust.md](publisher-trust.md)) |
| The author of an **IG** | The ImplementationGuide resource, every page and resource, and the IG's own folders | Change your template, or add scripts to the pages |

Your scripts and pages must stay safe whatever either of them writes. So the questions to ask of every
line are: *could a child template have replaced the file this reads?* and *could an IG have written
this value?*

## Where code lives

### 1. Everything a script runs or reads as configuration is in `scripts/` (A02, A04)

Ant files, stylesheets, jars and data files such as `groupings.txt` all go in `scripts/`
[src: BASE2-1.1.1 AUTHOR-RULES.md:9]. Name each one from `${ig.scripts}`:

```xml
<xslt in="${onGenerate.ig.source}xml" out="${ig.temp}/_data/info.json" style="${ig.scripts}/genJson.xslt"/>
<loadfile property="groupings" srcFile="${ig.scripts}/groupings.txt" encoding="UTF-8"/>
```

Never a relative path. The publisher sets the Ant project's basedir to the IG's root folder, so
`style="scripts/genJson.xslt"` runs whatever the IG puts at `<IG root>/scripts/genJson.xslt`
[src: PROBES-2026-11-17 RESULTS.md §3]. A mistyped `{$ig.scripts}` is the same mistake: Ant leaves it
as literal text, which makes the path relative.

### 2. Register every Ant file (A01, A02)

`config.json` names the main file in `script`, and every file it imports, directly or indirectly, in
`otherScripts` [src: BASE2-1.1.1 AUTHOR-RULES.md:10]:

```json
{
  "script": "scripts/ant.xml",
  "otherScripts": ["scripts/common.xml"],
  "targets": { "onLoad": "onLoad", "onGenerate": "onGenerate", "onCheck": "onCheck" }
}
```

`otherScripts` is required even when it is empty (`[]`). Ant files end in `.xml`, a harmless extension:
registering them is what makes the publisher notice a child that replaces one.

### 3. Stylesheets are `.xslt`, never `.xml` (A03)

`.xslt` isn't a harmless extension, so a child that ships one is flagged; a child that replaces a
`.xml` stylesheet isn't. `xsl:include` and `xsl:import` may name only other `.xslt` files in `scripts/`
[src: BASE2-1.1.1 AUTHOR-RULES.md:11].

### 4. Executables live in `scripts/`, under fixed names, with fixed arguments (A04, A05)

[src: BASE2-1.1.1 AUTHOR-RULES.md:12]

```xml
<java jar="${ig.scripts}/plantuml.jar" fork="true" failonerror="true">
  <arg line="-tsvg -o &quot;${ig.temp}/_includes&quot; &quot;${ig.root}/input/images-source/**.plantuml&quot;"/>
</java>
```

Arguments may use the publisher's fixed properties (`ig.scripts`, `ig.template`, `ig.temp`, `ig.root`)
and your own properties built only from them. If the program reads IG files, as here, it is reading
hostile content: make sure it can't be told by that content to include other files, fetch URLs or run
code (for PlantUML, its security profile).

## Files outside `scripts/`

### 5. Anything outside `scripts/` may have been replaced by a child (A04)

`content/`, `includes/`, `layouts/`, `data/`, `translations/` and the rest are page content
[src: BASE2-1.1.1 AUTHOR-RULES.md:16]. You may copy them, or pass them to a stylesheet as
text. Never:

- import them (`<import>`, `xsl:include`), run them, or `eval` them;
- load them as Ant properties (`<loadproperties>`, `<property file>`);
- let them choose a target, a file or a URL.

`<loadfile>` of `${ig.template}/translations/strings.xml` is acceptable only if the property is used as
text, for example passed to a stylesheet as a parameter.

## IG content is hostile

### 6. Nothing derived from the IG reaches a command, a URL, a path or `eval` (A05, A10)

That covers the ImplementationGuide resource (`${onLoad.ig.source}`, `${onGenerate.ig.source}`), its
pages, and any file generated from them [src: BASE2-1.1.1 AUTHOR-RULES.md:20]. It must not
reach:

- an `<exec>` or `<java>` argument;
- a `<get>` URL or destination;
- a file path outside the template and temp folders;
- JavaScript `eval`.

The only exceptions are rules 7, 8 and 11. Reading the IG with a stylesheet and writing the result to a
fixed file is fine. Using what the stylesheet produced to *choose* something is not.

### 7. A file name taken from IG content passes a strict check (A12)

New in the 16-rule version [src: BASE2-1.1.1 AUTHOR-RULES.md:21]. Match the name against a pattern of
the characters you expect, and stop with an error if it doesn't match; don't clean it up:

- ASCII letters, digits, `.`, `-` and `_` only;
- at most 100 characters;
- not starting with `.` (so no `..`, and no hidden files).

Use it only for a file in a folder of your own under temp, and check that the resolved path is still
inside that folder. In XSLT 1.0:

```xml
<xsl:variable name="name" select="f:id/@value"/>
<xsl:if test="$name = '' or string-length($name) &gt; 100 or starts-with($name, '.')
              or translate($name, 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-_', '') != ''">
  <xsl:message terminate="yes">'<xsl:value-of select="$name"/>' isn't a safe file name</xsl:message>
</xsl:if>
```

In Ant, check the value the same way before a task uses it (for example with `<condition>` and
`<matches pattern="^[A-Za-z0-9_\-][A-Za-z0-9._\-]{0,99}$" string="${name}"/>`, then `<fail unless=…>`).
The audit reports every path built from a property the publisher didn't set (A12); look at each one.

### 8. `<loadproperties>` of a generated file: fixed names, escaped values (A06)

[src: BASE2-1.1.1 AUTHOR-RULES.md:22] The stylesheet that writes the file fixes every property name,
escapes newlines and `\` in the values, and the values are used only as text.

**Line breaks.** A properties file has one property per line, so a value copied with its line breaks
writes properties of the IG's choosing. Ant properties can't be changed once set, so a property loaded
from the IG overrides the one your script sets later [src: PROBES-2026-11-17 RESULTS.md §1]:

```xml
<!-- unsafe: an IG version of "1.0.0&#xa;dir.schemas=/anywhere" sets dir.schemas -->
<xsl:value-of select="concat('igVersion=', f:version/@value, '&#xa;')"/>
<!-- line breaks become spaces -->
<xsl:value-of select="concat('igVersion=', normalize-space(f:version/@value), '&#xa;')"/>
```

**Backslashes** (new in the 16-rule version). `\` starts an escape in a properties file, and a `\` at the
end of a line continues the value on the next line. With line breaks removed but `\` left alone, an IG
version of `1.0.0\` joined the stylesheet's next line, `R4=Y`, onto the version, and `R4` was never set
[src: PROBES-2026-12-03 RESULTS.md §5]. Write every `\` as `\\`. XSLT 1.0 has no `replace()`, so use a
named template:

```xml
<xsl:template name="prop-escape">
  <xsl:param name="s"/>
  <xsl:choose>
    <xsl:when test="contains($s, '\')">
      <xsl:value-of select="concat(substring-before($s, '\'), '\\')"/>
      <xsl:call-template name="prop-escape">
        <xsl:with-param name="s" select="substring-after($s, '\')"/>
      </xsl:call-template>
    </xsl:when>
    <xsl:otherwise><xsl:value-of select="$s"/></xsl:otherwise>
  </xsl:choose>
</xsl:template>

<xsl:text>igVersion=</xsl:text>
<xsl:call-template name="prop-escape">
  <xsl:with-param name="s" select="normalize-space(f:version/@value)"/>
</xsl:call-template>
<xsl:text>&#xa;</xsl:text>
```

The values are still the IG's: use them only as text, never in a path, URL or argument (unless rule 7 or
11 allows it).

### 9. Inline JavaScript in an ant file only joins strings and sets properties (A07)

`<script>` and `<scriptdef>` may do what `appendArtifacts` does: read properties, join strings, set a
property [src: BASE2-1.1.1 AUTHOR-RULES.md:23]. No `eval`, `load`, `Function`, Java classes
or processes, and no `executeTarget` on a name that came from IG content. For JavaScript in the pages,
see rules 15 to 21.

```xml
<scriptdef name="appendArtifacts" language="javascript">
  <attribute name="files"/>
  self.project.setProperty("onGenerate.files",
    self.project.getProperty("onGenerate.files").concat(";").concat(attributes.get("files")));
</scriptdef>
```

### 10. Protect your scripts against variable injection (A05, A12)

Variable injection is a value your script picks up from the IG or from a child template (a file name, an
id, a link, a parameter) being pasted into something that is read again later, where characters in it
mean something [src: BASE2-1.1.1 AUTHOR-RULES.md:24-29]:

| The value goes into | The dangerous characters | What they do |
| --- | --- | --- |
| a properties file | a line break, `\` | add properties of the IG's choosing, or swallow the next one (rule 8; [probes](probes/2026-12-03/RESULTS.md)) |
| a file name or path | `../` | reach files outside the folder you meant |
| `<arg line="…">` | a space or a quote | add command-line arguments |
| XML | `&`, `<`, a `DOCTYPE` | add markup, or make the parser read other files |
| a value Ant reads as a property | `${…}` | expand into another property's value |

The rules' defences [src: BASE2-1.1.1 AUTHOR-RULES.md:31-35]:

- **Check** each such value against a strict pattern of the characters you expect, as in rule 7, and stop
  with an error if it doesn't match. Don't try to clean it up.
- **Pass values as separate arguments**: `<arg value="…"/>`, or `<param>` on `<xslt>`. Never paste them
  into a larger string such as `<arg line="…"/>` or the text of a stylesheet.
- **Escape** a value for where it ends up: XML-escape it for XML, URL-encode it for a URL.
- **Check the resolved path** is still inside the template or temp folder before using a value in it.

In XSLT, a check can be a `translate()` that removes the allowed characters and an `xsl:message
terminate="yes"` if anything is left:

```xml
<xsl:variable name="lang" select="f:definition/f:parameter[f:code/@value='i18n-lang']/f:value/@value"/>
<xsl:if test="translate($lang, 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ-', '') != ''">
  <xsl:message terminate="yes">i18n-lang '<xsl:value-of select="$lang"/>' isn't a language code</xsl:message>
</xsl:if>
```

The audit can't tell where a value came from. It reports a property it can't trace to the publisher's
fixed ones in a path, an argument or `<echo>` output, and any property pasted into `<arg line>` (A12);
look at each one.

### 11. Files and downloads the template is designed to produce for the IG (A10, A12)

New in the 16-rule version. Some templates must name a file, or part of a download URL, from IG content:
the HL7 template's proposed Jira specification file and its package list, for example. That is allowed
when all of these hold [src: BASE2-1.1.1 AUTHOR-RULES.md:36-40]:

- the value passes rule 7's check, except that a URL path may also contain `/`, provided it has no `..`
  or `//`;
- a file written outside temp goes only in the IG root, with a fixed prefix and extension (for example
  `FHIR-<name>.xml`);
- the value goes only into the path of a URL whose scheme and host are fixed (for example
  `https://github.com/HL7/JIRA-Spec-Artifacts/raw/master/xml/<name>.xml`), and `ig.networkprohibited` is
  honoured (rule 22);
- the download is optional: if the value doesn't match, or the download fails, the script skips it and
  the build goes on.

```xml
<target name="onGenerate.jira" if="jira.name.ok" unless="${ig.networkprohibited}">
  <get src="https://github.com/HL7/JIRA-Spec-Artifacts/raw/master/xml/${jira.name}.xml"
       dest="${ig.root}/FHIR-${jira.name}.xml" ignoreerrors="true"/>
</target>
```

Here `jira.name.ok` is set only when `jira.name` matched the pattern; when it didn't, the target is
skipped rather than failing the build. The audit reports such a `<get>` as a warning, with the
conditions, instead of an error, and says when it lacks `ignoreerrors="true"` (A10).

## Pre-process transforms

### 12. Name only your own `.xslt` files; a transform produces its main output only (A08, A11)

[src: BASE2-1.1.1 AUTHOR-RULES.md:44]

```json
"pre-process": [
  { "folder": "input/pagecontent", "relativePath": "_includes", "transform": "template/scripts/processPages.xslt" }
]
```

The path is relative to the IG root, so your own stylesheet is `template/scripts/<name>.xslt`. The
publisher runs pre-process stylesheets itself, on Saxon, with external access turned off, so
`xsl:include`, `xsl:import` and `document()` fail: each transform must be one self-contained file. From
3.0.5 `xsl:result-document` stops the transform [src: PROBES-2026-11-24 RESULTS.md §4]. Don't write to
any other output, and use no extension elements or functions (Xalan's `redirect`, Java calls) in any of
your stylesheets: the ones Ant runs aren't protected the same way.

## Jekyll

### 13. No Jekyll plugins or configuration, and no files a web server runs (A09)

[src: BASE2-1.1.1 AUTHOR-RULES.md:48] Jekyll's configuration can run code even with `--safe`, so from
3.0.10 the publisher gives Jekyll a configuration of its own and Jekyll reads nothing else. It holds the
kramdown settings the templates used to set (`toc_levels: 1..3`, `smart_quotes` and
`typographic_symbols`) [src: PUB-3.0.11 …/publisher/PublisherGenerator.java:4742-4752]. So:

- **Don't ship a `_config.yml`** (or `_config.yaml`, `_config.toml`). A template's is ignored, and the
  QA says so; an IG's stops the ci-build [src: PUB-3.0.11 …/publisher/PublisherBase.java:665-708].
  Anything you set there, such as `exclude`, has no effect: leave out of `content/` what shouldn't be
  published.
- **No `_plugins/` folder, `Gemfile`, `gems.rb` or symbolic links.** Jekyll runs with `--safe` and a
  fixed `--source`, and the publisher refuses to run it at all if there is a `Gemfile` or `gems.rb` (see
  [publisher-trust.md](publisher-trust.md#jekyll)). Write Liquid that needs nothing more.
- **Nothing in the output may be a file a web server runs or reads as its configuration**: `.php`,
  `.asp`, `.aspx`, `.shtml`, `.jsp`, `.cgi`, `web.config`, `.htaccess`, `.user.ini` and so on. Every
  extension counts, so `x.php.txt` is one too. The publisher stops any build, local or not, that has
  one; the publication process writes its own redirect files after the build
  [src: PUB-3.0.11 …/publisher/OutputFileSecurity.java:47-54] [src: PUB-3.0.11 …/publisher/HTMLInspector.java:1892-1905].

## Pages built with Liquid

### 14. Escape what you put into HTML (A13, A17)

Your layouts and includes build pages from values that come from the IG: titles, names, descriptions,
ids, links and the data files in `_data`. A value written into the page as it is puts any HTML or script
in it into the page, and the script then runs for everyone who reads the IG on build.fhir.org or hl7.org
[src: BASE2-1.1.1 AUTHOR-RULES.md:52-59]:

| Where the value goes | Write |
| --- | --- |
| text, or an attribute (always quoted) | `{{ value \| escape }}`, `title="{{ value \| escape }}"` |
| part of a URL | `{{ value \| url_encode }}` |
| a whole link the IG supplies | only if it starts with `http://`, `https://`, `mailto:` or a relative path, never `javascript:` (the publisher refuses one anywhere in a page: rule 19) |
| a script | an escaped `data-` attribute, read from your `.js` file: `data-name="{{ value \| escape }}"`. Never the script text: a page may have no inline scripts at all (rule 15) |
| which file to include | never a value the IG supplies directly (below) |
| FHIR markdown (descriptions, purpose, copyright…) | `markdownify`, without escaping, only where the output goes straight into a page, with a comment beside it saying so (below) |
| the template's own data, such as `translations/` strings | escape it too: a child template can replace it. Use `escape_once` where a value may already hold entities such as `&amp;` |

```liquid
<!-- unsafe -->
<h1>{{ site.data.ig.title }}</h1>
<script>var ig = {{ site.data.ig.name | jsonify }};</script>
<!-- safe -->
<h1>{{ site.data.ig.title | escape }}</h1>
<div id="ig" data-name="{{ site.data.ig.name | escape }}"></div>
{% comment %}FHIR markdown, into the page: the publisher checks the page after Jekyll{% endcomment %}{{ site.data.ig.description | markdownify }}
<h3>{{ site.data.stringsBase[include.lang]['Notes'] | escape_once }}:</h3>
```

Leave a value unescaped only if it is HTML the publisher has already produced, such as a rendered
narrative or fragment, and say so in a comment beside it [src: BASE2-1.1.1 AUTHOR-RULES.md:61].

**Kramdown is not trusted** (new in the 23-rule version). `markdownify` makes `javascript:` links and
event handlers out of plain markdown, with no HTML in it: `[x](javascript:...)`, or an attribute list
such as `{: onclick="..."}`. So a FHIR markdown value with no HTML in it can still become script
[src: BASE2-1.1.1 AUTHOR-RULES.md:58]. `markdownify` is allowed only where its output goes straight into
a page (a layout or include that produces HTML), because the publisher checks the page after Jekyll and
refuses that script (rules 18, 19). Never use it for anything that is processed further: `_data`, a
`.js` or `.json` file, or a value a script reads (rules 20, 21). The audit reports `markdownify` in
those (A17).

**Includes.** An `{% include %}` may name a file built from values the publisher or the template itself
sets, such as the page's intro or notes include, the language code or the format; never from a value
the IG supplies directly. Jekyll `--safe` keeps includes inside `_includes`
[src: BASE2-1.1.1 AUTHOR-RULES.md:56-57]. So `{% include {{include.lang}}/menu.xml %}`, as
fhir2.base.template writes it, is allowed. The audit can't tell where a value came from, so it reports
each include built from one as a warning (A13). The publisher's own per-page placeholders, such as
`{{[id]}}` and `{{[lang]}}`, are filled in before Jekyll runs; they aren't Liquid values, and the audit
skips them.

## JavaScript in the pages

New in the 23-rule version, with the checks in IG Publisher 3.0.10. The publisher checks every page the
IG produces, after Jekyll, and refuses script that didn't come from a trusted template or from the
publisher itself [src: BASE2-1.1.1 AUTHOR-RULES.md:65]. On the ci-build, and in a build for publication,
that stops the build; in an HL7 IG built locally it is an error, and in any other a warning
[src: PUB-3.0.11 …/publisher/HTMLInspector.java:2019-2040]. Rules 15 to 19 say what the publisher checks; 20
and 21 are what it can't check for you. See
[publisher-trust.md](publisher-trust.md#the-pages-scripts) for how it does it.

### 15. No inline scripts (A14)

[src: BASE2-1.1.1 AUTHOR-RULES.md:67] Every `<script>` that runs has a `src`. A `<script>` with
JavaScript in it is refused, whoever wrote it. Data blocks are fine, since the browser doesn't run them:
`type="application/json"`, `application/ld+json` or `text/plain`. Any other type, or none, is a script
[src: PUB-3.0.11 …/publisher/HTMLInspector.java:1728-1756].

```html
<!-- refused -->
<script>$(function () { initTabs(); });</script>
<!-- fine: the code is in a file, and the page names it -->
<script type="text/javascript" src="assets/js/tabs.js"> </script>
```

### 16. Scripts are `.js` files in your `content/` folder (A14)

[src: BASE2-1.1.1 AUTHOR-RULES.md:68]

- **Relative `src` only.** On the ci-build a page may load only a script whose content is exactly that of
  a `.js` file in your released template, or one of the publisher's own
  [src: PUB-3.0.11 …/publisher/TrustedScripts.java:12-24]. The publisher records the `.js` files of a trusted
  template only when it is a trusted id at a released version, from the package cache; a child template
  (or an IG) that replaces one of your scripts with its own content has a script that won't load
  [src: PUB-3.0.11 …/templates/TemplateManager.java:444-455].
- **Not from the site root, and not percent-encoded** (from 3.0.11). A `src` that starts with `/`
  resolves against the server's root, not the IG's folder, and a browser decodes `%2e%2e/` where the
  publisher doesn't, so the publisher refuses both [src: PUB-3.0.11 …/publisher/PageScriptPolicy.java:302-348].
- **From other hosts, only these**: `https://hl7.org/fhir/history-cm.js`,
  `https://hl7.org/fhir/assets-hist/js/jquery.js` and `https://hl7.org/fhir/plain-lang.js`, and Google
  Analytics as `https://www.googletagmanager.com/gtag/js?id=G-...`. Any other Google Tag Manager script
  is refused, because a `GTM-` container runs whatever JavaScript its owner sets up
  [src: PUB-3.0.11 …/publisher/HTMLInspector.java:1790-1833]. If you take an analytics id from the IG, only
  use it if it is a `G-` id.

### 17. Load the publisher's script on every page (A14)

[src: BASE2-1.1.1 AUTHOR-RULES.md:69] `fhir-publisher-scripts.js` goes beside `fhir-table-scripts.js`:

```html
<script type="text/javascript" src="fhir-table-scripts.js"> </script>
<script type="text/javascript" src="fhir-publisher-scripts.js"> </script>
```

The publisher writes it into the output and trusts it
[src: PUB-3.0.11 …/publisher/PublisherGenerator.java:861-881]. Its generated content has no scripts of its
own: tables, buttons, validation links, data set pages and the plain language box put their values in
`data-` attributes, and this script sets them up. The language redirect pages give their languages in
`<body data-langs="...">`, for `assets/js/lang-redirects.js`. Without the script these parts of the page
silently don't work; nothing stops the build.

### 18. No event handlers, and the content security policy comes first (A15)

[src: BASE2-1.1.1 AUTHOR-RULES.md:70]

**No `on...` attribute**, in your pages or in the HTML your scripts build: no `onclick`, `onload`,
`onchange` and so on. Name what a click, a change or typing does with `data-fhir-action="..."` (its
arguments in other `data-` attributes, such as `data-fhir-target`), and handle it in your `.js` file, or
use one of the actions `fhir-publisher-scripts.js` already has
[src: PUB-3.0.11 …/publisher/PageScriptPolicy.java:364-420]:

```html
<!-- refused -->
<a href="#" onclick="toggle('{{ page.id | escape }}')">Show</a>
<!-- fine -->
<a href="#" data-fhir-action="toggle" data-fhir-target="{{ page.id | escape }}">Show</a>
```

**The content security policy first.** Straight after `<head>`, in every page you make (your page
header, a search form, any page with its own `<head>`), before anything else:

```liquid
<head>{% if site.data.fhir.csp %}<meta http-equiv="Content-Security-Policy" content="{{site.data.fhir.csp | escape}}"/>{% endif %}
```

The publisher sets `site.data.fhir.csp` on the ci-build and in builds for publication
[src: PUB-3.0.11 …/publisher/PublisherGenerator.java:3263-3266], and then stops the build if a page
doesn't start with it [src: PUB-3.0.11 …/publisher/HTMLInspector.java:497-509]. The browser then refuses
inline scripts, event handlers and `javascript:` URLs, whatever gets past the checks: the policy allows
scripts from the page's own site, Google Analytics and the three hl7.org scripts, with no `eval`, no
plugins and no `<base>` [src: PUB-3.0.11 …/publisher/PageScriptPolicy.java:42-53]. It isn't set in other
builds, because `'self'` stops scripts on pages opened from disk. A Liquid comment before the `<meta>`
is fine; fhir2.base.template 1.1.1 has one there.

### 19. No URL runs script (A16)

[src: BASE2-1.1.1 AUTHOR-RULES.md:71] The publisher reads every URL as a browser does (any case, spaces
and controls at the ends dropped, tabs and line breaks dropped anywhere) and refuses
[src: PUB-3.0.11 …/publisher/PageScriptPolicy.java:364-420]:

- `javascript:`, `vbscript:` or `livescript:` in any `href`, `src`, `action`, `formaction`, `data`,
  `xlink:href`, `poster` and so on, and in an SVG animation that sets a link;
- a `data:` URL as the content of an `iframe`, `frame`, `object` or `embed`;
- `<base>` (it moves every relative script to another host) and `srcdoc` (a whole page in an attribute);
- script in a `<meta http-equiv>`, such as a refresh to `javascript:`: that stops any build at once.

It also checks the files that aren't pages, because a browser runs what is in a file it opens, whatever
the link that got it there [src: PUB-3.0.11 …/publisher/HTMLInspector.java:1921-1943]:

- an XML file may not have an `xml-stylesheet`, or anything active in the XHTML, SVG or MathML
  namespaces;
- a file whose extension gives it no type may not start with `<`: give it an `.html` or `.txt`
  extension;
- compressed SVG (`.svgz`) isn't allowed: use `.svg`.

### 20. A `.js` file with front matter is run through Jekyll: `jsonify` each value (A17)

[src: BASE2-1.1.1 AUTHOR-RULES.md:72] A `.js` file that starts with `---` is a Jekyll page. Its output is
trusted because its source in your template is [src: PUB-3.0.11 …/publisher/TrustedScripts.java:62-82],
so whatever it takes from the IG is data, and must stay data: write each value with `jsonify`, which in a
`.js` file (unlike in a page) is enough. Never `markdownify` a value here (rule 14): nothing checks the
HTML kramdown makes. If a script needs the IG's markdown as HTML, use the HTML the publisher renders for
it (rule 21).

```liquid
---
---
window.igInfo = {
  "title": {{ site.data.fhir.ig.title | jsonify }},
  "notes": {{ site.data.stringsBase.en['Notes'] | default: 'Notes' | jsonify }}
};
```

### 21. Don't build HTML from IG data in your scripts (A17)

[src: BASE2-1.1.1 AUTHOR-RULES.md:73] The publisher checks the pages, but it can't see what your scripts
put into a page when it runs. So a script that inserts data from the IG (descriptions, titles,
narratives, the translations a child template can replace) inserts it as text:

```js
// refused by the rule: an <img onerror> in the value runs, even in an element that isn't in the page
cell.innerHTML = row.title;
$('<div>').html(row.description).text();
// fine
cell.textContent = row.title;
new DOMParser().parseFromString(row.descriptionHtml, 'text/html').body.textContent;
```

- Use `textContent` or jQuery `.text()`, never `innerHTML`, `outerHTML`, `insertAdjacentHTML`,
  `document.write`, jQuery `.html()`, `.append()` of a string or `$('<div>').html(...)`.
- To get the text out of some HTML, use `DOMParser`, which runs nothing.
- Where the IG's content has to be shown as HTML, render it into the page with Liquid (escaped as in rule
  14), where the publisher checks it, and have your script show, hide or move it.
- The one exception is HTML the publisher renders for scripts to insert, which has nothing active in it:
  `descriptionHtml` in `site.data.resources` and `artifactDescriptionsHtml` in `site.data.fhir.ig`. The
  publisher also checks the HTML in the data files that scripts insert into pages,
  `artifacts-table-data.js` and the narratives in a dataset's `NAME-data.js`
  [src: PUB-3.0.11 …/publisher/PageScriptPolicy.java:166-243]. A script that adds a new data file like
  these must have the publisher check it too.

The audit can't tell where the HTML a script inserts comes from, so it reports each file that inserts
HTML as a warning to look at (A17). A library you ship unchanged (jQuery, Bootstrap) will be reported
too: say so in the review.

## Network

### 22. `<get>` only fixed URLs, and honour `ig.networkprohibited` (A10)

[src: BASE2-1.1.1 AUTHOR-RULES.md:77] A URL may be built from fixed parts, such as a macro
attribute every caller passes as a literal; rule 11 is the only exception. Gate every target that
fetches on the property's **value**:

```xml
<target name="onGenerate.r4-schemas" if="R4" unless="${ig.networkprohibited}">
  <getSchemas version="R4" url="http://hl7.org/fhir/R4/"/>
</target>
```

The publisher always sets `ig.networkprohibited`, to `true` or `false`, so `unless="ig.networkprohibited"`
(the name) means "never run", and leaving the gate off means "always run"
[src: PROBES-2026-11-17 RESULTS.md §2]. A `<get>` inside a `<macrodef>` is gated by the targets that use
the macro.

## Changes

### 23. Have changes reviewed before release

Any change to a trusted template's `scripts/`, `config.json` or `.js` files is reviewed against these
rules by another person and by AI before it's released, and adding a template to the trusted list is
agreed with the FHIR Product Director first [src: BASE2-1.1.1 AUTHOR-RULES.md:81]. See
[review.md](review.md).
