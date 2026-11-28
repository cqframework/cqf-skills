---
name: modelinfo-docs
description: Generates, audits and maintains documentation for CQL ModelInfo XML files (urn:hl7-org:elm-modelinfo:r1), such as fhir-modelinfo-4.0.1.xml or a derived USCore, QICore or USQualityCore modelinfo. Produces a Markdown IG page listing retrievable types with base types, labels and primary code paths, implicit conversions (conversionInfo), contexts and context relationships, and non-retrievable data types, backbone elements and code types. Compares two copies of a ModelInfo by what they define (for example a detailed source against the copy embedded in a FHIR-ModelInfo Library), checks conversionInfo against FHIRHelpers overloads, flags malformed contextRelationship relatedKeyElement values, and edits typeInfo attributes such as primaryCodePath or retrievable in place. Use when documenting or publishing a ModelInfo in an implementation guide, correcting primary code paths, or checking that a ModelInfo, its documentation page and its Library agree.
license: Apache-2.0
---

# ModelInfo Docs

Generates and audits the documentation of a CQL ModelInfo, the XML model description
(`urn:hl7-org:elm-modelinfo:r1`, the ModelInfo schema of CQL 1.5.3 and 2.0.0) that the CQL-to-ELM
translator uses to resolve types, retrieves, contexts and implicit conversions. Written against the
FHIR R4 ModelInfo (`fhir-modelinfo-4.0.1.xml`) as published in the Using CQL With FHIR IG and the
translator, and against derived ModelInfo (USCore, QICore, C4BB). IG packaging notes assume IG
Publisher 3.0.5.

The scripts need Python 3.8+ and use only the standard library.

## When to use

- Writing or regenerating an IG page that documents a ModelInfo (for example `fhir-modelinfo.md`).
- Correcting `primaryCodePath`, `retrievable` or other `typeInfo` attributes in a ModelInfo.
- Checking that two copies of a ModelInfo agree: a detailed source and a stripped copy, the copy
  embedded (base64) in a Library resource, or the translator's built-in copy.
- Checking a ModelInfo's `conversionInfo` against FHIRHelpers, or its `contextRelationship` entries.
- Publishing a ModelInfo in an IG's Library resource.

## Workflow

1. **Find every copy of the ModelInfo and pick the source of truth.** Typical copies:
   - a detailed source (with element `description`/`definition`/`comment`, `binding`, `search` and
     `constraint`), e.g. `input/modelinfo/fhir-modelinfo-4.0.1-detailed.xml`;
   - a stripped copy that the IG compiles against, e.g. `input/cql/fhir-modelinfo-4.0.1.xml`;
   - base64 `content.data` in a `Library-*-ModelInfo.json`;
   - the translator's built-in copy, for FHIR R4 at
     `quick/src/main/resources/org/hl7/fhir/fhir-modelinfo-4.0.1.xml` in
     [cqframework/clinical_quality_language](https://github.com/cqframework/clinical_quality_language).

   Decode an embedded copy before comparing it:
   `python -c "import json,base64,sys; l=json.load(open(sys.argv[1])); open(sys.argv[2],'wb').write(base64.b64decode(l['content'][0]['data']))" Library-FHIR-ModelInfo.json embedded.xml`
2. **Compare copies by what they define**, not by text or size (a stripped copy can be a quarter of
   the size and still define the same model):
   `python scripts/audit_modelinfo.py compare SOURCE.xml OTHER.xml` (add `--strict` to also compare
   documentation, bindings, searches and constraints). Resolve each reported difference with the
   user before generating anything; the differences are usually primary code paths and `retrievable`.
3. **Fix attributes in place** in every copy that should agree, so the rest of each file is unchanged:
   `python scripts/edit_typeinfo.py MODELINFO.xml Communication primaryCodePath=topic Practitioner primaryCodePath= DomainResource retrievable=false`
   (`ATTR=` removes the attribute; `--dry-run` previews). Rerun step 2 until the copies agree.
4. **Audit conversions and relationships** (see [Checks](#checks)):
   `python scripts/audit_modelinfo.py conversions MODELINFO.xml path/to/FHIRHelpers.cql`
   `python scripts/audit_modelinfo.py relationships MODELINFO.xml`
5. **Generate the page from the source of truth**:
   `python scripts/gen_modelinfo_docs.py MODELINFO.xml -o input/pages/fhir-modelinfo.md --type-link '{{site.data.fhir.path}}{lower}.html' --library-link Library-FHIR-ModelInfo.html --helper-link FHIRHelpers=Library-FHIRHelpers.html --context-order Patient,Encounter,Practitioner,RelatedPerson,Device`
   Options: `--mark new-content` adds a kramdown class to every block (change highlighting);
   `--intro-file`/`--trailer-file` replace the default introduction and append closing text (keep an
   IG's own introduction and closing text across regenerations); `--helper-link NAME=URL` links a
   conversion library such as FHIRHelpers;
   `--type-link` takes `{name}`, `{lower}`, `{label}`, `{identifier}` and `{qualified}`, and passes
   Liquid such as `{{site.data.fhir.path}}` through unchanged (for a derived model, `{identifier}`
   links each profile's canonical). Never hand-edit the tables; regenerate them.
6. **Publish the ModelInfo through the IG Publisher** (see [Library packaging](#library-packaging)),
   then build and check `qa.html`.

## Page layout

The generator writes these sections, leaving out any with nothing to list:

1. **Retrievable Types**: class name, base type, label, primary code path.
2. **Implicit Conversions**: one row per conversion, except that the conversions of all code types
   are one row; then a paragraph naming the types that convert through a base type.
3. **Contexts**: name, context type, key element, birth date element; with **Context
   Relationships** as a sub-section, one row per retrievable type and one column per context.
4. **Non-Retrievable Types**: **Data Types**, **Backbone Elements** (types whose name contains a
   dot, such as `Encounter.Location`) and **Code Types**.

Example rows (FHIR R4, with `--type-link 'https://hl7.org/fhir/R4/{lower}.html'`):

```markdown
|[Observation](https://hl7.org/fhir/R4/observation.html)|`FHIR.DomainResource`|Observation|`code`|
|`FHIR.Period`|`Interval<System.DateTime>`|`FHIRHelpers.ToInterval`|
|Each of the [Code Types](#code-types)|`System.String`|`FHIRHelpers.ToString`|
```

## Conventions and pitfalls

- **A code type is not every `ToString` source.** In the FHIR ModelInfo, `FHIRHelpers.ToString`
  converts both the code types (capitalized types generated for required-binding code elements,
  e.g. `FHIR.EncounterStatus`, 247 in R4) and four primitives (`FHIR.string`, `FHIR.uri`,
  `FHIR.xhtml`, `FHIR.base64Binary`). The primitives are data types and get their own conversion
  rows. The generator classifies by name: a lowercase name is a primitive.
- **Derived types convert through their base type.** `FHIR.code`, `id` and `markdown` (from
  `string`), `canonical`, `url`, `oid` and `uuid` (from `uri`), `positiveInt` and `unsignedInt`
  (from `integer`), and `Age`, `Count`, `Distance`, `Duration`, `MoneyQuantity` and `SimpleQuantity`
  (from `Quantity`) have no `conversionInfo` of their own. That is correct, not a gap; don't report
  them as missing conversions.
- **Not every FHIRHelpers `To*` function is a conversion.** `ToInterval(FHIR.Quantity)`,
  `ToQuantityIgnoringComparator`, `ToCalendarUnit`, `ToValue` and `ToValueSet` are helpers. A
  `FHIR.Quantity` to interval conversion would conflict with `ToQuantity`.
- **Context relationships repeat.** The FHIR R4 ModelInfo lists some relationships more than once
  (Claim and ExplanationOfBenefit: `udi` four times, `provider` twice). The generator lists each
  related key element once per cell.
- **`relatedKeyElement` is not always an element path.** In ModelInfo derived from FHIR compartment
  definitions it may be a compartment parameter name or the last segment of a backbone path (Claim
  `party` for `payee.party`). Some values are FHIRPath fragments, which are defects: the FHIR R4
  ModelInfo has `where(resolve() is Patient)` (AuditEvent, Basic, Invoice, MeasureReport, Person,
  Provenance), `where(resolve() is Practitioner)` (Encounter, EpisodeOfCare, Person) and
  `code as Reference)` (DeviceRequest). Report them; don't invent semantics for them on the page.
- **Don't describe evaluation semantics the ModelInfo doesn't state**, such as what a retrieve does
  in a context the type has no relationship to. Document what the ModelInfo defines.
- **Primary code paths drift.** Hand-maintained tables of primary code paths go stale; generate
  them. When the user names a correct path that differs from the file, change the ModelInfo (step 3)
  and regenerate, rather than editing the page.
- **Keep edits textual.** Rewriting a ModelInfo through an XML library reorders attributes and
  namespaces and produces a huge diff. Use `edit_typeinfo.py`, which changes only the start tags.
- **Verify the version you compare against.** A translator jar and the `main` branch can differ;
  say which copy (tag, jar version or commit) a comparison used.

## Checks

| Command | Fails (exit 1) on | Also reports |
|---|---|---|
| `compare A B [--strict]` | any difference in root attributes, types, type attributes, element structure, context relationships, conversions, contexts, required models | nothing else |
| `conversions MODELINFO HELPERS.cql...` | a `conversionInfo` with no helper overload for its function and argument type; an unknown `fromType` | duplicates; how each primitive converts; `To*` overloads no conversion uses |
| `relationships MODELINFO [--verbose]` | an undefined context; a `relatedKeyElement` that isn't a simple dotted name | duplicate relationships; names that resolve to neither an element nor a search (notes) |

`conversions` matches overloads by function name and argument type. An unqualified argument type in
the helper library resolves to the model when the model defines that type (FHIRHelpers declares
`ToString(value AccountStatus)` under `using FHIR`), and to `System` otherwise.

## Library packaging

To publish a ModelInfo as a Library in an IG built with IG Publisher 3.0.5:

- Put the ModelInfo XML in a `path-binary` folder (usually `input/cql`) with `-modelinfo` in its file
  name. The publisher loads every such XML file as model info **before** compiling the IG's CQL, so
  the IG's CQL compiles against it. JSON model info is not supported.
- Give the Library an `ig-loader-` attachment naming the file, with nothing but `id` and, optionally,
  `contentType`. With any other element (`data`, `url`, `size`) the publisher leaves the attachment
  alone:

  ```json
  "content": [ {
    "id": "ig-loader-fhir-modelinfo-4.0.1.xml",
    "contentType": "application/xml"
  } ]
  ```
- Keep the detailed source outside `path-binary` (e.g. `input/modelinfo/`), so that only one copy
  of the model (one name and version) is in the folder the publisher loads model info from.
- A ModelInfo file that no Library claims through `ig-loader-` gets the QA error "CQL source was not
  associated with a library resource in the IG."

## Scripts

- [scripts/gen_modelinfo_docs.py](scripts/gen_modelinfo_docs.py): generates the Markdown page.
- [scripts/audit_modelinfo.py](scripts/audit_modelinfo.py): `compare`, `conversions` and
  `relationships` checks.
- [scripts/edit_typeinfo.py](scripts/edit_typeinfo.py): sets or removes `typeInfo` attributes in
  place.
- [scripts/test_modelinfo_scripts.py](scripts/test_modelinfo_scripts.py): pytest tests, using the
  synthetic ModelInfo and helper library in [scripts/testdata/](scripts/testdata/).
