#!/usr/bin/env python3
"""Generate a Markdown documentation page from a CQL ModelInfo XML file.

Requires Python 3.8+ (standard library only). Deterministic: the same ModelInfo and options always
produce the same page.

The page documents, in this order:
  1. Retrievable Types (class name, base type, label, primary code path)
  2. Implicit Conversions (conversionInfo), with the types that convert through a base type
  3. Contexts (contextInfo), with Context Relationships for each retrievable type as a sub-section
  4. Non-Retrievable Types: Data Types, Backbone Elements and Code Types
Sections with nothing to list are left out.

Usage:
  python gen_modelinfo_docs.py MODELINFO.xml -o PAGE.md [options]

Options:
  --type-link TEMPLATE  Link retrievable type names. Placeholders: {name}, {lower}, {label},
                        {identifier}, {qualified}. For the base FHIR model in an IG:
                        '{{site.data.fhir.path}}{lower}.html'
  --library-link URL    Link to the ModelInfo Library page, used in the default intro.
  --mark CLASS          Add a kramdown class to every generated block (e.g. new-content).
  --intro-file FILE     Markdown to use instead of the default introduction.
  --trailer-file FILE   Markdown to append after the generated sections.
  --context-order LIST  Comma-separated context names to list first, in the Contexts table and as the
                        Context Relationships columns (default: the order in the ModelInfo).
  --helper-link N=URL   Link the conversion function library N (e.g. FHIRHelpers=Library-FHIRHelpers.html)
                        in the Implicit Conversions text. Repeatable.
"""
import argparse
import os
import sys
import xml.etree.ElementTree as ET

NS = {'m': 'urn:hl7-org:elm-modelinfo:r1'}
XSI_TYPE = '{http://www.w3.org/2001/XMLSchema-instance}type'


class Page:
    def __init__(self, mark):
        self.lines = []
        self.mark = mark

    def _cls(self, base=None):
        parts = [p for p in (base, ('.' + self.mark) if self.mark else None) if p]
        return parts

    def raw(self, text=''):
        self.lines.append(text)

    def heading(self, level, title, anchor):
        self.raw('#' * level + ' ' + title)
        self.raw('{: #' + ' '.join([anchor] + self._cls()) + '}')
        self.raw()

    def para(self, text):
        self.raw(text)
        if self.mark:
            self.raw('{:.' + self.mark + '}')
        self.raw()

    def table(self, header, rows):
        self.raw('|' + '|'.join(header) + '|')
        self.raw('|' + '---|' * len(header))
        for r in rows:
            self.raw('|' + '|'.join(r) + '|')
        self.raw('{: ' + ' '.join(self._cls('.grid')) + '}')
        self.raw()

    def text(self):
        return '\n'.join(self.lines).rstrip('\n') + '\n'


def tick(v):
    return '`' + v + '`' if v else ''


def local(qualified):
    return qualified.split('.', 1)[1] if '.' in qualified else qualified


def load(path):
    try:
        root = ET.parse(path).getroot()
    except (OSError, ET.ParseError) as e:
        sys.exit('error: cannot read ModelInfo %s: %s' % (path, e))
    if root.tag != '{urn:hl7-org:elm-modelinfo:r1}modelInfo':
        sys.exit('error: %s is not a ModelInfo (root element %s)' % (path, root.tag))
    return root


def classify(root):
    model = root.get('name')
    types = sorted(root.findall('m:typeInfo', NS), key=lambda t: t.get('name').lower())
    conversions = root.findall('m:conversionInfo', NS)
    qual = lambda t: (t.get('namespace') or model) + '.' + t.get('name')
    by_qual = {qual(t): t for t in types}

    # Code types: capitalized, non-backbone types of this model that convert to System.String with a
    # ToString function (the types generated for required-binding code elements). Lowercase primitive
    # types that also convert with ToString (e.g. FHIR.string) are not code types.
    code_quals = set()
    for c in conversions:
        f = c.get('fromType')
        n = local(f)
        if (c.get('functionName', '').endswith('.ToString') and c.get('toType') == 'System.String'
                and f in by_qual and n[:1].isupper() and '.' not in n):
            code_quals.add(f)

    retrievable = [t for t in types if t.get('retrievable') == 'true']
    non = [t for t in types if t.get('retrievable') != 'true']
    code_types = [t for t in non if qual(t) in code_quals]
    backbone = [t for t in non if '.' in t.get('name') and qual(t) not in code_quals]
    data_types = [t for t in non if t not in code_types and t not in backbone]
    other_conv = [c for c in conversions if c.get('fromType') not in code_quals]
    code_conv = [c for c in conversions if c.get('fromType') in code_quals]
    return dict(model=model, qual=qual, by_qual=by_qual, retrievable=retrievable,
                code_types=code_types, backbone=backbone, data_types=data_types,
                other_conv=other_conv, code_conv=code_conv)


def derived_conversions(info, conversions):
    """Types (not backbone, not code types) without a declared conversion whose base-type chain reaches
    a type with one. Returns {converted base: [derived types]}."""
    direct = {c.get('fromType') for c in conversions}
    result = {}
    for t in info['data_types'] + info['retrievable']:
        q = info['qual'](t)
        if q in direct:
            continue
        cur, seen = t.get('baseType'), set()
        while cur and cur not in direct and cur in info['by_qual'] and cur not in seen:
            seen.add(cur)
            cur = info['by_qual'][cur].get('baseType')
        if cur in direct:
            result.setdefault(cur, []).append(q)
    return result


def link(template, t, qualified):
    if not template:
        return tick(qualified)
    # Plain token replacement (not str.format), so Liquid such as {{site.data.fhir.path}} passes through.
    values = {'{name}': t.get('name'), '{lower}': t.get('name').lower(), '{label}': t.get('label') or '',
              '{identifier}': t.get('identifier') or '', '{qualified}': qualified}
    href = template
    for token, value in values.items():
        href = href.replace(token, value)
    return '[%s](%s)' % (t.get('name'), href)


def generate(root, type_link=None, library_link=None, mark=None, intro=None, trailer=None, context_order=None,
             helper_links=None):
    info = classify(root)
    model, qual = info['model'], info['qual']
    version = root.get('version')
    conversions = root.findall('m:conversionInfo', NS)
    contexts = root.findall('m:contextInfo', NS)
    if context_order:
        defined = [c.get('name') for c in contexts]
        unknown = [n for n in context_order if n not in defined]
        if unknown:
            sys.exit('error: --context-order names undefined context(s) %s; defined: %s' % (unknown, defined))
        rank = {n: i for i, n in enumerate(context_order)}
        contexts = sorted(contexts, key=lambda c: (rank.get(c.get('name'), len(rank)), defined.index(c.get('name'))))
    p = Page(mark)

    if intro is None:
        name = '%s ModelInfo' % model
        ref = '[%s](%s)' % (name, library_link) if library_link else name
        p.para('This topic documents the content of the %s (version %s), including the retrievable types it '
               'defines, the implicit conversions it declares, the contexts it supports and the context '
               'relationships defined for each retrievable type, and the non-retrievable types it defines.'
               % (ref, version))
        p.para('> NOTE: The tables in this topic are generated from the ModelInfo, and are provided for '
               'reference. The ModelInfo itself is the normative source for this information.')
    else:
        p.raw(intro.rstrip('\n'))
        p.raw()

    if info['retrievable']:
        p.heading(3, 'Retrievable Types', 'retrievable-types')
        p.para('Retrievable types are the types that can be the subject of a retrieve expression in CQL. The '
               'following table lists the retrievable types defined in the ModelInfo, together with the base '
               'type, label, and primary code path established for each. The primary code path is the path '
               'used for terminology filtering when a retrieve does not specify a code path; where no primary '
               'code path is defined, a retrieve of that type must specify a code path in order to use a '
               'terminology filter.')
        p.table(['Class Name', 'Base Type', 'Label', 'Primary Code Path'],
                [[link(type_link, t, qual(t)), tick(t.get('baseType')), t.get('label') or '',
                  tick(t.get('primaryCodePath'))] for t in info['retrievable']])

    if conversions:
        p.heading(3, 'Implicit Conversions', 'implicit-conversions')
        libs = sorted({c.get('functionName').split('.', 1)[0] for c in conversions if '.' in c.get('functionName', '')})
        helper_links = helper_links or {}
        lib_names = ['[%s](%s)' % (n, helper_links[n]) if n in helper_links else n for n in libs]
        lib_text = (' in the %s %s, so libraries that make use of these conversions must include %s'
                    % (' and '.join(lib_names), 'library' if len(libs) == 1 else 'libraries',
                       'it' if len(libs) == 1 else 'them')) if libs else ''
        p.para('The ModelInfo declares implicit conversions from model types to CQL System types, so that '
               'model-typed values can be used directly in CQL expressions that expect CQL System types. Each '
               'conversion is performed by invoking the identified function%s. The following table lists the '
               'implicit conversions declared in the ModelInfo:' % lib_text)
        rows = [[tick(c.get('fromType')), tick(c.get('toType')), tick(c.get('functionName'))]
                for c in sorted(info['other_conv'], key=lambda c: (c.get('fromType').lower(), c.get('toType')))]
        code_fns = sorted({(c.get('toType'), c.get('functionName')) for c in info['code_conv']})
        for to_type, fn in code_fns:
            rows.append(['Each of the [Code Types](#code-types)', tick(to_type), tick(fn)])
        p.table(['From Type', 'To Type', 'Conversion Function'], rows)
        derived = derived_conversions(info, conversions)
        if derived:
            groups = ['%s (derived from %s)' % (', '.join(tick(d) for d in sorted(ds, key=str.lower)), tick(base))
                      for base, ds in sorted(derived.items(), key=lambda kv: kv[0].lower())]
            p.para('Because a conversion declared for a type also applies to the types derived from it, the '
                   'following types are converted using the conversion of their base type: '
                   + '; '.join(groups) + '.')

    if contexts:
        p.heading(3, 'Contexts', 'contexts')
        p.para('The following table lists the contexts defined in the ModelInfo. The context of a CQL library '
               'is established with a `context` declaration.')
        rows = []
        for c in contexts:
            ct = c.find('m:contextType', NS)
            ct_name = ('%s.%s' % (ct.get('namespace') or model, ct.get('name'))) if ct is not None else ''
            rows.append([c.get('name'), tick(ct_name), tick(c.get('keyElement')), tick(c.get('birthDateElement'))])
        p.table(['Context', 'Context Type', 'Key Element', 'Birth Date Element'], rows)

        names = [c.get('name') for c in contexts]
        rel_rows = []
        for t in info['retrievable']:
            rels = t.findall('m:contextRelationship', NS)
            if not rels:
                continue
            by_ctx = {}
            for r in rels:
                elems = by_ctx.setdefault(r.get('context'), [])
                if r.get('relatedKeyElement') not in elems:
                    elems.append(r.get('relatedKeyElement'))
            extra = sorted(set(by_ctx) - set(names))
            if extra:
                sys.exit('error: %s has a contextRelationship to undefined context(s) %s' % (qual(t), extra))
            rel_rows.append([link(type_link, t, qual(t))] + [', '.join(tick(e) for e in by_ctx.get(n, [])) for n in names])
        if rel_rows:
            p.heading(4, 'Context Relationships', 'context-relationships')
            p.para('Context relationships define how a retrievable type is related to each context, and are used '
                   'to restrict the results of a retrieve to the data associated with the current context. The '
                   'following table lists, for each retrievable type that defines context relationships, the '
                   'element(s) that relate the type to each context.')
            p.table(['Class Name'] + names, rel_rows)

    groups = [('Data Types', 'data-types', info['data_types'],
               'The following table lists the primitive, complex, and abstract types defined in the ModelInfo:'),
              ('Backbone Elements', 'backbone-elements', info['backbone'],
               'The following table lists the types defined for backbone elements. These types are named by the '
               'path of the backbone element within its containing type:'),
              ('Code Types', 'code-types', info['code_types'],
               'The following table lists the types defined for code-valued elements with required bindings. '
               'Each of these types is implicitly converted to a `System.String` (see '
               '[Implicit Conversions](#implicit-conversions)):')]
    if any(g[2] for g in groups):
        p.heading(3, 'Non-Retrievable Types', 'non-retrievable-types')
        p.para('Non-retrievable types cannot be the subject of a retrieve expression, but may be used as the '
               'types of elements, and as the types of values in CQL expressions.')
        for title, anchor, ts, text in groups:
            if not ts:
                continue
            p.heading(4, title, anchor)
            p.para(text)
            p.table(['Class Name', 'Base Type', 'Label'],
                    [[tick(qual(t)), tick(t.get('baseType')), t.get('label') or ''] for t in ts])

    if trailer:
        p.raw(trailer.rstrip('\n'))
        p.raw()
    return p.text(), info


def main(argv=None):
    ap = argparse.ArgumentParser(description='Generate a Markdown documentation page from a CQL ModelInfo.')
    ap.add_argument('modelinfo')
    ap.add_argument('-o', '--output', required=True)
    ap.add_argument('--type-link')
    ap.add_argument('--library-link')
    ap.add_argument('--mark')
    ap.add_argument('--intro-file')
    ap.add_argument('--trailer-file')
    ap.add_argument('--context-order', help='comma-separated context names to list first (default: file order)')
    ap.add_argument('--helper-link', action='append', default=[], metavar='NAME=URL',
                    help='link a conversion function library, e.g. FHIRHelpers=Library-FHIRHelpers.html (repeatable)')
    a = ap.parse_args(argv)

    def read(path):
        if not path:
            return None
        try:
            with open(path, encoding='utf-8') as f:
                return f.read()
        except OSError as e:
            sys.exit('error: cannot read %s: %s' % (path, e))

    order = [n.strip() for n in a.context_order.split(',') if n.strip()] if a.context_order else None
    links = {}
    for item in a.helper_link:
        if '=' not in item:
            sys.exit('error: --helper-link expects NAME=URL, got %r' % item)
        name, url = item.split('=', 1)
        links[name.strip()] = url.strip()
    text, info = generate(load(a.modelinfo), a.type_link, a.library_link, a.mark,
                          read(a.intro_file), read(a.trailer_file), order, links)
    out_dir = os.path.dirname(os.path.abspath(a.output))
    if not os.path.isdir(out_dir):
        sys.exit('error: output folder %s does not exist' % out_dir)
    with open(a.output, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)
    print('wrote %s: retrievable=%d data=%d backbone=%d code=%d conversions=%d+%d'
          % (a.output, len(info['retrievable']), len(info['data_types']), len(info['backbone']),
             len(info['code_types']), len(info['other_conv']), len(info['code_conv'])))


if __name__ == '__main__':
    main()
