"""Tests for the modelinfo-docs scripts, run with pytest. Uses only the synthetic testdata."""
import importlib.util
import shutil
from pathlib import Path

import pytest

HERE = Path(__file__).parent
DATA = HERE / 'testdata'
MODEL = DATA / 'demo-modelinfo-1.0.0.xml'
HELPERS = DATA / 'DemoHelpers.cql'


def load_module(name):
    spec = importlib.util.spec_from_file_location(name, HERE / (name + '.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


gen = load_module('gen_modelinfo_docs')
audit = load_module('audit_modelinfo')
edit = load_module('edit_typeinfo')


@pytest.fixture
def page():
    text, info = gen.generate(gen.load(str(MODEL)), type_link='https://example.org/{lower}.html',
                              library_link='Library-Demo-ModelInfo.html')
    return text, info


def section_order(text):
    return [line for line in text.splitlines() if line.startswith('###')]


def test_section_order(page):
    text, _ = page
    assert section_order(text) == [
        '### Retrievable Types', '### Implicit Conversions', '### Contexts', '#### Context Relationships',
        '### Non-Retrievable Types', '#### Data Types', '#### Backbone Elements', '#### Code Types']


def test_classification(page):
    _, info = page
    names = lambda ts: sorted(t.get('name') for t in ts)
    assert names(info['retrievable']) == ['Observation', 'Patient']
    assert names(info['code_types']) == ['ObservationStatus']
    assert names(info['backbone']) == ['Observation.Component']
    # A lowercase primitive converted with ToString is a data type, not a code type
    assert 'string' in names(info['data_types'])
    assert 'ObservationStatus' not in names(info['data_types'])


def test_retrievable_rows(page):
    text, _ = page
    assert '|[Observation](https://example.org/observation.html)|`Demo.Resource`|Observation|`code`|' in text
    assert '|[Patient](https://example.org/patient.html)|`Demo.Resource`|Patient||' in text


def test_conversions_listed_individually_except_code_types(page):
    text, _ = page
    assert '|`Demo.string`|`System.String`|`DemoHelpers.ToString`|' in text
    assert '|Each of the [Code Types](#code-types)|`System.String`|`DemoHelpers.ToString`|' in text
    assert '|`Demo.ObservationStatus`|' not in text.split('### Implicit Conversions')[1].split('### Contexts')[0]


def test_derived_conversions_note(page):
    text, _ = page
    assert '`Demo.code` (derived from `Demo.string`)' in text
    assert '`Demo.positiveInt` (derived from `Demo.integer`)' in text
    assert '`Demo.Age` (derived from `Demo.Quantity`)' in text


def test_context_relationships_deduplicated(page):
    text, _ = page
    assert '|Class Name|Patient|Practitioner|' in text
    assert '|[Observation](https://example.org/observation.html)|`subject`|`performer`|' in text


def test_liquid_link_template_passes_through():
    text, _ = gen.generate(gen.load(str(MODEL)), type_link='{{site.data.fhir.path}}{lower}.html')
    assert '[Patient]({{site.data.fhir.path}}patient.html)' in text


def test_mark_class_applied_everywhere():
    text, _ = gen.generate(gen.load(str(MODEL)), mark='new-content')
    assert '{: #retrievable-types .new-content}' in text
    assert '{: .grid .new-content}' in text
    assert '{: .grid}' not in text


def test_empty_sections_are_skipped(tmp_path):
    src = MODEL.read_text(encoding='utf-8')
    import re
    stripped = re.sub(r'\s*<conversionInfo[^>]*/>', '', src)
    p = tmp_path / 'noconv-modelinfo.xml'
    p.write_text(stripped, encoding='utf-8')
    text, _ = gen.generate(gen.load(str(p)))
    assert '### Implicit Conversions' not in text
    assert '#### Code Types' not in text  # without conversions there are no code types


def test_cli_writes_file(tmp_path):
    out = tmp_path / 'page.md'
    gen.main([str(MODEL), '-o', str(out), '--trailer-file', str(HELPERS)])
    assert out.read_text(encoding='utf-8').startswith('This topic documents the content of the Demo ModelInfo')


def test_compare_same_and_different(tmp_path, capsys):
    copy = tmp_path / 'copy.xml'
    # Strip documentation, bindings and searches: still the same model by default, different with --strict
    import re
    src = MODEL.read_text(encoding='utf-8')
    src = re.sub(r' description="[^"]*"', '', src)
    src = re.sub(r'\s*<binding [^>]*/>', '', src)
    src = re.sub(r'\s*<search [^>]*/>', '', src)
    copy.write_text(src, encoding='utf-8')
    assert audit.compare(str(MODEL), str(copy), strict=False) == 0
    assert audit.compare(str(MODEL), str(copy), strict=True) == 1
    changed = tmp_path / 'changed.xml'
    changed.write_text(src.replace('primaryCodePath="code"', 'primaryCodePath="category"'), encoding='utf-8')
    assert audit.compare(str(MODEL), str(changed), strict=False) == 1
    assert "primaryCodePath: 'code' vs 'category'" in capsys.readouterr().out


def test_conversions_audit(tmp_path, capsys):
    assert audit.conversions(str(MODEL), [str(HELPERS)]) == 0
    out = capsys.readouterr().out
    assert '6 conversion(s); 0 without a matching helper overload' in out
    assert 'Demo.code -> System.String (via Demo.string)' in out
    assert 'Demo.positiveInt -> System.Integer (via Demo.integer)' in out
    assert 'DemoHelpers.ToCalendarUnit(System.String)' in out
    broken = tmp_path / 'DemoHelpers.cql'
    broken.write_text(HELPERS.read_text(encoding='utf-8').replace('ToDate(value date)', 'ToDate(value string)'),
                      encoding='utf-8')
    assert audit.conversions(str(MODEL), [str(broken)]) == 1
    assert 'MISSING OVERLOAD: Demo.date -> System.Date via DemoHelpers.ToDate' in capsys.readouterr().out


def test_edit_typeinfo_preserves_rest_of_file(tmp_path):
    p = tmp_path / 'm.xml'
    shutil.copy(MODEL, p)
    before = p.read_bytes()
    assert edit.main([str(p), 'Observation', 'primaryCodePath=category', 'Patient', 'primaryCodePath=code',
                      'retrievable=true', 'Resource', 'label=']) == 0
    after = p.read_bytes().decode('utf-8')
    assert 'name="Observation" identifier="http://example.org/demo/StructureDefinition/Observation" label="Observation" retrievable="true" primaryCodePath="category">' in after
    assert 'name="Patient" identifier="http://example.org/demo/StructureDefinition/Patient" label="Patient" retrievable="true" primaryCodePath="code">' in after
    assert 'name="Resource" identifier="http://example.org/demo/StructureDefinition/Resource" retrievable="false"/>' in after
    # Only the three start tags changed
    diff = [(a, b) for a, b in zip(before.decode('utf-8').splitlines(), after.splitlines()) if a != b]
    assert len(diff) == 3


def test_edit_typeinfo_requires_unique_match(tmp_path):
    p = tmp_path / 'm.xml'
    shutil.copy(MODEL, p)
    before = p.read_bytes()
    with pytest.raises(SystemExit):
        edit.main([str(p), 'NoSuchType', 'retrievable=true'])
    assert p.read_bytes() == before


def test_context_order():
    text, _ = gen.generate(gen.load(str(MODEL)), context_order=['Practitioner'])
    assert '|Class Name|Practitioner|Patient|' in text
    with pytest.raises(SystemExit):
        gen.generate(gen.load(str(MODEL)), context_order=['Encounter'])


def test_relationships_audit(tmp_path, capsys):
    assert audit.relationships(str(MODEL)) == 0
    out = capsys.readouterr().out
    assert "WARNING: Observation (Patient): relatedKeyElement 'subject' appears 2 times" in out
    bad = tmp_path / 'bad-modelinfo.xml'
    bad.write_text(MODEL.read_text(encoding='utf-8').replace(
        'relatedKeyElement="performer"', 'relatedKeyElement="where(resolve() is Practitioner)"'), encoding='utf-8')
    assert audit.relationships(str(bad)) == 1
    assert "relatedKeyElement 'where(resolve() is Practitioner)' is not a simple element path" in capsys.readouterr().out


def test_helper_link():
    text, _ = gen.generate(gen.load(str(MODEL)), helper_links={'DemoHelpers': 'Library-DemoHelpers.html'})
    assert 'in the [DemoHelpers](Library-DemoHelpers.html) library, so libraries' in text
    plain, _ = gen.generate(gen.load(str(MODEL)))
    assert 'in the DemoHelpers library, so libraries' in plain
