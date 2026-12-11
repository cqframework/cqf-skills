#!/usr/bin/env python3
"""Audit CQL ModelInfo XML files. Requires Python 3.8+ (standard library only).

Subcommands:

  compare A.xml B.xml [--strict]
      Compare two copies of a ModelInfo by what they define, not by their text: root attributes, the
      types and their attributes (retrievable, primaryCodePath, baseType, label, ...), element
      structure, contexts, context relationships and conversions. By default documentation attributes
      (description, definition, comment) and binding, search and constraint children are ignored, so a
      "detailed" ModelInfo can be compared with a stripped one. --strict compares those too.
      Exit status: 0 if they define the same model, 1 if they differ.

  conversions MODELINFO.xml HELPERS.cql [HELPERS2.cql ...]
      Check every conversionInfo against the function overloads defined in the helper libraries (by
      function name and argument type), report duplicate conversions, primitive types (lowercase names)
      with no conversion directly or through a base type, and To* overloads that no conversionInfo uses.
      Exit status: 0 if every conversion has a matching overload, 1 otherwise.

  relationships MODELINFO.xml
      Check every contextRelationship. Errors: the context is not defined by a contextInfo, or
      relatedKeyElement is not a simple dotted name (for example a FHIRPath fragment such as
      "where(resolve() is Patient)"). Notes: relatedKeyElement names neither an element nor a search of
      the type or its base types; ModelInfo derived from FHIR compartment definitions often uses a
      compartment parameter name or the last segment of a backbone path here (e.g. Claim "party" for
      payee.party), so these are reported for review, not as errors. --verbose lists each note. Reports malformed paths (for example FHIRPath fragments such as
      "where(resolve() is Patient)") and duplicate relationships.
      Exit status: 0 if there are no errors, 1 otherwise. Duplicates and notes alone do not fail.
"""
import argparse
import re
import sys
import xml.etree.ElementTree as ET

NS = {'m': 'urn:hl7-org:elm-modelinfo:r1'}
DOC_ATTRS = {'description', 'definition', 'comment'}
METADATA_CHILDREN = {'binding', 'search', 'constraint'}


def load(path):
    try:
        root = ET.parse(path).getroot()
    except (OSError, ET.ParseError) as e:
        sys.exit('error: cannot read ModelInfo %s: %s' % (path, e))
    if root.tag != '{urn:hl7-org:elm-modelinfo:r1}modelInfo':
        sys.exit('error: %s is not a ModelInfo (root element %s)' % (path, root.tag))
    return root


def tag(e):
    return e.tag.split('}', 1)[-1]


def canon(e, strict):
    attrs = tuple(sorted((k, v) for k, v in e.attrib.items() if strict or k not in DOC_ATTRS))
    kids = tuple(canon(c, strict) for c in e if strict or tag(c) not in METADATA_CHILDREN)
    return (tag(e), attrs, kids)


def compare(a_path, b_path, strict):
    a, b = load(a_path), load(b_path)
    out = []
    if a.attrib != b.attrib:
        out.append('root attributes differ: %s vs %s' % (dict(a.attrib), dict(b.attrib)))
    ta = {t.get('name'): t for t in a.findall('m:typeInfo', NS)}
    tb = {t.get('name'): t for t in b.findall('m:typeInfo', NS)}
    for n in sorted(set(ta) - set(tb)):
        out.append('type only in A: %s' % n)
    for n in sorted(set(tb) - set(ta)):
        out.append('type only in B: %s' % n)
    for n in sorted(set(ta) & set(tb)):
        x, y = ta[n], tb[n]
        keys = sorted(set(x.attrib) | set(y.attrib))
        diffs = ['%s: %r vs %r' % (k.split('}', 1)[-1], x.get(k), y.get(k)) for k in keys if x.get(k) != y.get(k)]
        if diffs:
            out.append('type %s attributes differ: %s' % (n, '; '.join(diffs)))
        ex = {e.get('name'): e for e in x.findall('m:element', NS)}
        ey = {e.get('name'): e for e in y.findall('m:element', NS)}
        for en in sorted(set(ex) ^ set(ey)):
            out.append('type %s element %s only in %s' % (n, en, 'A' if en in ex else 'B'))
        for en in sorted(set(ex) & set(ey)):
            if canon(ex[en], strict) != canon(ey[en], strict):
                out.append('type %s element %s differs' % (n, en))
        rel = lambda t: sorted((r.get('context'), r.get('relatedKeyElement')) for r in t.findall('m:contextRelationship', NS))
        if rel(x) != rel(y):
            out.append('type %s context relationships differ: %s vs %s' % (n, rel(x), rel(y)))
        if strict:
            others = lambda t: [canon(c, True) for c in t if tag(c) not in ('element', 'contextRelationship')]
            if others(x) != others(y):
                out.append('type %s bindings, searches or other children differ' % n)
    for what in ('conversionInfo', 'contextInfo', 'requiredModelInfo'):
        sa = sorted(canon(c, True) for c in a.findall('m:' + what, NS))
        sb = sorted(canon(c, True) for c in b.findall('m:' + what, NS))
        if sa != sb:
            only_a = [c for c in sa if c not in sb]
            only_b = [c for c in sb if c not in sa]
            out.append('%s differs: only in A %s; only in B %s' % (what, [dict(c[1]) for c in only_a], [dict(c[1]) for c in only_b]))
    if out:
        print('A = %s\nB = %s' % (a_path, b_path))
        print('\n'.join(out))
        print('%d difference(s)' % len(out))
        return 1
    print('same model%s: %d types, %d conversions, %d contexts' % (
        '' if strict else ' (ignoring documentation, bindings, searches and constraints)',
        len(ta), len(a.findall('m:conversionInfo', NS)), len(a.findall('m:contextInfo', NS))))
    return 0


FUNC_RE = re.compile(r'define\s+(?:(?:public|private)\s+)?(?:fluent\s+)?function\s+(?:"([^"]+)"|(\w+))\s*\(\s*'
                     r'(?:"[^"]+"|\w+)\s+((?:\w+\.)?"?[\w.]+"?(?:<[^>]*>)?)\s*\)')


def helper_overloads(paths, model, model_types):
    """{(library, function): {qualified argument type}} for single-argument functions."""
    overloads = {}
    for path in paths:
        try:
            src = open(path, encoding='utf-8').read()
        except OSError as e:
            sys.exit('error: cannot read %s: %s' % (path, e))
        m = re.search(r'^\s*library\s+(?:"([^"]+)"|([\w.]+))', src, re.M)
        if not m:
            sys.exit('error: no library declaration in %s' % path)
        lib = (m.group(1) or m.group(2)).split('.')[-1]
        for f in FUNC_RE.finditer(src):
            name = f.group(1) or f.group(2)
            arg = re.sub(r'\s+', '', f.group(3).replace('"', ''))
            if '<' in arg and len(arg) > 60:
                arg = arg.split('<', 1)[0] + '<...>'
            if '.' not in arg:
                # An unqualified type resolves to the model when the model defines it, else to System.
                arg = ('%s.%s' % (model, arg)) if arg in model_types else 'System.' + arg
            overloads.setdefault((lib, name), set()).add(arg)
    return overloads


def conversions(model_path, helper_paths):
    root = load(model_path)
    model = root.get('name')
    types = {t.get('name'): t for t in root.findall('m:typeInfo', NS)}
    conv = [(c.get('fromType'), c.get('toType'), c.get('functionName')) for c in root.findall('m:conversionInfo', NS)]
    overloads = helper_overloads(helper_paths, model, set(types))
    problems = 0

    missing = []
    for f, t, fn in conv:
        lib, _, name = fn.rpartition('.')
        if f not in overloads.get((lib, name), set()):
            missing.append('%s -> %s via %s' % (f, t, fn))
    print('%d conversion(s); %d without a matching helper overload' % (len(conv), len(missing)))
    for m in missing:
        print('  MISSING OVERLOAD: ' + m)
    problems += len(missing)

    unknown = sorted({f for f, _, _ in conv if f.startswith(model + '.') and f.split('.', 1)[1] not in types})
    for u in unknown:
        print('  UNKNOWN fromType (not a type in the model): ' + u)
    problems += len(unknown)

    dups = sorted({c for c in conv if conv.count(c) > 1})
    for d in dups:
        print('  DUPLICATE conversion: %s -> %s via %s' % d)
    multi = sorted({f for f, _, _ in conv if sum(1 for c in conv if c[0] == f) > 1} - {d[0] for d in dups})
    for f in multi:
        print('  NOTE: %s has more than one conversion' % f)

    direct = {f: t for f, t, _ in conv}
    print('primitive types (lowercase names) and their conversion:')
    for n in sorted(types):
        if not n[:1].islower() or '.' in n:
            continue
        cur, seen = '%s.%s' % (model, n), set()
        while cur and cur not in direct and cur.startswith(model + '.') and cur not in seen:
            seen.add(cur)
            cur = types.get(cur.split('.', 1)[1], ET.Element('x')).get('baseType')
        target = direct.get(cur)
        via = '' if cur == '%s.%s' % (model, n) else ' (via %s)' % cur
        print('  %s.%s -> %s%s' % (model, n, target or 'NONE', via if target else ''))

    used = {(fn.rpartition('.')[0], fn.rpartition('.')[2], f) for f, _, fn in conv}
    unused = sorted('%s.%s(%s)' % (lib, name, arg) for (lib, name), args in overloads.items()
                    if name.startswith('To') for arg in args if (lib, name, arg) not in used)
    print('To* overloads with no conversionInfo (review; most are helpers rather than conversions):')
    for u in unused:
        print('  ' + u)
    return 1 if problems else 0


PATH_RE = re.compile(r'[A-Za-z_]\w*(\.[A-Za-z_]\w*)*')


def relationships(model_path, verbose=False):
    root = load(model_path)
    model = root.get('name')
    types = {t.get('name'): t for t in root.findall('m:typeInfo', NS)}
    contexts = {c.get('name') for c in root.findall('m:contextInfo', NS)}

    def elements(t):
        names, seen = set(), set()
        while t is not None and t.get('name') not in seen:
            seen.add(t.get('name'))
            names |= {e.get('name') for e in t.findall('m:element', NS)}
            names |= {x.get('name') for x in t.findall('m:search', NS)}
            base = t.get('baseType') or ''
            t = types.get(base.split('.', 1)[1]) if base.startswith(model + '.') else None
        return names

    errors, warnings, notes, total = [], [], [], 0
    for n in sorted(types):
        rels = [(r.get('context'), r.get('relatedKeyElement') or '') for r in types[n].findall('m:contextRelationship', NS)]
        total += len(rels)
        if not rels:
            continue
        own = elements(types[n])
        for ctx, path in sorted(set(rels)):
            if ctx not in contexts:
                errors.append('%s: context %r is not defined by a contextInfo' % (n, ctx))
            if not PATH_RE.fullmatch(path):
                errors.append('%s (%s): relatedKeyElement %r is not a simple element path' % (n, ctx, path))
            elif path.split('.', 1)[0] not in own:
                notes.append('%s (%s): relatedKeyElement %r is neither an element nor a search of the type' % (n, ctx, path))
        for rel in sorted(set(rels)):
            count = rels.count(rel)
            if count > 1:
                warnings.append('%s (%s): relatedKeyElement %r appears %d times' % (n, rel[0], rel[1], count))
    print('%d context relationship(s); %d error(s), %d duplicate warning(s), %d note(s)'
          % (total, len(errors), len(warnings), len(notes)))
    for e in errors:
        print('  ERROR: ' + e)
    for w in warnings:
        print('  WARNING: ' + w)
    if verbose:
        for x in notes:
            print('  NOTE: ' + x)
    elif notes:
        print('  (%d note(s) not shown; use --verbose to list them)' % len(notes))
    return 1 if errors else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description='Audit CQL ModelInfo XML files.')
    sub = ap.add_subparsers(dest='cmd', required=True)
    c = sub.add_parser('compare', help='compare two ModelInfo copies by what they define')
    c.add_argument('a')
    c.add_argument('b')
    c.add_argument('--strict', action='store_true', help='also compare documentation, bindings, searches, constraints')
    v = sub.add_parser('conversions', help='check conversionInfo against helper library overloads')
    v.add_argument('modelinfo')
    v.add_argument('helpers', nargs='+')
    r = sub.add_parser('relationships', help='check contextRelationship elements')
    r.add_argument('modelinfo')
    r.add_argument('--verbose', action='store_true', help='list relatedKeyElement names that do not resolve')
    a = ap.parse_args(argv)
    if a.cmd == 'compare':
        return compare(a.a, a.b, a.strict)
    if a.cmd == 'relationships':
        return relationships(a.modelinfo, a.verbose)
    return conversions(a.modelinfo, a.helpers)


if __name__ == '__main__':
    sys.exit(main())
