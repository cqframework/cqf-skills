# library-reference Skill Evals

Evaluation cases for the [`library-reference`](../../skills/library-reference/SKILL.md) skill: generating
a Library and Declaration Reference page for the CQL libraries of a FHIR content IG.

| File | Contents |
| --- | --- |
| [questions.md](questions.md) | Questions and one task, given to the agent under test |
| [answers.md](answers.md) | The answer key and pass criteria. Keep it from the agent under test. |
| [grade_page.py](grade_page.py) | Grader for the TK-01 page. Run it with `python grade_page.py <page.md>`. |
| [test_grade_page.py](test_grade_page.py) | Tests for the grader, run in CI |
| [reference/tk-01/ig/](reference/tk-01/ig/) | The synthetic IG for TK-01 |
| [reference/tk-01/answer/](reference/tk-01/answer/) | A reference configuration and page that pass the grader |
| [triggers.md](triggers.md) | Prompts that should and shouldn't load the skill |

## Running a round

1. **With the skill.** Give an agent a copy of `skills/library-reference/` (no access to `evals/`),
   `questions.md` and a copy of `reference/tk-01/ig/`. Have it answer each question and write the
   TK-01 page.
2. **Without the skill.** Give the same questions and IG to the same model with no skill, as a
   baseline.
3. **Grade.** Run `grade_page.py` on each TK-01 page. Have a separate agent, or a person, grade the
   other answers against `answers.md` as PASS, PARTIAL or FAIL.
4. **Compare.** The skill should pass more checks and questions than the baseline. The TK-01 IG has
   the traps that a generator written without the skill fell into: a header comment line starting
   with `parameter`, a code with an unquoted code system, private declarations, overload sets, a
   heading with an automatic anchor, and a section that calls a function without naming its library.
5. **Triggers.** Run each prompt in `triggers.md` in a fresh session with the skill installed, and
   record whether it loaded.

Record each round in a dated folder here (`round-YYYY-MM-DD/`) with the answers given and the grades.
