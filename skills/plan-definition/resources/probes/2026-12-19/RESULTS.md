# Probe results, 2026-12-19

Run with clinical-reasoning **4.18.0** (`org.opencds.cqf.fhir:cqf-fhir-cr`, released 2026-12-15, which
brings the CQL translator and engine 5.9.0 and HAPI FHIR 9.0.0), through `scripts/apply/run.sh`, and
compared with the same runs on 4.16.0. All data is synthetic. Timestamps and generated UUIDs were
ignored in the comparison.

From 4.18.0, `cqf-fhir-cql` and `cqf-fhir-utility` are Kotlin Multiplatform modules. `cqf-fhir-cr`
depends on their root artifacts, which hold no classes, so with only `cqf-fhir-cr` in `pom.xml`,
`Apply.java` fails to compile (`package org.opencds.cqf.fhir.cql does not exist`). `pom.xml` now also
names `cqf-fhir-cql-jvm` and `cqf-fhir-utility-jvm` at the same version.

## 1. The 2026-11-14 and 2026-11-24 probes, again

| Run | 4.18.0 compared with 4.16.0 |
| --- | --- |
| `plan probe Patient/adult-1` ([2026-11-14](../2026-11-14/RESULTS.md) §1, §2) | **one action differs**: below |
| `plan two-libs Patient/adult-1` (2026-11-14 §3) | identical |
| `r5 probe Patient/adult-1` (2026-11-14 §4) | **the same action differs** |
| `activity order-test Patient/adult-1` (2026-11-14 §5) | identical |
| `activity send-message Patient/adult-1` | identical |
| `r5 inputs Patient/adult-1` ([2026-11-24](../2026-11-24/RESULTS.md) §2) | identical, apart from the generated Questionnaire's version, which is a timestamp |

The action `fhirpath-matches` has the applicability condition `'abc'.matches('b')` in `text/fhirpath`.
On 4.16.0 (and 4.13.0) the condition was `false` and the action was removed. On 4.18.0 it is `true`
(`cpg-action-condition-result` `true`), so the action is in the RequestGroup. The expression still runs
in the CQL engine; the CQL engine 5.9.0 matches partially, as FHIRPath does.

Everything else the 2026-11-14 and 2026-11-24 records describe holds for 4.18.0.
