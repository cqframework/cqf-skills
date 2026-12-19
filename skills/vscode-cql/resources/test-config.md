# Test Configuration, Parameters and Results

Baseline: vscode-cql 1.1.0 (a pre-release) with cql-language-server 5.2.0. Untagged statements hold at these
versions only; differences from the stable 1.0.0 are marked.
Sources: VSCQL-1.1.0, CQLLS-5.2.0, WIKI-926c7d7

Everything about `input/tests/config.jsonc`: which file is read, which keys exist and who reads them,
test case exclusions, result formats, parameters, and test case validation. For where test cases themselves live, see
[user-guide.md](user-guide.md#test-cases-and-test-data).

## The file

- **Name.** `input/tests/config.jsonc`, or `input/tests/config.json` if there is no `.jsonc`. If both
  exist, `.jsonc` wins [src: VSCQL-1.1.0 src/helpers/cqlHelpers.ts:48-54]. The language server
  resolves the same pair for its own keys
  [src: CQLLS-5.2.0 ls/server/…/manager/JsonLibraryResolutionConfigProvider.kt:55-60].
- **Which folder.** The extension reads it from each project's `input/tests`
  [src: VSCQL-1.1.0 src/helpers/cqlHelpers.ts:68-75]. The language server reads it from the
  **VS Code workspace folder's** `input/tests`, so with several IG projects in subfolders of one
  workspace folder, the server's library-resolution keys come from the workspace folder, not the
  project [src: CQLLS-5.2.0 ls/server/…/service/FileContentService.kt:270-296]
  [src: WIKI-926c7d7 User-Guide.md:1041].
- **Comments** are allowed: the extension parses it as JSONC
  [src: VSCQL-1.1.0 src/helpers/cqlHelpers.ts:141], and the server's Jackson parser allows comments
  [src: CQLLS-5.2.0 ls/server/…/manager/JsonLibraryResolutionConfigProvider.kt:20].
- **A file that doesn't parse is ignored without a message in the editor**: the extension falls back
  to its defaults and only logs the error [src: VSCQL-1.1.0 src/helpers/cqlHelpers.ts:134-145].
- **Saving from the Configuration Editor removes comments** from a `.jsonc` file, after a
  confirmation prompt. At 1.1.0 it also drops `validation` settings that equal their defaults. If
  neither file exists, the editor creates `config.json`
  [src: VSCQL-1.1.0 src/views/configEditorWebview.ts:618-640]
  [src: VSCQL-1.1.0 src/views/configEditorWebview.ts:28-73] [src: VSCQL-1.1.0 src/helpers/cqlHelpers.ts:48-54].

## Keys

| Key | Read by | Default | Meaning |
| --- | --- | --- | --- |
| `testCasesToExclude` | extension | `[]` | Test cases to skip ([below](#excluding-test-cases)) |
| `parameters` | extension | none | Parameter values ([below](#parameters)) |
| `resultFormat` | extension | `"flat"` | `"flat"` or `"individual"` ([below](#result-formats)) |
| `flatResultsInSubfolder` | extension | `false` | Write the flat file into `results/<Lib>/` |
| `validation` | extension, which sends the checks to the language server | none (off) | Test case validation, 1.1.0 only ([below](#validation)) |
| `libraryResolution` | language server | patch-flexible | `"strict"`; any other value means patch-flexible |
| `unqualifiedCrossProjectSearch` | language server | `false` | Search other projects for unqualified includes |
| `projectSearchOrder` | language server | `[]` | Projects to search first; others follow alphabetically |
| `projectSearchExclude` | language server | `[]` | Projects never searched |

[src: VSCQL-1.1.0 src/helpers/cqlHelpers.ts:24-44]
[src: CQLLS-5.2.0 ls/server/…/manager/LibraryResolutionConfig.kt:3-10]
[src: CQLLS-5.2.0 ls/server/…/manager/JsonLibraryResolutionConfigProvider.kt:57-79]. The last four are
described in [library-resolution.md](library-resolution.md).

**The bundled schema knows only `testCasesToExclude`, `parameters` and `validation`**, and forbids
anything else (`additionalProperties: false`) [src: VSCQL-1.1.0 schemas/cql-config.schema.json:5-112].
So VS Code marks the other six keys "not allowed", though they work. The wiki lists this as a known
issue in 1.0.0 [src: WIKI-926c7d7 User-Guide.md:1125], and 1.1.0 doesn't fix it. At 1.1.0 the schema
is attached to both `config.jsonc` and `config.json` [src: VSCQL-1.1.0 package.json:905-914]; 1.0.0
attached it only to `config.jsonc`, so `config.json` got no checking at all
[src: VSCQL-1.1.0 CHANGELOG.md:25].

## Excluding test cases

```jsonc
{
  "testCasesToExclude": [
    { "library": "MyMeasure", "testCase": "a1b2c3d4-e5f6-7890-abcd-ef1234567890", "reason": "Pending a terminology fix" }
  ]
}
```

Each entry needs `library`, `testCase` (the test case folder name) and `reason`
[src: VSCQL-1.1.0 schemas/cql-config.schema.json:8-20]. Excluded test cases are not run
[src: VSCQL-1.1.0 src/commands/execute-cql-file.ts:98-111].

## Result formats

| Format | Written to | Notes |
| --- | --- | --- |
| `flat` (default) | `input/tests/results/<Lib>.txt`, or `input/tests/results/<Lib>/<Lib>.txt` with `flatResultsInSubfolder` | One text log for all test cases; opens after the run; not shown in the CQL Explorer |
| `individual` | `input/tests/results/<Lib>/TestCaseResult-<testCase>.json` (`TestCaseResult-no-context.json` when there is no test case) | One JSON file per test case; shown under the test case in the CQL Explorer |

[src: VSCQL-1.1.0 src/helpers/cqlHelpers.ts:46] [src: VSCQL-1.1.0 src/commands/execute-cql-file.ts:260-264]
[src: VSCQL-1.1.0 src/commands/execute-cql-file.ts:425-431] [src: WIKI-926c7d7 User-Guide.md:452-541].
`<Lib>` is the `.cql` **file name**, not the name in the `library` declaration
[src: VSCQL-1.1.0 src/commands/execute-cql-file.ts:95]; the wiki says the two must match
[src: WIKI-926c7d7 User-Guide.md:391].

In the flat log, not every message is an error: look for `ERROR:` at the start of a message
[src: WIKI-926c7d7 User-Guide.md:472]. An individual result file holds `executedAt`, `libraryName`,
`testCaseName`, `testCaseDescription` (from the test case's MeasureReport, if any; see
[user-guide.md](user-guide.md#test-cases-and-test-data)),
`parameters`, `results` (one per top-level `define`) and `errors`
[src: VSCQL-1.1.0 src/commands/execute-cql-file.ts:380-431] [src: WIKI-926c7d7 User-Guide.md:487-519].

Results are text, formatted by the server: `true`, `false`, `null`, a FHIR resource as
`Encounter(id=enc-1)`, a list in brackets, an interval with its brackets and bounds
[src: CQLLS-5.2.0 ls/server/…/command/CqlEvaluator.kt:345-372].

### When a definition fails at run time

Each test case is evaluated on its own, all of the library's definitions together. If any definition
throws a run-time error, that test case gets **no results at all**: its block in the flat log is a
single `Error=<message>` line (with `(cause: …)` when the root cause differs), and an individual result
file has an empty `results` and the message in `errors`. The other test cases still run
[src: CQLLS-5.2.0 ls/server/…/command/CqlEvaluator.kt:545-631]
[src: VSCQL-1.1.0 src/commands/execute-cql-file.ts:393-401]. So one failing definition hides every
other value for that case. To find it, read the message (the language server log has the full cause
chain), then comment definitions out, or debug the test case, until the rest run. Compiling cleanly
doesn't rule this out: an invalid interval, a cast that fails, or a value the data provider can't
build all compile and fail at run time.

## Parameters

Values for a library's `parameter` declarations, at three levels. The same name at a higher level
wins [src: VSCQL-1.1.0 src/helpers/parametersHelper.ts:12-22]:

```jsonc
{
  "parameters": [
    // global: every library
    { "name": "Measurement Period", "type": "Interval<DateTime>", "value": "Interval[@2024-01-01, @2025-01-01)" },
    // library: matched by name, and by version only if "version" is given
    {
      "library": "MyMeasure",
      "parameters": [ { "name": "Product Line", "type": "String", "value": "'HMO'" } ],
      // test case: keyed by the test case folder name
      "testCases": {
        "a1b2c3d4-e5f6-7890-abcd-ef1234567890": [ { "name": "Product Line", "type": "String", "value": "'Medicaid'" } ]
      }
    }
  ]
}
```

- **Matching.** A library block matches the `.cql` file name; its optional `version` must equal the
  version in the file's `library` declaration exactly; test case keys are folder names
  [src: VSCQL-1.1.0 src/helpers/parametersHelper.ts:31-64] [src: VSCQL-1.1.0 src/helpers/fileHelper.ts:64-66].
- **`name`** is the parameter name exactly as declared, case-sensitive, without CQL's double quotes:
  `Measurement Period`, not `"Measurement Period"` [src: WIKI-926c7d7 User-Guide.md:1133].
- **`type`** is one of `String`, `Integer`, `Decimal`, `Boolean`, `DateTime`, `Date`, `Time`,
  `Quantity`, `Interval<DateTime>`, `Interval<Date>` [src: VSCQL-1.1.0 schemas/cql-config.schema.json:124-137].
- **`value` is CQL, not JSON.** The server compiles each value as a CQL literal in a throw-away
  library and evaluates it [src: CQLLS-5.2.0 ls/server/…/command/CqlEvaluator.kt:181-233]. So
  strings need CQL single quotes (`"'HMO'"`), numbers and booleans none, and FHIR types such as
  `FHIR.Period` don't work [src: WIKI-926c7d7 User-Guide.md:1133-1180]. At 1.1.0 the schema's
  description of `value` says the same, with an example for each type
  [src: VSCQL-1.1.0 schemas/cql-config.schema.json:139-142].
- **Dates.** When `type` contains `DateTime`, a bare date such as `@2024-01-01` is turned into
  `@2024-01-01T`; with `Date` types nothing is converted. The value must still match the parameter's
  declared CQL type [src: CQLLS-5.2.0 ls/server/…/command/CqlEvaluator.kt:181-233]
  [src: WIKI-926c7d7 User-Guide.md:1135].
- **One bad value drops them all.** If any value fails to compile or evaluate, the server logs
  `Failed to evaluate parameter values for [...]` and passes **no** configured parameters for that
  library, so every parameter falls back to its CQL default
  [src: CQLLS-5.2.0 ls/server/…/command/CqlEvaluator.kt:181-233]. The run doesn't fail. Check the
  language server log, and the `parameters` in an individual result file.

**Where a value came from.** In an individual result file each parameter has a `source`:
`config-global`, `config-library`, `config-test-case`, or `default` for a parameter the run didn't
supply, which used its CQL default. Defaults are listed after the configured ones and have no `type`
[src: VSCQL-1.1.0 src/model/parameters.ts:1] [src: VSCQL-1.1.0 src/commands/execute-cql-file.ts:409].

Debug sessions use the same merged parameters as execution
[src: VSCQL-1.1.0 src/commands/debug-test-case.ts:62-90].

## Validation

New in 1.1.0, not in the stable 1.0.0, and it needs cql-language-server 5.1.0 or newer (1.1.0
downloads 5.2.0) [src: VSCQL-1.1.0 CHANGELOG.md:15-25]. The language server checks a test case's
resource files and the extension shows the findings in the Problems panel, at the file and line, and
as icons on the test case and its files in the CQL Explorer
[src: VSCQL-1.1.0 src/commands/validate-test-case.ts:413-559] [src: VSCQL-1.1.0 CHANGELOG.md:16-19].

**Running it.**

- `CQL: Validate Test Case Resources` (`cql.test-case.validate`), from the Command Palette or the
  Explorer context menu on `input/tests`. With a `.cql` file open it validates that library's test
  case folders; with a `.json` file open it validates that file's test case folder
  [src: VSCQL-1.1.0 src/commands/validate-test-case.ts:61-94] [src: VSCQL-1.1.0 package.json:830].
- **Validate Test Case Resources** and **Validate All Test Cases** in the CQL Explorer
  [src: VSCQL-1.1.0 package.json:245-260].
- On save, and before Execute CQL or Debug, if `config.jsonc` turns them on (below).

A single JSON file other than a Bundle is never checked alone: the extension sends its test case
folder instead, because checked alone it would report a missing Patient and dangling references
[src: VSCQL-1.1.0 src/commands/validate-test-case.ts:197-222]. A suite folder is expanded into its
test case folders, so a suite-level file such as `Group-*.json` isn't treated as a test case
[src: VSCQL-1.1.0 src/commands/validate-test-case.ts:311-325] [src: VSCQL-1.1.0 CHANGELOG.md:24].

**Settings** go in a `validation` object in `config.jsonc`:

```jsonc
{
  "validation": {
    "onSave": true,
    "beforeExecute": "warn",
    "options": { "checkMadieStructure": false, "sharedDirs": ["common"] },
    "profile": "quick",
    "packages": ["hl7.fhir.us.qicore#6.0.0"]
  }
}
```

| Key | Default | Meaning |
| --- | --- | --- |
| `onSave` | `false` | Validate a test case folder, debounced, when one of its JSON files is saved |
| `beforeExecute` | `"off"` | Before Execute CQL or Debug: `"warn"` asks whether to run when there are errors, `"block"` stops the run |
| `options` | all checks on | `checkReferences`, `checkDuplicateIds`, `checkPatientLinkage`, `checkRequiredFields`, `checkMadieStructure` (set one to `false` to skip it), and `sharedDirs` |
| `profile` | `"off"` | FHIR profile validation with the HL7 FHIR Validator: `"quick"` or `"full"` |
| `suppress` | `[]` | Validator message ids (or message text containing a space) to drop |
| `downgrade` | `[]` | Validator message ids to report as warnings |
| `packages` | `[]` | Extra FHIR packages as `id#version`, on top of the IG's `dependsOn` |

[src: VSCQL-1.1.0 schemas/cql-config.schema.json:32-111] [src: VSCQL-1.1.0 src/helpers/cqlHelpers.ts:24-36].
The Configuration Editor has a Validation section for the same settings
[src: VSCQL-1.1.0 CHANGELOG.md:23].

Points to know:

- **Which saves trigger it.** Only `.json` files inside a test case folder under `input/tests`.
  Files under a `results` or `shared` folder, `config.json(c)`, and files directly in `input/tests`
  are skipped, and so is a suite-level file [src: VSCQL-1.1.0 src/commands/validate-test-case.ts:130-188].
- **`sharedDirs`** are relative to `input/tests`. A `shared` folder next to a test case is always read
  [src: VSCQL-1.1.0 schemas/cql-config.schema.json:78-83]
  [src: VSCQL-1.1.0 src/commands/validate-test-case.ts:447-455].
- **`"full"` profile validation runs only from the command or the CQL Explorer.** On save and before
  execution, `"full"` runs as `"quick"` [src: VSCQL-1.1.0 src/commands/profile-validation.ts:34-47].
- **Profile validation needs an `ig.ini`** at or above `input/tests`. The first run builds the
  validator, which takes 30 seconds to 2 minutes, and until it's ready only the custom checks are
  reported [src: VSCQL-1.1.0 schemas/cql-config.schema.json:86-91].
- **`"block"` fails closed.** If validation can't run at all, a single run asks whether to run anyway,
  and a batch run stops. `"warn"` runs anyway. In a batch run `"warn"` logs the error count and runs
  without asking [src: VSCQL-1.1.0 src/commands/validate-test-case.ts:629-730].
- **The settings come from one project.** For a run over several folders, the extension reads
  `config.jsonc` from the project of the first folder
  [src: VSCQL-1.1.0 src/commands/validate-test-case.ts:443-466].
