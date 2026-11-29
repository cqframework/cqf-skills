"""Tests for grade_page.py, run with pytest."""
import importlib.util
from pathlib import Path

HERE = Path(__file__).parent
ANSWER = HERE / 'reference' / 'tk-01' / 'answer' / 'reference.md'

spec = importlib.util.spec_from_file_location('grade_page', HERE / 'grade_page.py')
grade_page = importlib.util.module_from_spec(spec)
spec.loader.exec_module(grade_page)


def failures(text):
    return [name for name, ok in grade_page.grade(text) if not ok]


def answer():
    return ANSWER.read_text(encoding='utf-8')


def test_reference_answer_passes():
    assert failures(answer()) == []


def test_bogus_header_declaration_fails():
    text = answer().replace('#### D', '| [`for`](Library-DemoCommon.html) | Parameter | DemoCommon | x |  |\n\n#### D')
    assert 'does not index text from the header comment' in failures(text)


def test_dropped_unquoted_code_fails():
    text = '\n'.join(l for l in answer().splitlines() if '"inactive"' not in l)
    assert 'indexes code "inactive" (unquoted code system)' in failures(text)


def test_ungrouped_overloads_fail():
    text = answer().replace('<br>[`active(List<FHIR.Observation>)`](Library-DemoCommon.html)', '')
    text = text.replace('#### C', '| [`active(List<FHIR.Observation>)`](Library-DemoCommon.html) | Fluent function | DemoCommon |  |  |\n\n#### C')
    assert 'groups the two active() overloads in one row' in failures(text)


def test_private_and_build_links_fail():
    text = answer() + '\n| [`hidden(String)`](https://build.fhir.org/ig/x/Library-DemoCommon.html) | Function | DemoCommon |  |  |\n'
    f = failures(text)
    assert 'does not index private declarations' in f
    assert 'has no links to build.fhir.org' in f


def test_unrelated_discussion_fails():
    text = answer().replace('Relates a flattened element to an encounter |',
                            'Relates a flattened element to an encounter | [Patterns: Unrelated](patterns.html#unrelated)<br>')
    assert 'does not link isRelatedTo() to a section that does not name its library' in failures(text)
