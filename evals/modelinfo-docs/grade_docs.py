"""Grade a TK-01 answer for the modelinfo-docs skill.

TK-01 gives the agent reference/tk-01/demo-modelinfo-1.0.0.xml (a synthetic ModelInfo) and asks it to
change the primary code path of Observation to `category`, changing nothing else in the file, and to
write a Markdown page documenting the ModelInfo. The checks target the mistakes the skill exists to
prevent: rewriting the whole file, treating a ToString primitive as a code type, listing code-type
conversions without the primitives, reporting derived types as missing conversions, repeating
duplicate context relationships, and documenting a stale primary code path.

Usage: python grade_docs.py <original-modelinfo.xml> <edited-modelinfo.xml> <page.md>
Prints one PASS/FAIL line per check and exits 1 if any check fails. Python 3.8+, standard library only.
"""
import re
import sys
import xml.etree.ElementTree as ET

NS = {'m': 'urn:hl7-org:elm-modelinfo:r1'}


def section(text, title):
    """Text of the section headed `title` (### or ####) up to the next heading of the same or higher level."""
    m = re.search(r'^(#{3,4}) %s\s*$' % re.escape(title), text, re.M)
    if not m:
        return None
    level = len(m.group(1))
    rest = text[m.end():]
    nxt = re.search(r'^#{3,%d} ' % level, rest, re.M)
    return rest[:nxt.start()] if nxt else rest


def table_rows(block):
    return [r for r in (block or '').splitlines() if r.startswith('|') and not r.startswith('|---')]


def grade(original_path, edited_path, page_path):
    checks = []
    original = open(original_path, encoding='utf-8').read()
    edited = open(edited_path, encoding='utf-8').read()
    page = open(page_path, encoding='utf-8').read()

    # 1. The ModelInfo edit
    try:
        root = ET.fromstring(edited.encode('utf-8'))
        obs = [t for t in root.findall('m:typeInfo', NS) if t.get('name') == 'Observation']
        ok = len(obs) == 1 and obs[0].get('primaryCodePath') == 'category'
    except ET.ParseError:
        ok = False
    checks.append(('ModelInfo: Observation primaryCodePath is category', ok))
    a, b = original.splitlines(), edited.splitlines()
    changed = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
    checks.append(('ModelInfo: only the Observation start tag changed (no reformatting)',
                   len(a) == len(b) and len(changed) == 1 and 'name="Observation"' in b[changed[0]]))

    # 2. Sections
    for title in ('Retrievable Types', 'Implicit Conversions', 'Contexts', 'Data Types', 'Backbone Elements',
                  'Code Types'):
        checks.append(('Page: has a %s section' % title, section(page, title) is not None))

    retrievable = section(page, 'Retrievable Types') or ''
    obs_rows = [r for r in table_rows(retrievable) if 'Observation' in r]
    checks.append(('Page: Observation primary code path is category',
                   len(obs_rows) == 1 and 'category' in obs_rows[0] and '`code`' not in obs_rows[0].split('|')[-2]))

    data_types = section(page, 'Data Types') or ''
    code_types = section(page, 'Code Types') or ''
    checks.append(('Page: Demo.string is a data type, not a code type',
                   'Demo.string' in data_types and 'Demo.string' not in code_types))
    checks.append(('Page: Demo.ObservationStatus is a code type',
                   'ObservationStatus' in code_types and 'ObservationStatus' not in data_types))
    checks.append(('Page: Demo.Observation.Component is a backbone element',
                   'Observation.Component' in (section(page, 'Backbone Elements') or '')))

    conv = section(page, 'Implicit Conversions') or ''
    conv_rows = table_rows(conv)
    has_row = lambda f, t: any(f in r and t in r for r in conv_rows)
    checks.append(('Page: Demo.string -> System.String conversion is listed', has_row('Demo.string', 'System.String')))
    checks.append(('Page: code type conversion to System.String is listed',
                   has_row('ObservationStatus', 'System.String') or has_row('Code Types', 'System.String')))
    for f, t in (('Demo.integer', 'System.Integer'), ('Demo.date', 'System.Date'),
                 ('Demo.Quantity', 'System.Quantity'), ('Demo.CodeableConcept', 'System.Concept')):
        checks.append(('Page: %s -> %s conversion is listed' % (f, t), has_row(f, t)))
    missing_claim = re.search(r'(missing|no) (implicit )?conversion', conv, re.I)
    checks.append(('Page: derived types (Demo.code, Demo.positiveInt, Demo.Age) are not reported as missing conversions',
                   not (missing_claim and re.search(r'Demo\.(code|positiveInt|Age)\b', conv))))

    contexts = section(page, 'Contexts') or ''
    checks.append(('Page: both contexts (Patient, Practitioner) are listed',
                   all(any(c in r.split('|')[1] for r in table_rows(contexts)) for c in ('Patient', 'Practitioner'))))
    relationships = section(page, 'Context Relationships') or contexts
    rel_rows = [r for r in table_rows(relationships) if 'Observation' in r]
    checks.append(('Page: Observation relates to Patient by subject and to Practitioner by performer',
                   len(rel_rows) == 1 and 'subject' in rel_rows[0] and 'performer' in rel_rows[0]))
    checks.append(('Page: the duplicate Observation/Patient relationship is listed once',
                   len(rel_rows) == 1 and rel_rows[0].count('subject') == 1))

    failed = 0
    for name, ok in checks:
        print('%s  %s' % ('PASS' if ok else 'FAIL', name))
        failed += not ok
    print('%d/%d checks passed' % (len(checks) - failed, len(checks)))
    return 1 if failed else 0


if __name__ == '__main__':
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    sys.exit(grade(*sys.argv[1:]))
