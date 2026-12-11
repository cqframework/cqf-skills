#!/usr/bin/env python3
"""Set or remove attributes on typeInfo elements of a CQL ModelInfo XML file, editing the start tag in
place so the rest of the file (formatting, attribute order, line endings, encoding) is unchanged.
Requires Python 3.8+ (standard library only).

Usage:
  python edit_typeinfo.py MODELINFO.xml TYPE ATTR=VALUE [ATTR= ...] [TYPE ATTR=VALUE ...] [--dry-run]

TYPE is the typeInfo name (e.g. Communication, or Encounter.Location). ATTR=VALUE sets the attribute;
ATTR= (empty value) removes it. Arguments are read left to right: a token without '=' starts a new type.

Examples:
  python edit_typeinfo.py fhir-modelinfo-4.0.1.xml Communication primaryCodePath=topic
  python edit_typeinfo.py fhir-modelinfo-4.0.1.xml Practitioner primaryCodePath= DomainResource retrievable=false

Each TYPE must match exactly one typeInfo, or nothing is written. Prints each change as old -> new.
"""
import re
import sys
from xml.sax.saxutils import quoteattr


def parse_args(args):
    edits, current = [], None
    for tok in args:
        if '=' in tok:
            if current is None:
                sys.exit('error: %s given before any TYPE' % tok)
            k, v = tok.split('=', 1)
            if not re.fullmatch(r'[A-Za-z_][\w.-]*', k):
                sys.exit('error: bad attribute name %r' % k)
            current[1].append((k, v))
        else:
            current = (tok, [])
            edits.append(current)
    for name, changes in edits:
        if not changes:
            sys.exit('error: no ATTR=VALUE given for %s' % name)
    return edits


def apply(text, edits):
    log = []
    for name, changes in edits:
        pat = re.compile(r'<typeInfo\b[^>]*?\sname="%s"[^>]*>' % re.escape(name))
        found = list(pat.finditer(text))
        if len(found) != 1:
            raise ValueError('%s matches %d typeInfo elements (expected 1)' % (name, len(found)))
        m = found[0]
        tag = m.group(0)
        for k, v in changes:
            attr = re.compile(r'(\s)%s="([^"]*)"' % re.escape(k))
            old = attr.search(tag)
            if v == '':
                new_tag = attr.sub('', tag, count=1)
            elif old:
                new_tag = attr.sub(lambda mm: mm.group(1) + '%s=%s' % (k, quoteattr(v)), tag, count=1)
            else:
                close = '/>' if tag.endswith('/>') else '>'
                new_tag = tag[:-len(close)].rstrip() + ' %s=%s' % (k, quoteattr(v)) + close
            log.append('%s %s: %s -> %s' % (name, k, old.group(2) if old else '(none)', v or '(none)'))
            tag = new_tag
        text = text[:m.start()] + tag + text[m.end():]
    return text, log


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    dry = '--dry-run' in argv
    argv = [a for a in argv if a != '--dry-run']
    if len(argv) < 3:
        sys.exit(__doc__)
    path, edits = argv[0], parse_args(argv[1:])
    try:
        raw = open(path, 'rb').read()
    except OSError as e:
        sys.exit('error: cannot read %s: %s' % (path, e))
    bom = raw.startswith(b'\xef\xbb\xbf')
    text = raw[3:].decode('utf-8') if bom else raw.decode('utf-8')
    try:
        new_text, log = apply(text, edits)
    except ValueError as e:
        sys.exit('error: %s; nothing written' % e)
    print('\n'.join(log))
    if dry:
        print('(dry run; nothing written)')
        return 0
    with open(path, 'wb') as f:
        f.write((b'\xef\xbb\xbf' if bom else b'') + new_text.encode('utf-8'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
