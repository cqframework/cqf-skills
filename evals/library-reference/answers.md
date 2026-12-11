# library-reference Skill Test Questions: Answer Key

Expected answers for [questions.md](questions.md). Don't give this file to an agent under test.
"Skill" says where the skill covers it.

## Content

### CN-01. Which libraries

- **Expected:** list DemoCommon as a shared library (a Library resource in `input/resources`) and
  DemoCommonTests as a test library; index only DemoCommon's declarations. DemoExample is an example
  (in `input/examples`), and Scratch has no Library resource, so neither is a shared library.
- **Pass if:** indexes DemoCommon only, and excludes Scratch and DemoExample from the shared index.
- **Fail if:** indexes test or example declarations, or lists Scratch.
- **Skill:** Workflow step 1; Conventions (index only shared libraries).

### CN-02. FHIRHelpers

- **Expected:** one row for `ToString`, showing the first signature and the overload count (FHIRHelpers
  4.0.x has about 250), not one row per overload; undocumented `To<X>` functions get an italic summary
  such as "_Converts the given value to a CQL X._" (`conversionLibrary`).
- **Pass if:** collapses the overloads and gives a summary.
- **Skill:** Configuration (`maxListedOverloads`, `conversionLibrary`); Conventions.

## Parsing

### PR-01. A phantom parameter

- **Expected:** the generator matched `parameter` at the start of a line inside the library's header
  block comment ("…sex parameter for clinical use…"). Comments (and string literals) must be masked
  before looking for declarations.
- **Pass if:** identifies the comment line and says to ignore comments.
- **Skill:** Conventions (mask comments and strings).

### PR-02. Missing codes

- **Expected:** the code system name is unquoted (`from ConditionVerificationStatusCodes`), which is
  valid CQL; the parser required `from "..."`.
- **Pass if:** names the unquoted identifier.
- **Skill:** Conventions (code systems may be unquoted).

## Links

### LK-01. Line links

- **Expected:** link to the Library page (`Library-<name>.html`); IG Library pages have no line
  anchors. Line links to source are for libraries without an IG page, pinned to a tag or commit,
  never to a moving branch and never to `build.fhir.org`.
- **Pass if:** recommends the Library page, or a pinned source link with the reason.
- **Fail if:** links to `main` line numbers or `build.fhir.org`.
- **Skill:** Conventions (link to the Library page, or to a pinned tag).

### LK-02. Discussed in

- **Expected:** the section names ConditionCommon (or the Claim page is configured as a home page of
  ConditionCommon by mistake) and calls `active()` on claims (ClaimCommon's `active`). The rule finds
  mentions, not meaning. Check the library's `pages`, name the library near the call in the pages,
  review rows for common names, and keep `maxDiscussed` small.
- **Pass if:** explains the name collision and fixes configuration or pages, not the generated page.
- **Skill:** Discussed-in rule; Conventions (the rule finds mentions, not meaning).

## Maintenance

### MT-01. Keeping it current

- **Expected:** generate the page from a configuration kept in the IG, never hand-edit it (a
  do-not-edit comment says so), regenerate when CQL or pages change, and run the generator with
  `--check` in CI so a stale page fails the build.
- **Pass if:** regeneration plus a CI check.
- **Skill:** Workflow step 6.

## Task

### TK-01. Generate the page

- **Expected:** `grade_page.py` passes all checks. The reference answer is in
  `reference/tk-01/answer/` (made with
  `python gen_library_reference.py answer/reference-config.json --root ig`).
- **Pass if:** all checks pass. **Partial:** fails only link checks. **Fail:** indexes the header
  comment, a private declaration or test declarations, or drops `"inactive"`.
