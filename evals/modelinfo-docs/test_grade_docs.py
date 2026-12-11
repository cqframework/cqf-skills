"""Tests for grade_docs.py, run in CI. The reference answer must pass; each typical mistake must fail."""
import importlib.util
import re
from pathlib import Path

HERE = Path(__file__).parent
REF = HERE / 'reference' / 'tk-01'
ORIGINAL = REF / 'demo-modelinfo-1.0.0.xml'
EDITED = REF / 'answer' / 'demo-modelinfo-1.0.0.xml'
PAGE = REF / 'answer' / 'demo-modelinfo.md'

spec = importlib.util.spec_from_file_location('grade_docs', HERE / 'grade_docs.py')
grade_docs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(grade_docs)


def run(tmp_path, edited=None, page=None):
    e = tmp_path / 'edited.xml'
    p = tmp_path / 'page.md'
    e.write_text(edited if edited is not None else EDITED.read_text(encoding='utf-8'), encoding='utf-8')
    p.write_text(page if page is not None else PAGE.read_text(encoding='utf-8'), encoding='utf-8')
    return grade_docs.grade(str(ORIGINAL), str(e), str(p))


def failures(capsys):
    return [l for l in capsys.readouterr().out.splitlines() if l.startswith('FAIL')]


def test_reference_answer_passes(tmp_path, capsys):
    assert run(tmp_path) == 0
    assert failures(capsys) == []


def test_reformatted_modelinfo_fails(tmp_path, capsys):
    reformatted = EDITED.read_text(encoding='utf-8').replace('   <typeInfo', '  <typeInfo')
    assert run(tmp_path, edited=reformatted) == 1
    assert any('no reformatting' in l for l in failures(capsys))


def test_unchanged_modelinfo_fails(tmp_path, capsys):
    assert run(tmp_path, edited=ORIGINAL.read_text(encoding='utf-8')) == 1
    assert any('primaryCodePath is category' in l for l in failures(capsys))


def test_stale_primary_code_path_on_page_fails(tmp_path, capsys):
    page = PAGE.read_text(encoding='utf-8').replace('|`category`|', '|`code`|')
    assert run(tmp_path, page=page) == 1
    assert any('Observation primary code path is category' in l for l in failures(capsys))


def test_string_listed_as_code_type_fails(tmp_path, capsys):
    page = PAGE.read_text(encoding='utf-8')
    row = '|`Demo.string`|`Demo.Element`||\n'
    page = page.replace(row, '')
    page = page.replace('|`Demo.ObservationStatus`|', row + '|`Demo.ObservationStatus`|')
    assert run(tmp_path, page=page) == 1
    assert any('Demo.string is a data type' in l for l in failures(capsys))


def test_missing_primitive_conversion_fails(tmp_path, capsys):
    page = re.sub(r'^\|`Demo\.string`\|`System\.String`\|.*\n', '', PAGE.read_text(encoding='utf-8'), flags=re.M)
    assert run(tmp_path, page=page) == 1
    assert any('Demo.string -> System.String' in l for l in failures(capsys))


def test_duplicate_relationship_repeated_fails(tmp_path, capsys):
    page = PAGE.read_text(encoding='utf-8').replace('|`subject`|`performer`|', '|`subject`, `subject`|`performer`|')
    assert run(tmp_path, page=page) == 1
    assert any('listed once' in l for l in failures(capsys))


def test_derived_types_reported_missing_fails(tmp_path, capsys):
    page = PAGE.read_text(encoding='utf-8').replace(
        '### Contexts', 'Demo.code and Demo.positiveInt have no conversion declared.\n\n### Contexts', 1)
    assert run(tmp_path, page=page) == 1
    assert any('not reported as missing' in l for l in failures(capsys))
