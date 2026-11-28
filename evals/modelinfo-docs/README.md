# modelinfo-docs Skill Evals

Evaluation cases for the [`modelinfo-docs`](../../skills/modelinfo-docs/SKILL.md) skill, written
against the FHIR R4 ModelInfo (`fhir-modelinfo-4.0.1.xml`) in cqframework/clinical_quality_language and
the ModelInfo schema `urn:hl7-org:elm-modelinfo:r1`.

| File | Contents |
| --- | --- |
| [questions.md](questions.md) | Questions and one task, given to the agent under test |
| [answers.md](answers.md) | The answer key and pass criteria. Keep it from the agent under test. |
| [grade_docs.py](grade_docs.py) | Grader for the TK-01 answer. Run it with `python grade_docs.py <original.xml> <edited.xml> <page.md>`. |
| [test_grade_docs.py](test_grade_docs.py) | Tests for the grader, run in CI |
| [reference/tk-01/](reference/tk-01/) | The synthetic TK-01 ModelInfo, and a reference answer in `answer/` that passes the grader |
| [triggers.md](triggers.md) | Prompts that should and shouldn't load the skill |

## Running a round

1. **With the skill.** Give an agent a copy of `skills/modelinfo-docs/` (no access to `evals/`),
   `questions.md` and `reference/tk-01/demo-modelinfo-1.0.0.xml`. Have it answer each question and
   save the TK-01 ModelInfo and page. It may read the translator repository on GitHub.
2. **Without the skill.** Give the same questions and file to the same model with no skill, as a
   baseline.
3. **Grade.** Run `grade_docs.py` on each TK-01 answer. Have a separate agent, or a person, grade the
   other answers against `answers.md` as PASS, PARTIAL or FAIL.
4. **Compare.** The skill should pass more questions than the baseline. CV-01, CR-01 and TK-01 test
   the classification and de-duplication mistakes that a page written without the skill made.
5. **Triggers.** Run each prompt in `triggers.md` in a fresh session with the skill installed, and
   record whether it loaded.

Record each round in a dated folder here (`round-YYYY-MM-DD/`) with the answers given and the grades.
