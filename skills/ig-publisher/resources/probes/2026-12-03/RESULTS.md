# Probe 2026-12-03: IG Publisher 3.0.9 on EX-DQM-CMS-2025, with cqf.fhir.template 2.0.0

Records what two publisher builds did on a copy of one IG with its template set to cqf.fhir.template
2.0.0 (base fhir2.base.template 1.0.0), to check the template re-pin. It is evidence of behaviour at
these versions and in this environment, not of what the publisher or template is meant to do. The skill
cites it as PROBES-2026-12-03.

## Environment

| Item | Value |
| --- | --- |
| Publisher | `publisher.jar` from `https://github.com/HL7/fhir-ig-publisher/releases/download/3.0.9/publisher.jar`; it reports "FHIR IG Publisher Version 3.0.9 (Git# 38ebb4747eec)" (`run1-log-excerpts.txt`) |
| Jar sha256 | `4f111b071ae3045c041b01f2da0444df80d7784285c3848584db5acf04e7abb0` (244,441,258 bytes) |
| Java | Temurin 21.0.13.1, Windows 11 amd64 |
| Terminology server | `https://tx.fhir.org`, with the ecosystem `https://ecosystem.hl7.org/tx-reg` |
| IG | A copy of dqm-content-cms-2025 at 46b11c35 (the same commit as the earlier probes), without `.git`, `bundles/`, `out/`, `temp/`, `output/`, `template/` or `fsh-generated/`. `input-cache/txcache` was copied. Because the copy isn't a git repository, every script in its root counts for the committed-scripts check |
| Template | **Changed**: the copy's `ig.ini` was edited from `cqf.fhir.template#0.7.1` to `cqf.fhir.template#2.0.0` (`run-template.diff`; the edit also changed the file's line endings from CRLF to LF) |
| Package cache | A new, empty folder, via `-package-cache-folder` |

## Command

The same for both runs (`<probe>` is the scratch folder):

```sh
java -Djava.io.tmpdir=<probe>/tmp -jar <probe>/jar/publisher.jar -ig <probe>/ig -no-errors -package-cache-folder <probe>/pkgcache
```

## Runs

| Run | Change | Result |
| --- | --- | --- |
| 1 | the template change above | Completed in 23 min 51 s, most of it downloading packages: err = 1507, warn = 1503, info = 248. Exit 1 (`-no-errors`) |
| 2 | In the IG resource, `path-liquid-ig` changed to `path-liquid` (same folder, `templates/liquid`), and a marker line added to the IG's `templates/liquid/Measure.liquid` (`run2-liquid.diff`) | Completed in 7 min 14 s: err = 1572, warn = 1503, info = 248. Exit 1 |

## Findings

### 1. The template chain loads and runs

The log shows `Load Template from cqf.fhir.template#2.0.0`, then `fhir2.base.template#1.0.0`, and
`Run Template`, with no trust prompt or refusal (`run1-log-excerpts.txt`).

### 2. The template ships five Liquid narratives

After run 1, `template/liquid` held 88 files, with `ActivityDefinition.liquid`, `Group.liquid`,
`Library.liquid`, `Measure.liquid` and `PlanDefinition.liquid`. Ignoring line endings, the IG's own
`templates/liquid` matches it except for one fragment (`logic-definition.html`) and nine fragments only
the template has (`run1-output-checks.txt`). So for this IG, run 1's output can't show which copy won;
run 2 adds a marker to find out.

### 3. An IG's `path-liquid` folder beats the template's Liquid

In run 2 the marker from the IG's `Measure.liquid` appears in 470 output pages (135 in the root, 335
under `en/`; the IG has 74 Measures), so the IG's `Measure.liquid`, loaded as `path-liquid`, was used in
place of the template's (`run2-output-checks.txt`). This matches the code: fhir2.base.template adds its
folders as `path-liquid-template`, which loads first.

### 4. `path-liquid` removes the two `path-liquid-ig` errors, and changes nothing else

Run 1 has the two errors on the IG resource for the undefined code `path-liquid-ig`
(`run1-qa-excerpts.txt`); run 2 has no QA line that mentions `path-liquid` (`run2-output-checks.txt`).
Run 2's error count is higher only because of the marker: it was placed inside the table that
`narrative-start.html` opens, which gives 67 "Elements of type tbody … cannot have the following
children: p" errors on `Measure.text.div`. Without them, run 2 has 1505 errors, run 1's 1507 less the
two.

### 5. Per-language includes

`input/includes/menu.xml` was copied, unchanged, to both `temp/pages/_includes/menu.xml` and
`temp/pages/_includes/en/menu.xml` (`run1-output-checks.txt`). The template's layouts include it from
the language folder, so the IG needed no change.

### 6. AI-friendly pages for Libraries only

fhir2.base.template's `Any` defaults name an `ai` page, but run 1 wrote `.ai.html` pages only for
Libraries: 74, all under `output/en/`, none in `output/` (`run1-output-checks.txt`). Why other types got
none was not traced.

### 7. Not about the template

- The IG's 21 root scripts are reported as committed scripts (`run1-qa-excerpts.txt`), as expected
  from 3.0.6.
- 95 CQL files failed ELM generation with "Unknown FHIRTypes code 'Any'" (`run1-output-checks.txt`),
  a known publisher issue already covered in `cql-loader.md`.
