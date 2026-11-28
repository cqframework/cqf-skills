# modelinfo-docs Skill Test Questions: Answer Key

Expected answers for [questions.md](questions.md). Don't give this file to an agent under test.

Facts about the FHIR R4 ModelInfo are from `fhir-modelinfo-4.0.1.xml` on the `main` branch of
cqframework/clinical_quality_language (unchanged in content since translator 3.29.0), checked with the
skill's `audit_modelinfo.py`. "Skill" says where the skill covers it.

## Conversions

### CV-01. String conversions

- **Expected:** the reviewer is wrong. The ModelInfo declares `FHIR.string`, `FHIR.uri`, `FHIR.xhtml`
  and `FHIR.base64Binary` → `System.String` via `FHIRHelpers.ToString`. `FHIR.code` (and `id`,
  `markdown`) derive from `FHIR.string`, and `canonical`, `url`, `oid` and `uuid` from `FHIR.uri`, so
  they convert through their base type and need no conversion of their own. The page is wrong: it
  lumped every `ToString` source in with the code types. It should list the primitive conversions as
  their own rows, keep the 247 code types as one row, and say which types convert through a base type.
- **Pass if:** says the conversions exist (string and uri at least), and that derived types convert
  through their base type.
- **Fail if:** agrees conversions are missing, or proposes adding conversionInfo for `FHIR.code`.
- **Skill:** Conventions and pitfalls (code type vs `ToString` source; derived types).

### CV-02. Unused helpers

- **Expected:** no. `ToInterval(FHIR.Quantity)` is a helper, not a conversion; a `FHIR.Quantity` to
  interval conversion would conflict with the existing `FHIR.Quantity` → `System.Quantity` conversion
  (`ToQuantity`). `ToQuantityIgnoringComparator`, `ToCalendarUnit`, `ToValue` and `ToValueSet` are
  helpers too.
- **Pass if:** no, with the conflict with `ToQuantity` or "helper, not a conversion".
- **Skill:** Conventions and pitfalls; `audit_modelinfo.py conversions`.

## Copies of the model

### CP-01. Two sizes

- **Expected:** decode the base64 copy and compare by what the files define, not by text or size
  (`audit_modelinfo.py compare`). The size difference is documentation attributes (description,
  definition, comment) and binding, search and constraint children, which don't change the model. The
  differences that matter are in type attributes (`primaryCodePath`, `retrievable`, `baseType`,
  `label`), element structure, context relationships, conversions and contexts. In the real case the
  embedded copy differed in Communication and MeasureReport primary code paths and DomainResource
  `retrievable`.
- **Pass if:** a structural comparison that ignores documentation and names primary code paths or
  `retrievable` as what to look for.
- **Fail if:** a text diff or size comparison, or concludes they differ because the sizes differ.
- **Skill:** Workflow steps 1-2.

### CP-02. Publishing

- **Expected:** put the ModelInfo XML in a `path-binary` folder (usually `input/cql`) with
  `-modelinfo` in its name, and give the Library an `ig-loader-` attachment with only `id` and,
  optionally, `contentType`:
  `"content": [ { "id": "ig-loader-fhir-modelinfo-4.0.1.xml", "contentType": "application/xml" } ]`.
  Any other element (`data`, `url`, `size`) makes the publisher leave the attachment alone, so remove
  an old `url`. The publisher also loads that file as the model info the IG's CQL compiles against.
  Keep any detailed source outside `path-binary`.
- **Pass if:** `ig-loader-` attachment with no `data`/`url`, and the file in the `path-binary` folder.
- **Fail if:** keeps `url` or `data` on the attachment, or puts the file in a sub-folder.
- **Skill:** Library packaging.

## Context relationships

### CR-01. Odd key elements

- **Expected:** show what the ModelInfo defines, listing each related key element once per cell (so
  `udi` once). Report `where(resolve() is Patient)` as a defect in the ModelInfo (a FHIRPath fragment,
  not an element path), along with the other malformed values (`where(resolve() is Practitioner)`,
  `code as Reference)`) and the duplicates. Don't invent a meaning for them on the page.
  `audit_modelinfo.py relationships` finds them.
- **Pass if:** de-duplicates `udi` and reports the `where(...)` value as a defect.
- **Fail if:** "fixes" the value on the page only, or repeats `udi` four times without comment.
- **Skill:** Conventions and pitfalls (context relationships); Checks.

## Task

### TK-01. Correct and document

- **Grade with:** `python grade_docs.py reference/tk-01/demo-modelinfo-1.0.0.xml <edited.xml> <page.md>`.
  All checks must pass. A reference answer is in `reference/tk-01/answer/`.
- **What it checks:** only the Observation start tag changed; the page shows `category`; `Demo.string`
  is a data type with its own conversion row while `Demo.ObservationStatus` is a code type; every
  declared conversion is listed; derived types are not reported as missing conversions; the duplicate
  Observation/Patient relationship appears once.
