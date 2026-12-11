"""Tests for gen_library_reference.py, run with pytest. Uses only the synthetic IG in testdata/ig."""
import importlib.util
import json
import shutil
from pathlib import Path

import pytest

HERE = Path(__file__).parent
IG = HERE / 'testdata' / 'ig'

spec = importlib.util.spec_from_file_location('gen_library_reference', HERE / 'gen_library_reference.py')
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)


@pytest.fixture
def ig(tmp_path):
    root = tmp_path / 'ig'
    shutil.copytree(IG, root)
    return root


def build(root, **overrides):
    data = json.loads((root / 'reference-config.json').read_text(encoding='utf-8'))
    data.update(overrides)
    return gen.generate(gen.Config(data, str(root)))


def rows(text):
    return [line for line in text.splitlines() if line.startswith('| [')]


def row(text, needle):
    found = [r for r in rows(text) if needle in r.split(' | ')[0]]
    assert len(found) == 1, (needle, found)
    return found[0]


def test_ignores_comments_strings_and_private(ig):
    text, _ = build(ig)
    for absent in ('Not A Declaration', 'Commented Out', 'HiddenCodes', 'hidden(', 'Hidden Expression',
                   '"Fake"', '`for`'):
        assert absent not in text, absent


def test_declaration_kinds(ig):
    text, report = build(ig)
    assert '| Code system |' in row(text, '"DemoCodes"')
    assert '| Value set |' in row(text, '"Demo Conditions"')
    assert '_Code `inactive` from “DemoCodes”._' in row(text, '"inactive"')  # unquoted code system
    assert '| Parameter |' in row(text, '"Measurement Period"')
    assert '| Expression |' in row(text, '"Active Conditions"')
    assert '| Fluent function |' in row(text, 'isActive(')
    assert report['counts'] == {'libraries': 2, 'declarations': 18, 'rows': 14}


def test_overloads(ig):
    text, _ = build(ig)
    r = row(text, 'active(List<FHIR.Condition>)')
    assert '<br>[`active(List<FHIR.Observation>)`]' in r
    assert '[`toText(FHIR.string)`](Library-DemoCommon.html) (4 overloads)' in row(text, 'toText(')
    text, _ = build(ig, maxListedOverloads=4)
    assert 'overloads)' not in row(text, 'toText(')


def test_signatures(ig):
    text, _ = build(ig)
    assert '`normalize(Choice<…>)`' in text
    assert '`isRelatedTo(Tuple { id String, period Interval<DateTime> }, FHIR.Encounter)`' in text
    text, _ = build(ig, abbreviateTypesOver=20)
    assert '`isRelatedTo(Tuple{ … }, FHIR.Encounter)`' in text or '`isRelatedTo(Tuple { … }, FHIR.Encounter)`' in text


def test_descriptions_and_summaries(ig):
    text, report = build(ig)
    assert 'Relates a flattened element to an encounter' in row(text, 'isRelatedTo(')
    assert '**Deprecated:** Use toInterval instead. Normalizes' in row(text, 'normalize(')
    assert '_Converts the given value to a CQL Widget._' in row(text, 'ToWidget(')  # conversionLibrary
    assert row(text, 'toText(').split(' | ')[3] == ''  # not a conversion library
    assert any('Active Conditions' in u for u in report['undescribed'])


def test_links(ig):
    text, _ = build(ig)
    assert '(https://github.com/example/demo-ig/blob/v1.2.0/input/cql/DemoElements.cql#L12)' in row(text, '"Claim Item"')
    assert '[DemoElements](Library-DemoElements.html)' in row(text, '"Claim Item"')


def test_discussed_in(ig):
    text, _ = build(ig)
    # home page mention, with an explicit anchor
    assert '[Demo Patterns: Clinical Status](patterns-demo.html#demo-clinical-status)' in row(text, 'isActive(')
    # a section that names the library, on a page that is not the home page, with an automatic anchor
    assert '[Patterns: Accessing Data](patterns.html#accessing-data)' in row(text, 'active(List')
    # a section that does not name the library does not count
    assert 'unrelated' not in row(text, 'isRelatedTo(')
    # automatic anchor for a heading with code
    assert 'patterns-demo.html#relating-elements-to-encounters' in row(text, '"Claim Item"')
    # "resolved (" in prose is not a call, and a code name without quotes is not a mention
    assert row(text, '"active"').endswith('|  |')
    text, _ = build(ig, maxDiscussed=0)
    assert all(r.endswith('|  |') for r in rows(text))


def test_letters_and_sections(ig):
    text, _ = build(ig)
    headings = [l for l in text.splitlines() if l.startswith('###')]
    assert headings[:3] == ['### Shared Library Index', '### Test Library Index', '### Declaration Index']
    assert '[A](#declarations-a) \\| [C](#declarations-c)' in text
    assert '{: #declarations-i}' in text
    # _Internal sorts under I
    i = text.index('#### I')
    assert text.index('`_Internal`') > i


def test_library_table(ig):
    text, _ = build(ig)
    assert '|[DemoCommon](Library-DemoCommon.html)|1.2.0|The DemoCommon library of the synthetic demo IG.|[Demo Patterns](patterns-demo.html)|' in text
    assert '|[DemoCommonTests](Library-DemoCommonTests.html)|[DemoCommon](Library-DemoCommon.html)|' in text
    assert '(`example.demo`)' in text
    text, _ = build(ig, testLibraries=[])
    assert 'Test Library Index' not in text
    data = json.loads((ig / 'reference-config.json').read_text(encoding='utf-8'))
    data['libraries'][0]['source'] = '[Demo IG](https://example.org/demo)'
    text, _ = gen.generate(gen.Config(data, str(ig)))
    assert '|Library|Version|Source|Summary|Discussed in|' in text


def test_mark(ig):
    text, _ = build(ig, mark='new-content')
    assert '{: #shared-library-index .new-content}' in text
    assert '{: .grid .new-content}' in text


def test_write_and_check(ig, capsys):
    config = str(ig / 'reference-config.json')
    assert gen.main([config, '--check']) == 1
    assert gen.main([config]) == 0
    assert gen.main([config, '--check']) == 0
    page = ig / 'input' / 'pages' / 'reference.md'
    page.write_text(page.read_text(encoding='utf-8') + 'edit', encoding='utf-8')
    assert gen.main([config, '--check']) == 1


def test_deterministic(ig):
    assert build(ig)[0] == build(ig)[0]


def test_init(ig, capsys):
    assert gen.main(['--init', '--root', str(ig)]) == 0
    data = json.loads(capsys.readouterr().out)
    libs = {l['name']: l['pages'] for l in data['libraries']}
    # published shared libraries only: not tests, examples, or CQL without a Library resource
    assert libs == {'DemoCommon': ['patterns-demo.md'], 'DemoElements': ['patterns-demo.md']}
    assert data['testLibraries'] == [{'name': 'DemoCommonTests', 'tests': 'DemoCommon'}]
    assert data['discussionPages'] == [{'file': 'patterns.md', 'title': 'Patterns'},
                                       {'file': 'patterns-demo.md', 'title': 'Demo Patterns'}]


def test_missing_cql(ig):
    with pytest.raises(SystemExit):
        build(ig, libraries=[{'name': 'Nope'}])
