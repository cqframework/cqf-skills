#!/usr/bin/env python3
"""Grade a TK-01 answer: a library reference page for the synthetic IG in reference/tk-01/ig.

Usage: python grade_page.py PAGE.md

Checks the page's content, not its exact wording or column order, so a page written by hand or by
another generator can pass. Prints each check and exits 1 if any fails.
"""
import re
import sys


def table_rows(text):
    """(first cell, whole row) for each Markdown table row that isn't a header or separator"""
    out = []
    for line in text.splitlines():
        s = line.strip()
        if not s.startswith('|') or re.match(r'^\|[\s:|-]+\|$', s):
            continue
        cells = re.split(r'(?<!\\)\|', s.strip('|'))
        out.append((cells[0], s))
    return out


def find(rows, pattern):
    return [r for first, r in rows if re.search(pattern, first)]


def grade(text):
    rows = table_rows(text)
    results = []

    def check(name, ok):
        results.append((name, bool(ok)))

    check('has a library index and a declaration index',
          re.search(r'^#+\s+.*Librar', text, re.M) and re.search(r'^#+\s+.*Declaration', text, re.M))
    check('letter navigation links to per-letter anchors',
          re.search(r'\[A\]\(#[\w-]+\)', text) and re.search(r'\[T\]\(#[\w-]+\)', text))
    check('lists both shared libraries with version 1.2.0',
          all(find(rows, r'DemoCommon\b(?!Tests)') and any('1.2.0' in r for r in find(rows, n))
              for n in (r'DemoCommon\b(?!Tests)', r'DemoElements')))
    check('does not list the example library or CQL without a Library resource',
          not find(rows, r'DemoExample|Scratch'))

    expected = {
        'code system "DemoCodes"': r'"DemoCodes"',
        'value set "Demo Conditions"': r'"Demo Conditions"',
        'code "inactive" (unquoted code system)': r'"inactive"',
        'parameter "Measurement Period"': r'"Measurement Period"',
        'expression "Active Conditions"': r'"Active Conditions"',
        'expression "Claim Item"': r'"Claim Item"',
        'expression _Internal': r'_Internal',
        'function isActive': r'isActive\(',
        'function normalize': r'normalize\(',
        'function isRelatedTo': r'isRelatedTo\(',
        'function ToWidget': r'ToWidget\(',
    }
    for name, pattern in expected.items():
        check('indexes ' + name, find(rows, pattern))

    forbidden = {
        'text from the header comment': r'Not A Declaration|^\s*`?for`?\s*$|\[`for`\]',
        'a commented-out define': r'Commented Out',
        'text inside a string literal': r'"Fake"',
        'private declarations': r'HiddenCodes|hidden\(|Hidden Expression',
        'test library declarations': r'TestActive',
    }
    for name, pattern in forbidden.items():
        check('does not index ' + name, not find(rows, pattern) and not re.search(r'\[`?(' + pattern + r')', text))

    active = find(rows, r'\bactive\(')
    check('groups the two active() overloads in one row',
          len(active) == 1 and 'Condition' in active[0] and 'Observation' in active[0])
    check('groups the four toText() overloads in one row', len(find(rows, r'toText\(')) == 1)
    normalize = find(rows, r'normalize\(')
    check('marks normalize() as deprecated', normalize and re.search(r'(?i)deprecated', normalize[0]))
    is_active = find(rows, r'isActive\(')
    check('links isActive() to the Clinical Status section',
          is_active and 'patterns-demo.html#demo-clinical-status' in is_active[0])
    claim = find(rows, r'"Claim Item"')
    check('links "Claim Item" to the auto-generated anchor of its section',
          claim and 'patterns-demo.html#relating-elements-to-encounters' in claim[0])
    related = find(rows, r'isRelatedTo\(')
    check('does not link isRelatedTo() to a section that does not name its library',
          related and '#unrelated' not in related[0])
    check('has no links to build.fhir.org', 'build.fhir.org' not in text)
    return results


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    with open(argv[1], encoding='utf-8') as f:
        results = grade(f.read())
    for name, ok in results:
        print('%s  %s' % ('PASS' if ok else 'FAIL', name))
    failed = sum(1 for _, ok in results if not ok)
    print('%d/%d checks passed' % (len(results) - failed, len(results)))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
