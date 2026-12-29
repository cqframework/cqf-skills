# Changelog

All notable changes to this project are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Changed

- `cql` skill: `datetime.md` now reads "comparison precision" in the offset-normalisation rule as the
  precision the operator requests. `=`, `~`, `!=` and the ordering operators request none, so they
  normalise offsets even for day-precision values; `same day as` and the other precision operators
  at year, month or day do not. New gotcha: the engine (5.9.0) compares day-precision values as
  written with every operator (cqframework/clinical_quality_language#2034). New probe record
  PROBES-2026-12-22, with cql-execution 3.3.2 results (cqframework/cql-execution#440).
- `vscode-cql` skill: re-pinned to vscode-cql 1.1.0 (released 2026-12-18 as a VS Code Marketplace
  pre-release; the stable release is still 1.0.0) and the cql-language-server 5.2.0 it downloads (CQL
  5.9.0, clinical reasoning 4.18.0), and to the wiki at 926c7d7. The skill says 1.1.0 is a pre-release
  and marks where 1.0.0 differs. New in the text: test case validation (the Validate Test Case
  Resources command, the `validation` settings in `config.jsonc` for on-save and before-execution
  checks, and FHIR profile validation), and the PlanDefinition and Questionnaire viewer. Also: 1.1.0
  reads a MeasureReport's `cqm-testCaseDescription` as well as `cqfm-testCaseDescription`; the
  `config.jsonc` schema now applies to `config.json` too and knows `validation`, but still flags six
  valid keys; the debugger runs the `beforeExecute` check; the build adds a vite webview. Ten
  extension citations and one language server citation changed and were re-read; the rest only moved.
- `madie` skill: re-pinned to vscode-cql 1.1.0 (VSCQL-8053226), cql-language-server 5.2.0
  (CQLLS-b8f4b05) and cql-mcp 0.1.0-rc.3 (CQLMCP-5998b20). `vscode.md` says that 1.1.0 reads MADiE's
  CQM test case description, and that cql-mcp's lookup by hash now returns the newest run.
- `cql-mcp` plugin: moved to cqframework/cql-mcp `v0.1.0-rc.3` (a pre-release, 2026-12-18), which
  runs cql-language-server 5.2.0. From rc.3 its `latest-` and `previous-` run pointers also hold the
  run's timestamp; `cql_mcp_runs.py` (shared by the `cql` and `madie` skills) now reads the run with
  that hash and timestamp, so a `previous-` pointer no longer resolves to a newer re-run. Pointers
  without a timestamp still resolve to the newest run with the hash.
- `plan-definition` and `questionnaire` skills: re-pinned to clinical-reasoning 4.18.0 (released
  2026-12-15, with the CQL translator and engine 5.9.0). Every cited line of its code is unchanged, so
  only the source ID and commit change (CR-4.18.0). From 4.18.0, `cqf-fhir-cql` and `cqf-fhir-utility`
  are Kotlin Multiplatform modules, so `scripts/apply/pom.xml` and `scripts/sdc/pom.xml` also name
  their `-jvm` artifacts; without them the harnesses don't compile. New probe records
  (PROBES-2026-12-19) re-run every earlier probe on 4.18.0: one result changed, as `'abc'.matches('b')`
  in `text/fhirpath` is now true (the CQL engine 5.9.0 matches partially), and expression compile errors
  now give a position in the generated library. The skills say that cql-language-server 5.2.0 (VS Code
  CQL 1.1.0, a pre-release) uses 4.18.0, while 5.0.0 (the stable extension) still uses 4.13.0.
- `cql` skill: re-pinned to the cqframework translator and engine 5.9.0 (CQFW-5.9.0). A new probe
  record, PROBES-2026-12-19, re-runs every 2026-10-22 and 2026-11-14 library on 5.4.0, 5.5.0, 5.6.1,
  5.7.0, 5.8.0 and 5.9.0 with the same harness. 5.9.0 fixes eight gotchas: Integer and Long overflow
  is null, `Matches` matches partially, seconds and milliseconds compare as one precision, calendar
  quantities in different units convert, `Combine` ignores nulls, an interval with typed null bounds is
  the maximum interval, tuple `=` with one null element is `false` when another element differs, and
  a Date bound with a DateTime bound no longer fails. Also, `months between` counts end-of-month
  spans as 2.0.0 says. 5.5.0 fixed `is Interval<T>` for one null bound, and 5.9.0 for two. Translator
  5.9.0 lets a `Choice` argument bind to an overload on a supertype of every component, and prefers
  that to an overload on one component; `types-and-engine.md` and `SKILL.md` describe both behaviours.
  The fixed gotchas stay, with **Affects** lines narrowed to the releases that show them, because
  other tools bundle older engines (the stable VS Code extension runs 5.5.0, and IG Publisher 3.0.11
  runs 4.9.0). Explanations of the old behaviour still cite the 5.4.0 source; the rest now cite 5.9.0.
  The eval answers note the 5.9.0 results.
- `plan-definition` skill: `scripts/apply/run.sh` passes CQL parameters (`-p NAME=TYPE:VALUE`, for
  example `-p "As Of=dateTime:2026-12-01"`) in the operation's parameters, and filters value set
  retrieves in memory. Before, any retrieve with a value set failed against the file repository with
  "Only the NOT modifier is supported on tokens at this time". It no longer passes the repository
  again as the data, content and terminology repositories, which would return each resource twice.
  The probes' results are unchanged. Found while building a demo content IG.
- `trusted-ig-template` skill: re-pinned to the 23 rules of `AUTHOR-RULES.md` in HL7/ig-template-base2
  at 7d30085 (BASE2-1.1.1, as in fhir2.base.template 1.1.1), IG Publisher 3.0.11 and org.hl7.fhir.core
  7.0.10. The rules add rules 15 to 21 for JavaScript in the pages (no inline scripts, scripts only from
  the template's `content/`, `fhir-publisher-scripts.js` on every page, no event handlers, the content
  security policy first in `<head>`, no URL that runs script, `jsonify` in front-matter scripts, no
  HTML built from IG data in scripts), widen rule 13 to Jekyll configuration and files a web server
  runs, say kramdown is not trusted (rule 14), and renumber the last two (now 22 and 23; review covers
  `.js` files). `rules.md`, `publisher-trust.md` (Jekyll's own configuration, the pages' script checks,
  the trusted list), `review.md` and `SKILL.md` follow, and every publisher citation is re-read at 3.0.11.
  `scripts/audit_template.py` adds A14 to A17 for the pages' scripts, and A09 reports a `_config.yml`
  and server files; tests for each. The evals' answers are updated, with two new questions (JS-01,
  JS-02), and the TK-01 reference no longer ships a `_config.yml`. The probes still hold: 3.0.11 uses the
  same Ant and Saxon. Fixes #45.
- `ig-publisher` skill: re-pinned to IG Publisher 3.0.11, org.hl7.fhir.core 7.0.10 and
  cqf.fhir.template 2.2.0 on fhir2.base.template 1.1.1 (hl7.fhir.uv.tools 1.3.1 and the CQL translator,
  4.9.0, are unchanged). Of 344 citations of the publisher, core, its docs and the templates, 329 had the
  same text (184 at new lines); the other 15 were re-read. New: a "Active content in pages" section in
  `running.md` (what 3.0.10 refuses in an IG's own pages, files and descriptions, and how strict each
  build is), the `-publish-allow-active-content` flag, the language check on `i18n-default-lang` and
  `i18n-lang`, FHIRPath type names being case-sensitive (and `fhirpath-types-case-insensitive`), the
  `ignoreWarnings.txt` changes (old wording rewritten on load, fatal messages never suppressed,
  `qa.compare.txt`), the publication process's server-file check and escaped publish box, the
  special-code-systems token, the trusted list in 3.0.10 and 3.0.11, and what fhir2.base.template 1.1.x
  changes (it needs 3.0.10 or later). The stale-file bug in `-go-publish` is marked fixed in 3.0.10.
  `ig-parameters.md` is regenerated and lists `fhirpath-types-case-insensitive` and
  `signatures-agent-who`. PROBES-2026-12-15 builds the example IG on 3.0.11 with cqf.fhir.template 2.2.0:
  the chain loads, the IG's own `cql.js` gives 1052 warnings that would stop the ci-build, three Measure
  descriptions with raw HTML are new errors, and the publisher rewrites two lines of its
  `ignoreWarnings.txt`. Fixes #46.

### Fixed

- README: the Claude Code install block now includes `/plugin install fhir-ig@cqf-skills`, and the
  catalog rows for `ig-publisher` and `trusted-ig-template` give their current pins (IG Publisher
  3.0.9; the 16 rules in `AUTHOR-RULES.md`). The `fhir-ig` plugin's description in `marketplace.json`
  no longer lists CRMI, which is in `clinical-reasoning`. Fixes #41.

### Added

- Windows PowerShell versions of every skill shell script, with the same base name beside each one,
  so Windows users don't need Git Bash. They write the same files to the same places as the bash
  scripts, and run in Windows PowerShell 5.1 and PowerShell 7+. Python is `PYTHON`, `py -3`,
  `python` or `python3`; one that does not run Python 3 (such as the Microsoft Store placeholder)
  is skipped. Downloads use the system proxy or `HTTPS_PROXY`. Archives are extracted with Windows' `tar.exe`, or with .NET if tar is missing:
  - `cpg`, `crmi`, `cql-ig`, `fhir-extensions`, `uscore`, `usqualitycore`: `scripts/build-kb.ps1`.
  - `cql`: `scripts/fetch-spec.ps1`.
  - `ig-publisher`, `madie`, `plan-definition`, `questionnaire`, `trusted-ig-template`,
    `vscode-cql`: `scripts/fetch-sources.ps1`.
  - `plan-definition`: `scripts/apply/run.ps1`; `questionnaire`: `scripts/sdc/run.ps1`. They pass
    arguments to Java unchanged, as `run.sh` does, in Windows PowerShell 5.1 too (embedded `"` and
    empty arguments included).
  - Each script is a single file, like its bash original, with the helpers it needs inside it.
  - The affected `SKILL.md` files and the README give the Windows command beside the bash one, and
    say to use `py -3` for `python3` on Windows. The README has a Windows note under Installation.
  - `.gitattributes` checks out `.sh` and `.ps1` files with LF line endings.
  - CI: a `powershell-windows` job runs `evals/powershell-scripts` on Windows under Windows
    PowerShell 5.1 and PowerShell 7, then `evals/powershell-scripts/windows-smoke.ps1`, which runs
    `run.ps1` end to end and uploads its results file.

- `library-reference` skill (`cql` plugin): generates a Library and Declaration Reference page for the
  CQL libraries of a FHIR content IG (shared and test library indexes, and an alphabetical index of
  public declarations with grouped overloads, descriptions or italic summaries, and Discussed-in links
  to the IG's pages), discovers a starter configuration, checks that the page is current (`--check`)
  and reports undocumented declarations. Written while adding the Library Reference to the Using CQL
  With FHIR IG. Evals in `evals/library-reference/`.
- `modelinfo-docs` skill (`cql` plugin): generates a Markdown documentation page from a CQL ModelInfo
  (retrievable types, implicit conversions, contexts and context relationships, non-retrievable data
  types, backbone elements and code types), compares two copies of a ModelInfo by what they define,
  checks `conversionInfo` against helper library overloads and `contextRelationship` key elements, and
  edits `typeInfo` attributes in place. Written while documenting the FHIR R4 ModelInfo for the Using
  CQL With FHIR IG. Evals in `evals/modelinfo-docs/`.

### Added

- `cql` skill: `scripts/check_test_library.py` checks a run of a CQL test library (every `Test…` true
  on every case, `_Passed` listing each test once, known failures, case labels in `when` clauses),
  from Execute CQL's results or a cql-mcp run. New probe record `resources/probes/2026-11-25/`
  (PROBES-2026-11-25), run with patient data through cql-mcp: on 5.5.0 a profile retrieve returns
  exactly the resources whose `meta.profile` declares the profile, whatever its fixed values say.
  `testing.md` cites it, and gains "Checking a run".
- `madie` skill: `scripts/new_test_case.py` creates a test case folder (a Patient with a label and a
  key identifier, and a test case MeasureReport in MADiE's export form, for a measure's groups with
  counts to fill in, or a Cohort test library's group) and lists the cases. `check_results.py`
  accepts a cql-mcp run (`.cql-debug/test-runs/latest-<suite>.json` or a run record) as its results.
  New source CQLMCP-a2895f0 (cql-mcp 0.1.0-rc.2).
- `scripts/cql_mcp_runs.py`, shared by the `cql` and `madie` skills (added to `SHARED_FILES`), reads
  cql-mcp run records. A re-run on the same cases gets the same hash, so it resolves a pointer to the
  newest run with that hash.
- `cms-qmd` skill: guidance on FHIRBuilders 0.1.000, the builders for FHIR values the bundled
  libraries use.

### Changed

- License: the repository and every skill are now CC0 1.0 Universal (`CC0-1.0`) instead of Apache-2.0.
  `LICENSE` holds the CC0 legal code, and each `SKILL.md` declares `license: CC0-1.0`. Material
  copied from other sources keeps its own license, and the external `cql-mcp` plugin stays Apache-2.0.
- `trusted-ig-template` skill: re-pinned the rules from the IG Publisher's `trusted-template-rules.md`
  (14 rules, at 3.0.5; deleted on 2026-11-30) to `AUTHOR-RULES.md` in HL7/ig-template-base2 at 132dfeb
  (BASE2-1.0.0, as in fhir2.base.template 1.0.0; 16 rules), and the publisher code from 3.0.5 to 3.0.9
  with org.hl7.fhir.core 7.0.9. Fixes #32.
  - `resources/rules.md` rewritten for the 16 rules, with a map from the old numbers (from rule 7 on,
    one or two higher). New rule 7 (a strict check for a file name taken from IG content) and rule 11
    (files and downloads a template is designed to produce from IG content); rule 8 now also requires
    `\` to be escaped in a properties file; rule 14 allows includes built from publisher or template
    values, `markdownify` of FHIR markdown, and asks for the template's own data to be escaped; rule 16
    asks for review by another person and by AI.
  - New probe record `resources/probes/2026-12-03/` (PROBES-2026-12-03): with Ant 1.10.18, an IG
    version ending in `\` joins the stylesheet's next line onto it, so a property the template writes is
    never set; doubling every `\` prevents it.
  - `resources/publisher-trust.md`: 3.0.6 to 3.0.9 changes: fhir.base.template and five other templates
    off the trusted list, local trust recorded by folder, `allow-template-overrides` for ig.ini overrides
    and templates outside the IG, override templates not held to the active-content rules,
    `.DS_Store` and pre-compressed copies. `resources/review.md` updated for these and the new rules.
  - `scripts/audit_template.py`: rule numbers follow AUTHOR-RULES.md. A06 also checks `xsl:with-param`
    and warns when a stylesheet doesn't double backslashes; A10 warns, instead of erroring, for a
    property only in the path of a fixed-host URL (rule 11), noting a missing `ignoreerrors="true"`;
    A13 warns, instead of erroring, for an include built from a value.
  - `scripts/check_release.py` watches `AUTHOR-RULES.md` on ig-template-base2's `main` as a whole file.
  - Evals: answers renumbered; IG-01 and TK-01 problem 4 include doubling `\`, and grader check G06
    now requires it (the reference answer does it); VR-01 points to the new location.
- `ig-publisher` skill: re-pinned the templates from cqf.fhir.template 1.0.0 (on fhir.base.template 1.0.0)
  to cqf.fhir.template 2.0.0 (on fhir2.base.template 1.0.0, which IG Publisher trusts), both packages
  dated 2026-12-02. fhir.base.template 1.0.0 stays as a superseded source (TPL-BASE-1.0.0), cited only
  for what changed.
  - **Liquid precedence.** fhir2.base.template adds `template/liquid` and `input/liquid` as
    `path-liquid-template`, so an IG's own `path-liquid` folder now overrides the template's Liquid. On
    fhir.base.template 1.0.0 it lost, which is why IGs used the undefined `path-liquid-ig`. The template
    also adds a Group narrative.
  - New defaults: `input/assets` (`path-pages`), `input/images-source` and `template/images-source`
    (`path-image-source`), `i18n-default-lang` = `en`, `wantGen-*` = `false` when the matching
    `exclude*` parameter is `true`, and an "AI-Friendly View" page (in the probe build, for Libraries only).
  - `gen_ig_parameters.py` now reads fhir2.base.template, and reports the test of an enclosing `xsl:if`
    ("only when …") instead of listing a conditional default as unconditional. This also corrects
    `autoload-resources`, which was already conditional in 1.0.0.
  - Of 36 template citations, 9 kept their text and 14 only moved; the rest were re-read.
  - New probe record `resources/probes/2026-12-03/` (PROBES-2026-12-03): IG Publisher 3.0.9 built
    EX-DQM-CMS-2025 on cqf.fhir.template 2.0.0. The chain ran its scripts; switching the IG from
    `path-liquid-ig` to `path-liquid` kept its own Measure narrative and removed the two QA errors.
  - Evals: new TP-03 (moving to cqf.fhir.template 2.0.0); CF-02 and TP-01 updated.
  - `test_lint_skill_igpub.py` writes its fixture as UTF-8, so it passes on Windows.
- `ig-publisher` skill: re-pinned IG Publisher from 3.0.5 to 3.0.9 (2026-12-03), org.hl7.fhir.core 7.0.6 to
  7.0.9 and hl7.fhir.uv.tools 1.3.0 to 1.3.1; the CQL translator is still 4.9.0. Fixes #33.
  - Of 289 line citations, 246 kept their text and 21 more only gained the new file-access calls; the
    other 22 were re-read. The CQL loader only changed how it opens files, so no probe build was run.
  - **fhir.base.template is no longer trusted (from 3.0.6).** cqf.fhir.template 1.0.0, which the skill still
    pins, is built on it, so it can't run its scripts on the ci-build. `SKILL.md` says so; the template
    pins move to cqf.fhir.template 2.0.0 (on the trusted fhir2.base.template) in a separate change.
  - Template development:
    - `ig.ini` overrides (from 3.0.8) and templates outside the IG's folders (from 3.0.9) need
      `"allow-template-overrides": true` in `fhir-settings.json`;
    - local trust is recorded by a template's folder (3.0.8);
    - five more templates left the trusted list (3.0.9).
  - Other changes now covered:
    - file access is limited to the IG's folders and those you name (3.0.6);
    - committed scripts in the IG's root are a QA error until `-allow-committed-scripts` (3.0.6);
    - `-allow-external-links` is per IG (3.0.8);
    - IG spreadsheets are no longer supported (3.0.6);
    - `{{root-path}}` in page content, and `qa-experimental.html` (3.0.7);
    - `temp/pages` is emptied each build (3.0.9);
    - the parameters `path-image-source` and `instance-hyperlinks`.
  - Publication (3.0.9):
    - the "no increase in errors" guard now works, so its "possible defect" note is gone;
    - `movedFrom` is only for the first publication at a new location;
    - the rebuilds get `-trust-template` and `-repo`;
    - signed packages carry their signature.
  - Evals: TP-02 covers 3.0.9's template-development settings; VR-01 asks about a publisher newer than
    3.0.9.
- `trusted-ig-template` skill: re-pinned from IG Publisher commit 4e7325f to 3.0.5 (2026-11-20). Fixes #22.
  - The rules file now has 14 rules:
    - new rule 9, variable injection;
    - new rule 12, escaping IG values in Liquid pages;
    - old rules 9 to 12 are now 10, 11, 13 and 14.
    `rules.md` covers the two new rules; the rest of the skill, the review checklist and the evals are
    renumbered.
  - `publisher-trust.md` is rewritten for what 3.0.5 enforces:
    - any file in `scripts/`, and pre-process transforms, are active content;
    - the trusted list moved to `TrustedTemplates`, with each template's repository;
    - only released versions of a trusted template are trusted;
    - local builds need `-trust-template` for an untrusted template;
    - an untrusted template's ant file isn't parsed;
    - an in-place `#template` is checked too;
    - external DTDs are off;
    - pre-process transforms run on Saxon and refuse `xsl:result-document`;
    - Jekyll runs with `--safe` and refuses a `Gemfile`.
  - Correction: `onJekyll` was said never to be called. It is called before Jekyll, at 4e7325f too.
  - New probe record `resources/probes/2026-11-24/`: pre-process XSLT on Saxon-HE 13.0, as 3.0.5 runs it.
  - `scripts/audit_template.py` has two new checks:
    - A12 (rule 9): a property the publisher didn't set, used in a path or written into a file.
    - A13 (rule 12): Liquid in layouts and includes. Values in `<script>` and includes chosen by a value
      are errors; unescaped output is one warning per file. The publisher's `{{[id]}}` placeholders are
      skipped.
  - Evals: new questions IG-04 (variable injection) and LQ-01 (escaping in Liquid); TH-03 is updated for
    local trust. The TK-01 reference now writes the version stamp with a stylesheet, which escapes it,
    rather than `<echo>`.
- `cql` skill: `testing.md` now tests functions over resources with test patients rather than
  inline fixtures, and no longer recommends invariants over retrieves that pass vacuously with no
  data. It adds keeping test data valid against its profiles, a case with no data, and declaring the
  retrieved profile in `meta.profile` (the 4.9.0 engine filters on it). New source DQMCMS-739494f,
  where the CMS 2026 dQM content repository made the change (MedicationCommonTests,
  MedicationElementsTests).
- `cms-qmd` skill: new known issue, CQMCommon 5.2.000 and CQMElements 0.5.000 both define
  `hospitalization()` and related fluent functions on the US Quality Core Encounter, and a library
  that includes both silently gets CQMCommon's, which returns null without a prior ED visit.
- `cql-ig` skill: FHIRCommon 2.0.0's `references()` never matches a contained resource (`#id`
  against `id`), with the workaround. The us-cql-ig Query Management page says otherwise.
- `ig-publisher` skill: re-pinned IG Publisher from 3.0.4 to 3.0.5 (2026-11-20; core library 7.0.6
  and CQL translator 4.9.0 unchanged). Fixes #23.
  - Of 258 line citations, 243 had the same text at 3.0.5 and were moved to the new line numbers; the
    other 15 were re-read.
  - What 3.0.5 changed, read from source:
    - A local build now stops for an untrusted template that runs scripts, until you pass
      `-trust-template`. On the ci-build only a released version of a trusted template runs scripts.
      The trusted list moved to `TrustedTemplates.java`, with each template's repository.
    - Symbolic links out of the IG's folder stop the build, unless you pass `-allow-external-links`.
    - `path-tx-cache` outside the IG's folder is ignored.
    - `path-temp` and `path-output` are checked through links.
    - `jekyll-timeout` is capped at an hour on the ci-build.
    - Template and dependency downloads have timeouts and size limits.
    - `fsh.ini`'s `sushi-version` must be a version number.
    - SSRF protection is always on in ci-builds.
    - `r5-bundle-relative-reference-policy` is no longer read, and `instance-hyperlinks` is new.
  - New eval question TP-02 covers the local trust check.
  - `gen_ig_parameters.py` now writes LF line endings on Windows too.
  - Two citations of the example IG's scripts no longer start with `./`, which the linter didn't resolve.
- `plan-definition` and `questionnaire` skills: re-pinned clinical-reasoning from 4.13.0 to 4.16.0
  (2026-11-21, with CQL 5.7.0 and HAPI FHIR 9.0.0). Fixes #18 and #19.
  - The adapters the skills cite are now Kotlin; the citations point at the `.kt` files, whose logic
    is unchanged.
  - Every 2026-11-14 probe was re-run on 4.16.0 and compared with 4.13.0 (new probe records
    `resources/probes/2026-11-24/`). One result changed: with several libraries and no
    `Expression.reference`, 4.16.0 uses the first library declared, where 4.13.0 picked one
    arbitrarily (the questionnaire probe got the second).
  - New in 4.16.0, and probed: `$r5.apply` wraps an action's generated Questionnaire items in a group
    titled from the action when the action adds more than one.
  - Both skills note what 4.13.0, which the VS Code CQL extension 1.0.0 still uses, does differently.
  - `scripts/apply/run.sh` and `scripts/sdc/run.sh` download the dependencies again when `pom.xml`
    names another clinical-reasoning version; before, an existing `lib/` kept the old version.
  - Eval answers updated for the server's new version; EX-02 now expects the first declared library.

- `vscode-cql` skill: re-pinned the vscode-cql wiki from `c9e1023` to `030e98c` (2026-11-20). The
  Developer Guide no longer has `hotfix/` branches, so the branching summary drops them; the other
  Developer Guide citations moved down two lines. Fixes #21.

- `vscode-cql` skill: a run-time error in any definition replaces that test case's results with a
  single `Error` entry while other cases still run (from the language server's evaluation code);
  the extension reads a test case MeasureReport's expected populations but never compares them,
  and reads its description only under the CQFM URL; how result values are formatted; pointers to
  the `madie` skill's results checker and the `cql` skill's testing guide; eval questions CF-03 and
  CF-04.
- `cql` skill: pitfalls from the CQL skill in cqframework/dqm-content-cms-2026, each checked with
  translator and engine 5.5.0 (new probe record `resources/probes/2026-11-14/`, with its harness):
  - A fluent call resolves to the first included library with a compatible overload, even over an
    exact match in a later one, without a warning; a fluent function named like a FHIRPath function
    (`toString`, `toBoolean`…) is never called; a fluent function can't be called with ordinary
    call syntax; two functions with the same signature compile without a diagnostic.
  - A function call or list literal as a query source needs parentheses; a `Concept` selector takes
    only Code selectors; with `using FHIR` an unqualified `Quantity` selector is `FHIR.Quantity`; a
    string literal spelled like a definition draws a warning.
  - `Matches` on the engine matches the whole string, though the spec says partial matching (the
    skill previously stated only the spec reading); there is no `Trim`; `AllTrue` ignores nulls;
    `~` on Codes ignores the case of the code (a spec gap).
  - New `resources/testing.md`: unit-testing a library with a CQL test library (test definitions
    combined with `and`, case tests with `else true`, fixture builders, branch coverage).
  - Not reproduced at 5.5.0, so not added: an empty or blank `FHIR.string` reading back as null,
    setting `id` on a backbone element failing at run time, and `flatten (C.item I return …)` being
    a syntax error.
  - Eval questions TQ-24 to TQ-28.

### Added

- `trusted-ig-template` skill, in the `fhir-ig` plugin, for authors and reviewers of IG Publisher
  templates on the trusted list, built on the publisher's `trusted-template-rules.md` (added in
  HL7/fhir-ig-publisher 4e7325f):
  - Each of the twelve rules with its threat model, the safe form and the mistakes that break it; how
    the publisher loads a template chain, decides what is active content and what is trusted, and what
    it gives a template's Ant scripts and pre-process transforms, cited to the publisher's code.
  - Ant and XSLT behaviour the rules depend on, checked with probes (`resources/probes/2026-11-17/`):
    a line break in an IG value adds a property to a `<loadproperties>` file and wins over the
    template's own; `unless="ig.networkprohibited"` never runs; relative paths resolve in the IG's
    folder; pre-process stylesheets can't include, import or read files.
  - `scripts/audit_template.py`, a static audit of a template folder against the rules (A01 to A11),
    with tests; a review checklist for rule 12; a weekly check of the rules file and the cited code.
  - Evals: 15 questions, trigger prompts, and a task to fix a template with ten planted problems, with
    a grader, its tests and a reference answer.
- `questionnaire` skill, in the `clinical-reasoning` plugin, for Questionnaire, QuestionnaireResponse and
  SDC's `$populate` and `$extract`, from raleigh-claude-skills at `8224e28`, originally written by
  raleigh-g-thompson. Changes on import:
  - Grounded in three layers, each cited: FHIR R4 (with R5 where Questionnaire changed), SDC 4.0.0 (the
    source cited an unversioned SDC), and clinical-reasoning 4.13.0, the reference implementation in
    HAPI FHIR, cited to its code and checked by running it (`resources/probes/2026-11-14/`).
  - Corrections: questions, not only groups, can have child items (under `answer.item` in the
    response); `$populate`'s `context.name` is a string matching a launchContext code, not a Coding;
    `$populate` fills `answer`, never `initial`; calculated answers use `calculatedExpression`, not
    `cqf-calculatedValue` (unused in SDC 4.0.0), and a user may override them; SDC 4.0.0 adds the
    `clinical` launch context; R4's que-12 only fires for three or more enableWhens.
  - New: SDC 4.0.0's `$populate` parameters and what changed from 3.0.0, the expression languages and
    library qualification rules, extraction methods and `$extract`, and Questionnaire generation.
  - What clinical-reasoning 4.13.0 does differently, each probed: every expression runs as CQL;
    `%patient` needs a `patient` context and `%subject` is never bound; the first context becomes the
    subject; a qualified `text/cql-identifier` fails; list results give several answers on
    non-repeating items and results aren't converted to the item type; `calculatedExpression`,
    `variable`, `enableWhen` and observation-based population aren't implemented; `$extract` ignores
    `observationExtract`, emits an invalid `valueDecimal` without a unit, reuses Observation ids for
    repeated answers, uses the old observation-category system, and throws on SDC 4.0.0's complex
    `definitionExtract`.
  - Dropped: the Da Vinci DTR and prior-authorization framing.
  - `scripts/sdc/run.sh` runs `$populate`, `$extract` and generation locally; `scripts/check_release.py`
    joins the weekly release check.
  - Evals in `evals/questionnaire/`: questions, an answer key, a graded intake-form task with a reference
    answer, and trigger prompts.
- `plan-definition` skill, in the `clinical-reasoning` plugin, for PlanDefinition, ActivityDefinition and
  `$apply`, from raleigh-claude-skills at `8224e28`, originally written by raleigh-g-thompson. Changes on
  import:
  - Grounded in three layers, each cited: the FHIR R4 specification (with R4B and R5 where they differ),
    CPG 2.0.0, and clinical-reasoning 4.13.0, the reference implementation in HAPI FHIR, cited to its
    code and checked by running it (`resources/probes/2026-11-14/`).
  - Corrections: R4's expression languages are `text/cql`, `text/fhirpath` and
    `application/x-fhir-query` (`text/cql-identifier` is R4B/R5, usable on R4); `$apply` returns a
    CarePlan in R4 and a Bundle per subject in CPG 2.0.0 and R5, never a GuidanceResponse; `userType` and
    the other context parameters are CodeableConcepts, and `parameters` is a CPG addition; dynamicValue
    paths are relative; the grouping behaviors' meanings; trigger types (no `data-requested`); action
    `goalId`; ActivityDefinition `$apply` sets status `draft` and requests within a RequestGroup are
    options.
  - What the implementation does differently: a null or failing condition keeps the action without its
    definition or children; `text/fhirpath` is evaluated by the CQL engine; unknown languages are
    treated as named expressions; with several libraries and no `reference` the library isn't
    defined; behaviors aren't enforced and most aren't copied; a Questionnaire definition is contained
    as is; requests default to status `active` (ServiceRequest intent `order`); several context
    parameters are ignored; errors go to `cqf-messages`.
  - Removed the Da Vinci prior-authorization, CDS Hooks and DTR material (to be done separately if
    wanted) and the Library packaging section (covered by `cql-ig` and `crmi`).
  - New `scripts/apply/` runs `$apply` with clinical-reasoning 4.13.0 on a folder in IG layout;
    `scripts/check_release.py` follows clinical-reasoning releases in the weekly release check.

- `madie` skill, in the `cql` plugin, for US Quality Core 0.5.0 test cases and measure CQL in MADiE,
  from raleigh-claude-skills at `8224e28`, originally written by raleigh-g-thompson. Changes on import:
  - Retargeted from QI-Core to US Quality Core 0.5.0 (MADiE's "US Quality Core v0.5.0" model). MADiE
    treats it differently from QI-Core in places, all recorded: test case JSON isn't rewritten on save
    (Patient id, references, bundle type), validation is against US Quality Core 0.5.0 and US Core
    6.1.0, population return types aren't checked, and the default CQL is the US Quality Core
    template. Drafting a QI-Core 6.0.0 measure as US Quality Core rewrites only its `using` lines.
  - MADiE has no releases, so the skill is pinned to `develop` commits of its repositories from
    2026-11-14, and every behaviour is cited to that code. `scripts/check_release.py` compares each
    cited range with the current branch and runs in the weekly release check, which opens an issue
    only when cited code changes.
  - Corrections against the code: the export file name uses the eCQM abbreviated title and has no
    fixed series list; `testCaseId` in `.madie` is MADiE's own id and isn't read on import (it isn't
    an md5 of the patient id); import matches test cases by patient id and updates an existing one;
    a parent folder in the zip makes it unimportable; MADiE turns transaction bundles into
    collections and drops the MeasureReport after reading the expected values; export gives every
    resource except the Patient a new id; the exported MeasureReport uses the CQM IG's
    `cqm-testcase` profile with a contained Parameters resource, not `test-case-cqfm` with an
    Organization.
  - Corrections to the resource notes: Simple Observation has a value and no fixed category;
    `verificationStatus` needn't be `confirmed`; DeviceRequest's `code[x]` may be a reference; a
    Patient needs an `identifier` and a `gender`.
  - Added what MADiE checks and rewrites in measure CQL (library line, FHIRHelpers alias, value set
    versions and URLs, library names) and its default CQL templates. CQL style is left to `cms-qmd`.
  - Removed one project's conventions that MADiE doesn't need: deterministic resource ids, an
    md5-derived `testCaseId`, reusing patient ids, and a mandatory change summary file, and the
    follow-up window example. Bonnie-style series names are kept as an optional convention.
  - New `scripts/check_test_cases.py` checks a test case zip or folder against MADiE's import rules.
  - New support for working on MADiE test cases in VS Code, in `resources/vscode.md`:
    `scripts/madie_to_vscode.py` unpacks a MADiE export into the CQL extension's layout (which
    ignores Bundles), `scripts/vscode_to_madie.py` packages VS Code test cases as an importable zip,
    and `scripts/check_results.py` checks Execute CQL results against the MeasureReport expected
    values by applying fqm-execution's population rules and MADiE's comparison. Differences between
    the engines are to be reported as tests in cqframework/cql-tests.
  - Added from the CQL skill in cqframework/dqm-content-cms-2026: MADiE runs test cases in the
    browser with fqm-execution (the JavaScript engine), with the Patient's id replaced by the test
    case's internal id; engine differences and code systems MADiE lacks, as observed there; finding
    test resources by identifier key; and testing a shared library with a Cohort measure on a
    `_Passed` define.

- `vscode-cql` skill, in the `cql` plugin, for the VS Code CQL extension (`cqframework.cql`) 1.0.0 and
  cql-language-server 5.0.0, from raleigh-claude-skills at `8224e28`, originally written by
  raleigh-g-thompson. Changes on import:
  - Re-pinned from the extension wiki as captured on 2026-08-22 to the 1.0.0 releases. Every
    behaviour is cited to the extension or language server code at those tags, or to the wiki at its
    1.0.0 update, where the wiki is right.
  - Corrections against the code, including: the default result format is `flat`, not individual;
    the extension has no VS Code settings; Bundles in test case folders are ignored; Execute CQL gets
    no value sets without an `ig.ini`; one bad parameter value drops every configured parameter; the
    CQL Explorer and Execute CQL find test cases differently; a `launch.json` needs the `.cql` file's
    URI, `libraryName` and `fhirVersion`; the debugger's scopes; packaging is `tsc`, not esbuild; Java
    17, not 11.
  - The wiki says `dev` dependencies are built in memory and no stub is written to
    `~/.fhir/packages`; at 5.0.0 the server still writes an empty `<pkg>#current` stub. The skill
    follows the code and flags the stub.
  - `resources/commands.md` is generated from the extension's `package.json` by
    `scripts/gen_reference.py`.
  - `scripts/check_release.py` follows new extension and server releases and wiki changes, and runs
    in the weekly release check. `scripts/lint_skill_vscql.py` checks citations against clones made by
    `scripts/fetch-sources.sh`.
  - New evals in `evals/vscode-cql/`.
- The weekly release check (`.github/workflows/release-check.yml`, renamed from
  `ig-publisher-release-check.yml`) now runs every skill's `scripts/check_release.py`, with one issue
  per skill labelled `<skill>-release`.
- `ig-publisher` cites vscode-cql 1.0.0 instead of an unreleased branch commit, and the `cql` skill
  names the translator versions IG Publisher 3.0.4 and the VS Code extension use.
- `ig-publisher` skill, in the `fhir-ig` plugin, for configuring, running and debugging the HL7 IG
  Publisher, from raleigh-claude-skills at `8224e28`, originally written by raleigh-g-thompson.
  Changes on import:
  - Re-pinned from IG Publisher 3.0.1, org.hl7.fhir.core 7.0.2 and the 0.7.1/0.8.1 templates to
    IG Publisher 3.0.4, org.hl7.fhir.core 7.0.6, cqf.fhir.template 1.0.0 and fhir.base.template
    1.0.0. Every source-line citation was moved to the new tags and re-checked.
  - A new probe build (`resources/probes/2026-11-14/`) on 3.0.4 confirms the CQL loader findings
    with the 4.9.0 translator, and finds that fhir.base.template 1.0.0 now ships Liquid narratives,
    that 3.0.4 rewords a CQL warning so an `ignoreWarnings.txt` line written for 3.0.1 stops
    matching, and that `-package-cache-folder` is not used for every package. The cause of the
    "Unknown FHIRTypes code 'Any'" ELM failure is traced in the source.
  - New flags (`-ecosystem`, `-threads`), the terminology ecosystem and the change to `-tx`.
  - When an IG was built with a different publisher version, the skill now says to check each cited
    claim against the source at that version on GitHub. `SOURCES.md` gives the URL forms and the
    full path behind every elided citation.
  - The local copies under `resources/sources/` are only for maintainers (the linter and the
    parameter-page generator). They are built by `scripts/fetch-sources.sh` and not committed. The
    cache folder can be set with `IGPUB_SKILL_CACHE`.
  - `scripts/check_release.py` compares the pins with the latest IG Publisher, core, template and
    tools IG releases, and reports which citations a re-pin must re-read. A weekly workflow
    (`.github/workflows/release-check.yml`) runs it and opens or updates an issue
    labelled `ig-publisher-release` when a newer release is out.
  - `scripts/lint_skill.py` is a shared copy of the `cql` skill's linter, checked by
    `validate_skills.py`.
  - New evals in `evals/ig-publisher/`.
- `usqualitycore` skill, in the `fhir` plugin, for US Quality Core 0.5.0
  (`fhir.onc.us-quality-core`), and `cms-qmd` skill, in the `cql` plugin, for the CMS FHIR Quality
  Measure Development IG. They replace the `usqualitycore`, `usqualitycore-clinical-patterns` and
  `usqualitycore-claims-patterns` skills in raleigh-claude-skills at `8224e28`, originally
  written by raleigh-g-thompson. Changes on import:
  - `usqualitycore`: the profile tables are a local knowledge base built by `scripts/build-kb.sh`
    with the USCDI+ Quality flag. `scripts/build-ig.py` regenerates the committed pages
    (FHIR/us-quality-core at the 0.5.0 release, including the QDM 5.6 mapping), the condensed
    USQualityCore ModelInfo and USQualityCoreCommon from the pinned sources (CC0).
  - `cms-qmd`: `scripts/build-ig.py` regenerates every page of the IG and its shared CQL libraries
    from cqframework/cms-qmd at a pinned commit of the continuous build (0.8.0-cibuild), replacing
    the source's summaries of the Pattern Index.
  - Checked with the CQL-to-ELM translator 3.29.0. A library needs `using FHIR` alongside the
    derived model for the FHIRHelpers conversions to apply, and then unqualified class names
    resolve to base FHIR. Several retrieves in CQMCommon, CQMConcepts and CQMElements do this.
  - New evals in `evals/usqualitycore/` and `evals/cms-qmd/`.
- The `us-cql-ig` skill says to keep `using FHIR` alongside `using USCore`, and the `cql` skill
  points to `cms-qmd` for measure authoring patterns.
- `uscore` skill, in the `fhir` plugin, for US Core 6.1.0 and 9.0.0 (`hl7.fhir.us.core`). It was
  split from the `uscore` skill in raleigh-claude-skills at `8224e28`, originally written by
  raleigh-g-thompson, which mixed US Core profile tables with CQL patterns. Changes on import:
  - The profile tables are a local knowledge base built by `scripts/build-kb.sh` with the shared
    converter, for 6.1.0 and the current 9.0.0 (the source had 6.1.0 and 7.0.0).
  - SKILL.md covers Must Support, Additional USCDI Requirements, missing data and bindings, with
    9.0.0's CONF numbers, and the 6.1.0 to 9.0.0 changes, such as `Patient.gender` becoming
    optional and the sex and gender identity extensions being replaced.
  - New evals in `evals/uscore/`.
- `us-cql-ig` skill, in the `cql` plugin, for the Common CQL Artifacts for FHIR (US-Based) IG
  (`hl7.fhir.us.cql` 2.0.0), the CQL half of the source `uscore` skill. `scripts/build-ig.py`
  regenerates the committed pages, libraries (USCoreCommon, USCoreElements,
  CumulativeMedicationDuration, QICoreCommon and C4BBCommon) and the condensed USCore ModelInfo
  from the pinned package and HL7/us-cql-ig source (CC0). CQL was checked with the CQL-to-ELM
  translator 3.29.0, which showed that many USCore classes have no primary code path and that
  unqualified class names shared with FHIR resolve to FHIR. New evals in `evals/us-cql-ig/`, with
  a grader that reads translated ELM.
- The shared converter's compact renderings now show the standards status and status reason in
  each header, and its package-mode index has a Status column and names the right script.
- `cql-ig` skill, in the `cql` plugin, for the Using CQL With FHIR IG (`hl7.fhir.uv.cql` 2.0.0).
  It covers the IG's conformance requirements for CQL against FHIR and for packaging CQL in FHIR
  Library resources, the CQL-to-FHIR type mapping, `$cql` and `Library/$evaluate`, and the FHIR
  authoring patterns. `scripts/build-ig.py` regenerates the committed references from the pinned
  package and the HL7/cql-ig source at tag 2.0.0 (both CC0-1.0): the IG's narrative pages, the
  published FHIRHelpers and FHIRCommon CQL, and the FHIR ModelInfo condensed to one Markdown file
  per resource. The IG's profiles, operations and examples are rendered into a local knowledge
  base by `scripts/build-kb.sh`, with the shared converter. New evals in `evals/cql-ig/`.
- `fsh` skill, in the `fhir-ig` plugin, imported from raleigh-claude-skills at `8224e28`, originally
  written by raleigh-g-thompson. Changes on import:
  - The FSH 3.0.0 language reference is regenerated from the HL7 specification source
    (HL7/fhir-shorthand at tag 3.0.0, CC0-1.0) by `scripts/build-spec.py`, one file per section,
    with links between sections and the trial-use and optional markers kept. The source's copy had
    lost table cells and markers in conversion.
  - New guidance on the SUSHI workflow and on mistakes that SUSHI rejects or that compile to the
    wrong thing, each checked with SUSHI 3.21.0.
  - The SUSHI project notes were rewritten and checked against SUSHI 3.21.0, and no longer refer
    to skills that this repository doesn't have.
  - New evals in `evals/fsh/`, with a grader that checks the JSON SUSHI generates.
- `fhir-extensions` skill, in the `fhir` plugin: a locally built knowledge base of the FHIR
  Extensions Pack for R4 (`hl7.fhir.uv.extensions.r4` 5.4.0), with guidance on checking an
  extension's status, context and value type, and on writing extensions in JSON. New evals in
  `evals/fhir-extensions/`.
- The shared profile converter (in `crmi`, `cpg` and `fhir-extensions`) now shows each
  StructureDefinition's standards status, maturity (FMM) and work group, and why a deprecated
  artifact was deprecated (the replacement is named for 103 of the 106 deprecated extensions). For
  extensions it also shows the contexts they may be used in.
- `crmi` and `cpg` skills, in the `clinical-reasoning` plugin. They were split from the
  `fhir-profiles-cpg-crmi` skill in raleigh-claude-skills at `8224e28`, originally written by
  raleigh-g-thompson. Changes on import:
  - One skill per IG: `crmi` covers CRMI 2.0.0, and `cpg` covers CPG 2.0.0. Each includes FHIR
    Extensions (R4) 5.4.0 for the `cqf-` and `artifact-` extensions its profiles use. The source
    covered CPG 1.0.0, CRMI 1.0.0 and extensions.r4 5.2.0. Both skills note that CPG 2.0.0 dropped
    CPG 1.0.0's shareable and publishable artifact profiles, and that CRMI 2.0.0 defines them.
  - `crmi`'s SKILL.md explains that CRMI 2.0.0 capability profiles each derive from the base
    resource and are claimed together.
  - Each knowledge base is built locally by the skill's `scripts/build-kb.sh` from pinned packages,
    instead of committing about 24 MB of renderings and a 6 MB source tarball. This also replaces
    the stale committed renderings, which had broken binding cells, doubled slice names and
    truncated text.
  - Each skill has its own copy of the converter, so it can be installed on its own.
    `validate_skills.py` checks that the copies match.
  - `format-guide.md` now matches the converter's current output.
  - The converter now renders OperationDefinition parameter documentation. It used to read a
    `description` field that R4 doesn't have, so all 270 parameters across the 24
    OperationDefinitions had empty descriptions.
  - New evals in `evals/crmi/` and `evals/cpg/`, each with questions, an answer key, a graded task
    (`grade_library.py` and `grade_plandefinition.py`, tested in CI), and trigger prompts.
  - References to skills outside this repository are removed.
- `fhir` skill, imported from raleigh-claude-skills at `8224e28`, originally written by
  raleigh-g-thompson. Changes on import:
  - References to skills outside this repository are removed.
  - The description of the element tables now matches the generated files.
  - The element tables (`hl7.fhir.r4.core@4.0.1`) are committed as generated. Their generator is
    shared tooling that will come in with the model skills.
  - New evals in `evals/fhir/`: element-definition and bundle questions with an answer key, a
    graded transaction-bundle task (`grade_bundle.py`, tested in CI), and trigger prompts.
- `cql-mcp` plugin. It references cqframework/cql-mcp at `v0.1.0-rc.2`, installing that repository's
  `cql-mcp` skill and registering its MCP server. The `cql` skill now uses the `cql_*` tools to
  compile, inspect and run repros when the server is available.
- Repository structure, marketplace manifest, skill template, and validation tooling.
- `cql` skill, imported from raleigh-claude-skills at `8224e28`, originally written by
  raleigh-g-thompson. Changes on import:
  - The CQL spec copy is built locally by `scripts/fetch-spec.sh` rather than committed (HL7
    content).
  - The CQL Formatting and Usage Wiki copy is removed. Authoring patterns now point to the CMS
    Quality Measure Development IG (`CMSQMD`), and existing wiki citations refer to the published
    wiki.
  - References to skills outside this repository are removed.
  - Evals moved to `evals/cql/`.
  - `lint_skill.py` no longer assumes personal default paths.
  - Conformance tests come only from cqframework/cql-tests, now pinned at `5747d2b`. The
    out-of-date suites published with the spec are no longer built or cited, and lint rule C8
    rejects citations of them. Running the suite with cql-tests-runner is documented in
    `resources/spec/README.md`.
