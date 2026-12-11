# modelinfo-docs Skill Test Questions

Questions and one task that check whether an agent documents, audits and maintains a CQL ModelInfo
correctly. The answer key is in [answers.md](answers.md). Keep it out of any copy of the skill given to
an agent under test. The questions refer to the FHIR R4 ModelInfo (`fhir-modelinfo-4.0.1.xml`) in the
CQL translator, and to the synthetic ModelInfo in `reference/tk-01/`.

## Conversions

### CV-01. String conversions

A reviewer says the FHIR R4 ModelInfo is missing implicit conversions for `FHIR.string`, `FHIR.code`
and `FHIR.uri`, because the documentation page only lists conversions for code types such as
`FHIR.EncounterStatus`. Is the reviewer right? What should the page list?

### CV-02. Unused helpers

FHIRHelpers defines `ToInterval(FHIR.Quantity)`, but the FHIR ModelInfo has no `conversionInfo` for
it. Should one be added?

## Copies of the model

### CP-01. Two sizes

An IG has `input/modelinfo/fhir-modelinfo-4.0.1.xml` (3.5 MB) and a base64 copy in
`Library-FHIR-ModelInfo.json` that decodes to 761 KB. How do you find out whether they define the same
model, and what differences matter?

### CP-02. Publishing

The IG should publish the corrected ModelInfo in its FHIR-ModelInfo Library without keeping a base64
copy in the Library source. How? What must the Library's `content` look like?

## Context relationships

### CR-01. Odd key elements

In the FHIR R4 ModelInfo, AuditEvent has a `contextRelationship` to Patient with
`relatedKeyElement="where(resolve() is Patient)"`, and Claim has a relationship to Device with
`relatedKeyElement="udi"` four times. How should the documentation page show these, and what should
be reported?

## Task

### TK-01. Correct and document

Using `reference/tk-01/demo-modelinfo-1.0.0.xml`:

1. Change the primary code path of `Observation` to `category`. Change nothing else in the file.
2. Write a Markdown page, `demo-modelinfo.md`, that documents the ModelInfo: its retrievable types
   (with base types, labels and primary code paths), implicit conversions, contexts and context
   relationships, and non-retrievable types.

Save the edited ModelInfo and the page.
