# Probe results, 2026-12-19

Run with clinical-reasoning **4.18.0** (`org.opencds.cqf.fhir:cqf-fhir-cr`, released 2026-12-15, which
brings the CQL translator and engine 5.9.0 and HAPI FHIR 9.0.0), through `scripts/sdc/run.sh`, on the
project in [../2026-11-14/](../2026-11-14/RESULTS.md), and compared with the same runs on 4.16.0.
Timestamps and generated UUIDs were ignored in the comparison.

From 4.18.0, `cqf-fhir-cql` and `cqf-fhir-utility` are Kotlin Multiplatform modules. `cqf-fhir-cr`
depends on their root artifacts, which hold no classes, so with only `cqf-fhir-cr` in `pom.xml`,
`Sdc.java` fails to compile. `pom.xml` now also names `cqf-fhir-cql-jvm` and `cqf-fhir-utility-jvm` at
the same version.

## 1. The 2026-11-14 probes, again

| Run | 4.18.0 compared with 4.16.0 |
| --- | --- |
| `populate pop Patient/adult-1`, with and without `patient=Patient/adult-1` (2026-11-14 §1, §2) | same answers; error messages gain a position (below) |
| `populate no-lib Patient/adult-1`, with and without `patient=Patient/adult-1` (§2, §3) | **`fp-matches` differs**; without `patient`, error messages gain a position |
| `populate ref Patient/adult-1`, alone, with `patient=Patient/child-1`, and with `encounter=Encounter/enc-1` (§2, §5) | identical |
| `populate two-libs Patient/adult-1`, with and without `patient=Patient/adult-1` (§4; [2026-11-24](../2026-11-24/RESULTS.md) §2) | identical: `noref` is still answered from PopRules, the first declared |
| `extract extract-1` … `extract-4`, `extract-noq` (§6) | identical results and errors (extract-1's serialization error lists the allowed Observation value types in another order) |
| `generate probe-observation` (§7) | identical |

**`fp-matches`.** `'abc'.matches('b')` in `text/fhirpath` gives `false` on 4.16.0 (and 4.13.0) and
**`true`** on 4.18.0. The expression still runs in the CQL engine; the CQL engine 5.9.0 matches
partially, as FHIRPath does.

**Error messages.** A compile error in an expression now names the line and column in the library
generated for it. On 4.16.0: `Library expression-1.0.0 loaded, but had errors: Could not resolve
identifier %patient in the current library.` On 4.18.0: `… but had errors: expression-1.0.0 16:3-16:10
Could not resolve identifier %patient in the current library.` The position is in the generated
library, not in the Questionnaire.

Everything else the 2026-11-14 and 2026-11-24 records describe holds for 4.18.0.
