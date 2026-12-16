# Probe 2026-12-15: IG Publisher 3.0.11 on EX-DQM-CMS-2025, with cqf.fhir.template 2.2.0

This probe records what one publisher build did on a copy of one IG, with its template set to
cqf.fhir.template 2.2.0 (base fhir2.base.template 1.1.1). It checks the re-pin to 3.0.11, and what
3.0.10's checks for active content report on an IG that has never been built with them. It is
evidence of behaviour at these versions and in this environment, not of what the publisher or
template is meant to do. The skill cites it as PROBES-2026-12-15. It compares its results with
PROBES-2026-12-03, run 1, which used the same IG and command on 3.0.9 with cqf.fhir.template 2.0.0.

## Environment

| Item | Value |
| --- | --- |
| Publisher | `publisher.jar` from `https://github.com/HL7/fhir-ig-publisher/releases/download/3.0.11/publisher.jar`. It reports "FHIR IG Publisher Version 3.0.11 (Git# faaea65c941a)" (`run1-log-excerpts.txt`) |
| Jar sha256 | `7aa946c1f0d8c6fd46d7c3ce6b3fdde467f75030334c9191c11d5c4217b1131b` (244,755,093 bytes) |
| Java | OpenJDK 21.0.13.1, Windows 11 amd64 |
| Terminology server | `https://tx.fhir.org`, with the ecosystem `https://ecosystem.hl7.org/tx-reg` |
| IG | A copy of dqm-content-cms-2025 at 46b11c35 (the same commit as the earlier probes). It has no `.git`, `bundles/`, `out/`, `temp/`, `output/`, `template/` or `fsh-generated/`. `input-cache/txcache` was copied |
| Template | **Changed**: the copy's `ig.ini` was edited from `cqf.fhir.template#0.7.1` to `cqf.fhir.template#2.2.0` (`run-template.diff`). The edit also changed the file's line endings from CRLF to LF |
| Package cache | A new, empty folder, via `-package-cache-folder` |

## Command

`<probe>` is the scratch folder:

```sh
java -Djava.io.tmpdir=<probe>/tmp -jar <probe>/jar/publisher.jar -ig <probe>/ig -no-errors -package-cache-folder <probe>/pkgcache
```

## Runs

| Run | Change | Result |
| --- | --- | --- |
| 1 | The template change above | Completed in 32 min 51 s, most of it spent downloading packages. err = 1510, warn = 2555, info = 248 (3.0.9: 1507, 1503, 248). Exit 1 (`-no-errors`) |

## Findings

### 1. The template chain loads and runs, and Jekyll gets the publisher's configuration

The log shows `Load Template from cqf.fhir.template#2.2.0`, then `fhir2.base.template#1.1.1`, then
`Run Template`, with no trust prompt or refusal. Jekyll ran with `--config` pointing at a file in the
temp folder that the publisher wrote, and it finished (`run1-log-excerpts.txt`). Neither the IG nor
the template has a `_config.yml`, so no `IG_JEKYLL_CONFIG` or `TEMPLATE_JEKYLL_CONFIG` message
appears. `template/liquid` holds 80 files, including the same five `.liquid` narratives as before
(`run1-output-checks.txt`).

### 2. The IG's own script: 1052 warnings, one per content page

All 1052 new warnings have the same cause (`run1-qa-excerpts.txt`): "The script 'cql.js' did not come
from a trusted template or the IG publisher: an IG can't provide its own scripts (this is not allowed
on the HL7 ci-build)". The IG overrides the template's header with its own
`input/includes/fragment-header.html`. That header loads `cql.js`, which the IG ships in
`input/images/` (`run1-output-checks.txt`).

- The warnings are on the 1053 pages under `output/en/`. The root pages are language redirects and
  don't load the script.
- They are warnings, not errors, because the IG's canonical (`https://madie.cms.gov`) isn't under
  `hl7.org/fhir`.
- On the ci-build, or in a build for publication, each would be fatal and the build would stop.

So this IG must drop `cql.js` from its header before it can build on the ci-build at 3.0.10 or later.
cqf.fhir.template 2.0.0 already dropped its own `cql.js`.

### 3. Three descriptions with raw HTML are new errors

The three new errors are "The description contains raw html, which isn't allowed". They are on
`Measure.group[0].population[n].description` in `CMS832FHIRHHAKI.json` and `CMS871FHIRHHHyper.json`
(`run1-qa-excerpts.txt`). That accounts for the whole rise from 1507 errors to 1510. On the ci-build
they would stop the build.

### 4. No content security policy in a local build

No page under `output/en/` has a `Content-Security-Policy` meta element, and there is no message about
one (`run1-output-checks.txt`). This matches the code, which requires the policy only on the ci-build
and in builds for publication.

### 5. `ignoreWarnings.txt` is rewritten when it is loaded

The log says "Updated suppressed messages in …ignoreWarnings.txt to match changed validator message
wording" (`run1-log-excerpts.txt`). The file now differs from the commit in two lines: "was not found
in the value set" became "is not in the value set" (`run1-output-checks.txt`). A developer's working
tree would show this as a change after the first 3.0.10+ build.

`suppressed-warnings` (1288) and `suppressed-hints` (6453) are the same as on 3.0.9. `qa.compare.txt`
now counts warnings with the suppressed ones included: its warn = 3843 is `qa.json`'s 2555 plus 1288
(`run1-output-checks.txt`).

### 6. Not changed

- The two `path-liquid-ig` errors on the IG resource are still there (`run1-qa-excerpts.txt`).
- The IG's 21 root scripts are still reported as committed scripts (`run1-qa-excerpts.txt`).
- 95 CQL files still fail ELM generation with "Unknown FHIRTypes code 'Any'"
  (`run1-output-checks.txt`). The publisher still uses translator 4.9.0.
- No QA message mentions FHIRPath (`run1-output-checks.txt`), so the change to case-sensitive type
  names didn't affect this IG.
