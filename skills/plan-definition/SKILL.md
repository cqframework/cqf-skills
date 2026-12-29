---
name: plan-definition
description: Author, review, apply and debug FHIR R4 PlanDefinition and ActivityDefinition resources — ECA rules, order sets, protocols, actions, conditions, behaviors, dynamicValues, CQL expressions and libraries — and the $apply operation, as R4, CPG 2.0.0 and R5 define it and as the clinical-reasoning reference implementation (HAPI FHIR) actually runs it. Includes a script to run $apply locally. Use for writing or explaining PlanDefinitions and ActivityDefinitions, predicting or debugging an $apply result, and choosing expression languages.
license: CC0-1.0
---

# PlanDefinition and $apply

A PlanDefinition is a computable plan: actions with conditions, behaviors and definitions, applied to
a subject with `$apply` to produce proposed requests. An ActivityDefinition is the template for one
request. This skill covers both, and `$apply`, in three layers that don't always agree: the FHIR R4
specification, the CPG 2.0.0 IG, and clinical-reasoning, the reference implementation in HAPI FHIR.

Related skills: `cpg` (CPG profiles and extensions), `crmi` (artifact profiles, packaging and
`$data-requirements`), `cql-ig` (packaging CQL as a Library), `cql` (the language), `fhir` (base R4
element tables), `vscode-cql` (running the CQL against test data), `questionnaire` (Questionnaires, `$populate` and `$extract`).

## Versions

| Source | Version |
| --- | --- |
| FHIR | R4 4.0.1 (with R4B and R5 where they differ) |
| CPG | 2.0.0 (STU2) |
| clinical-reasoning (`cqf-fhir-cr`) | 4.18.0 (2026-12-15), with the CQL engine 5.9.0. cql-language-server 5.2.0, in the VS Code CQL extension 1.1.0 (a pre-release), uses it too; 5.0.0, in the stable extension 1.0.0, still uses 4.13.0 (see below) |

## When the Implementation Version Differs

Behaviour of the reference implementation is cited to its code at 4.18.0 (the `CR-4.18.0` citations) and
checked by running it (`resources/probes/2026-11-14/` on 4.13.0, re-run on 4.16.0 in
`resources/probes/2026-11-24/` and on 4.18.0 in `resources/probes/2026-12-19/`). Every 2026-11-14 probe
gave the same result on 4.16.0. On 4.18.0 one result changed: `text/fhirpath` `'abc'.matches('b')` is
true, because 4.18.0 brings the CQL engine 5.9.0, whose `Matches` is a partial match. What 4.13.0
(and so the VS Code CQL extension 1.0.0) does differently:

- With several libraries and no `expression.reference`, 4.13.0 picks one arbitrarily (it holds them in
  an unordered map); 4.16.0 and later use the first declared.
- `$r5.apply` adds each input profile's Questionnaire item at the top level; 4.16.0 and later group an
  action's items when there is more than one ([apply.md](resources/apply.md#operations-and-result)).
- `matches` in a `text/fhirpath` expression matches the whole string, as in every release before 4.18.0.

For another release:

1. Find the server's `cqf-fhir-cr` version (for HAPI FHIR, its release notes or dependencies).
2. Read the cited code at that tag on GitHub ([SOURCES.md](resources/SOURCES.md)), finding it by content
   near the cited lines; or change the version in `scripts/apply/pom.xml` and run the content locally.
3. Answer from that version, saying so.

## Quick Reference

```json
{
  "resourceType": "PlanDefinition",
  "url": "http://example.org/fhir/PlanDefinition/follow-up",
  "version": "1.0.0",
  "status": "active",
  "type": { "coding": [{ "system": "http://terminology.hl7.org/CodeSystem/plan-definition-type", "code": "eca-rule" }] },
  "library": ["http://example.org/fhir/Library/FollowUpRules"],
  "action": [{
    "id": "follow-up",
    "title": "Schedule a follow-up visit",
    "condition": [{
      "kind": "applicability",
      "expression": { "language": "text/cql-identifier", "expression": "Needs Follow Up" }
    }],
    "definitionCanonical": "http://example.org/fhir/ActivityDefinition/follow-up-visit|1.0.0",
    "dynamicValue": [{
      "path": "action.description",
      "expression": { "language": "text/cql-identifier", "expression": "Follow Up Reason" }
    }]
  }]
}
```

- **Expressions:** name an expression in the PlanDefinition's one `library` with `text/cql-identifier`
  (R4B/R5 code; R4 itself uses `text/cql` for both named and inline CQL). With more than one library,
  set `expression.reference` to the library's canonical.
- **Conditions:** only `applicability` decides whether an action applies; several are ANDed.
- **dynamicValue paths** are relative to the generated resource (`priority`), or `%action.x` /
  `action.x` for the RequestGroup action.
- **Results:** R4 `$apply` returns a CarePlan holding a RequestGroup; CPG 2.0.0 and R5 return a Bundle
  per subject; clinical-reasoning's `$r5.apply` returns Parameters holding such Bundles. None returns a
  GuidanceResponse.
- **Run it locally:** `scripts/apply/run.sh <project> plan <PlanDefinition id> Patient/<id>`, with
  `-p "As Of=dateTime:2026-12-01"` for each CQL parameter; it filters value set retrieves in memory,
  which the file repository needs ([apply.md](resources/apply.md#running-apply-locally)). On Windows, run
  `powershell -ExecutionPolicy Bypass -File scripts/apply/run.ps1` with the same arguments. In a
  Windows PowerShell 5.1 window, run `Set-ExecutionPolicy -Scope Process Bypass` first (it affects only
  that window), then `& .\scripts\apply\run.ps1` instead when an argument contains `"` or is empty: 5.1
  changes such arguments when it starts another `powershell.exe`.

## Known Gotchas

In clinical-reasoning 4.18.0 (each verified by running it):

- **A null or failing condition keeps the action, but drops its definition and children**; only a
  false condition removes it. Check the RequestGroup for actions with no `resource`, and for a
  `cqf-messages` extension, which holds the errors.
- **`text/fhirpath` is evaluated by the CQL engine**, so where FHIRPath and CQL differ, the CQL answer
  wins. Before 4.18.0 that included `matches`, which was a whole-string match.
- **Any unknown expression language is treated as a named expression**, not rejected.
- **With several libraries and no `expression.reference`, the first library declared is used**, even
  if a later one defines the name; 4.13.0 picked one arbitrarily. Set `expression.reference` whenever
  there is more than one library.
- **`$r5.apply` turns each action `input` profile into a Questionnaire group item**, and wraps an
  action's items in a group titled from the action when it adds more than one (new in 4.16.0).
- **Behaviors aren't enforced**: every applicable child of an `exactly-one` group is returned; only
  `selectionBehavior` is copied to the RequestGroup.
- **A Questionnaire definition is contained as is**, not wrapped in a Task.
- **ActivityDefinition requests default to status `active`** (ServiceRequest and MedicationRequest
  intent `order`), not the specification's `draft`/`option`; many kinds come out empty unless
  dynamicValues fill them; `transform` isn't applied.
- **An ActivityDefinition's dynamicValues use its own `library`**, not the PlanDefinition's.
- **`userType`, `userTaskContext`, `setting` and `settingContext` are ignored.**
- **A canonical matching several resources fails the whole operation**: version your canonicals.

In the specifications:

- **`text/cql-identifier` and `text/cql-expression` aren't R4 codes** (they're R4B/R5); the binding is
  extensible, and CPG uses them. `text/cql.identifier` isn't a code anywhere.
- **`selectionBehavior` is on the group**, not its children; `requiredBehavior` is a different question.
- **Trigger types** are `named-event`, `periodic`, `data-changed` (and `data-added`, `data-modified`,
  `data-removed`), `data-accessed`, `data-access-ended`; there's no `data-requested`.
- **`userType` and the other context parameters are CodeableConcepts**, and `parameters` is a CPG
  addition, not an R4 one.

## Supporting Files

| File | Contents |
| --- | --- |
| [resources/plandefinition.md](resources/plandefinition.md) | Elements, actions, behaviors, conditions, expressions and libraries, dynamicValue, triggers, relatedAction |
| [resources/activitydefinition.md](resources/activitydefinition.md) | Elements, and applying one in the specification and in clinical-reasoning |
| [resources/apply.md](resources/apply.md) | `$apply` parameters and results (R4, CPG, R5), the specification's processing, what clinical-reasoning does, and running it locally |
| [resources/SOURCES.md](resources/SOURCES.md) | The pinned sources and how to read a citation |
| [resources/probes/2026-11-14/](resources/probes/2026-11-14/RESULTS.md) | The probe project and what `$apply` returned for it (4.13.0) |
| [resources/probes/2026-11-24/](resources/probes/2026-11-24/RESULTS.md) | The same probes on 4.16.0, and Questionnaire items for action inputs |
| [scripts/apply/](scripts/apply/run.sh) | Runs `$apply` with clinical-reasoning 4.18.0 (Java 17+, Maven) |

For maintainers: `scripts/fetch-sources.sh` (Windows: `scripts/fetch-sources.ps1`) caches the clinical-reasoning clone,
`scripts/lint_skill_pd.py` checks citations, and `scripts/check_release.py` reports which citations a new
release touches.
