# Sources

Registry of every source the skill's resource files cite. Cite a claim inline as
`[src: ID locator]`. The locator form depends on how the source is held:

- **Git-backed** (no local copy): `path:line[-line]` at the pinned ref, for example
  `[src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherIGLoader.java:209]`. A `…` elides the
  middle of a path; the rest must match one file.
- **Local copy** (maintainers' copy of a published file): a file under the local copy folder, with an optional `#Lnn[-Lmm]` line anchor, for
  example `[src: TPL-BASE2-1.1.1 scripts/onLoad.xslt#L287]`.
- **The IG parameters CodeSystem**: `CodeSystem-ig-parameters.json#<code>`, for example
  `[src: TOOLS-1.3.1 CodeSystem-ig-parameters.json#path-binary]`.

| ID | Kind | Status | Version | Pinned locator | Published URL | Local copy | Retrieved |
| --- | --- | --- | --- | --- | --- | --- | --- |
| TOOLS-1.3.1 | package | informative | hl7.fhir.uv.tools 1.3.1, FHIR Tooling IG Release 1.3 (Informative), generated 2026-12-01; the latest on 2026-12-03. It adds the IG parameters `instance-hyperlinks` and `path-image-source` to 1.3.0 | hl7.fhir.uv.tools#1.3.1 | <https://hl7.org/fhir/tools/en/> | `resources/sources/tools-1.3.1/` | 2026-12-03 |
| TOOLS-PAGES-1.3.1 | guide | informative | The tools IG's narrative pages (`input/pagecontent/`) at the inferred 1.3.1 build commit | FHIR/fhir-tools-ig@dc094ca8b6f970489b597c654af2a1168b0aa026 | <https://hl7.org/fhir/tools/en/> | `resources/sources/tools-pages-1.3.1/` | 2026-12-03 |
| IGPUB-3.0.11 | implementation-source | n/a | IG Publisher 3.0.11, released 2026-12-09, commit faaea65c | HL7/fhir-ig-publisher@3.0.11 | <https://github.com/HL7/fhir-ig-publisher/tree/3.0.11> | none (git show 3.0.11:PATH; the fetch script caches a clone) | 2026-12-15 |
| IGPUB-DOCS-3.0.11 | guide | informative | the repository's markdown documentation at 3.0.11 | HL7/fhir-ig-publisher@3.0.11 | <https://github.com/HL7/fhir-ig-publisher/blob/3.0.11/documentation.md> | `resources/sources/igpub-docs-3.0.11/` | 2026-12-15 |
| CORE-7.0.10 | implementation-source | n/a | org.hl7.fhir.core 7.0.10, the core library IG Publisher 3.0.11 builds against, commit a483447c | hapifhir/org.hl7.fhir.core@7.0.10 | <https://github.com/hapifhir/org.hl7.fhir.core/tree/7.0.10> | none (git show 7.0.10:PATH; the fetch script caches a clone) | 2026-12-15 |
| TPL-CQF-2.2.0 | package | n/a | cqf.fhir.template 2.2.0 (package dated 2026-12-10), base fhir2.base.template 1.1.1. Differs from 2.0.0 only in its base's version | cqf.fhir.template#2.2.0 | <https://packages.fhir.org/cqf.fhir.template/2.2.0> | `resources/sources/tpl-cqf-2.2.0/` | 2026-12-15 |
| TPL-BASE2-1.1.1 | package | n/a | fhir2.base.template 1.1.1 (package dated 2026-12-10), the successor to fhir.base.template, which IG Publisher no longer trusts from 3.0.6; needs IG Publisher 3.0.10 or later; source HL7/ig-template-base2 | fhir2.base.template#1.1.1 | <https://packages.fhir.org/fhir2.base.template/1.1.1> | `resources/sources/tpl-base2-1.1.1/` | 2026-12-15 |
| TPL-BASE-1.0.0 | package | n/a | fhir.base.template 1.0.0 (2025-09-30), the base of cqf.fhir.template 1.0.0. Superseded: cited only to say how fhir2.base.template differs, for IGs still on cqf.fhir.template 1.0.0 | fhir.base.template#1.0.0 | <https://packages.fhir.org/fhir.base.template/1.0.0> | `resources/sources/tpl-base-1.0.0/` | 2026-11-14 |
| SAMPLE-IG | convention | n/a | FHIR/sample-ig commit 74c54cd (2026-11-01) | FHIR/sample-ig@74c54cd5ffdf02b4ac96b32fb45ef1929bfc4963 | <https://github.com/FHIR/sample-ig> | `resources/sources/sample-ig/` | 2026-11-14 |
| VSCQL | implementation-source | n/a | vscode-cql 1.0.0, released 2026-11-09, commit 855eac7b5f21c788d0e0e856d741cadc35e6bda9 | cqframework/vscode-cql@v1.0.0 | <https://github.com/cqframework/vscode-cql> | none (local checkout; see scripts/lint_skill_igpub.py) | 2026-11-14 |
| EX-DQM-CMS-2025 | convention | n/a | dqm-content-cms-2025 commit 46b11c3 on branch consolidated-parity-fixes; publisher version used is unknown | raleigh-g-thompson/dqm-content-cms-2025@46b11c350448dca2974e144d49726512f70f88b2 | none | none (local checkout; see scripts/lint_skill_igpub.py) | 2026-10-22 |
| PROBES-2026-10-22 | observed-behavior | n/a | IG Publisher 3.0.1 jar (sha256 2862e545…7ecc) run on a copy of EX-DQM-CMS-2025 at 46b11c3, tx.fhir.org | `resources/probes/2026-10-22/` | none | `resources/probes/2026-10-22/` | 2026-10-22 |
| PROBES-2026-11-14 | observed-behavior | n/a | IG Publisher 3.0.4 jar (sha256 361b8aa8…e059) run on a copy of EX-DQM-CMS-2025 at 46b11c3 with its template set to `cqf.fhir.template#1.0.0`, tx.fhir.org | `resources/probes/2026-11-14/` | none | `resources/probes/2026-11-14/` | 2026-11-14 |
| PROBES-2026-12-15 | observed-behavior | n/a | IG Publisher 3.0.11 jar (sha256 7aa946c1…131b) run on a copy of EX-DQM-CMS-2025 at 46b11c3 with its template set to `cqf.fhir.template#2.2.0`, tx.fhir.org | `resources/probes/2026-12-15/` | none | `resources/probes/2026-12-15/` | 2026-12-15 |
| PROBES-2026-12-03 | observed-behavior | n/a | IG Publisher 3.0.9 jar (sha256 4f111b07…abb0) run on a copy of EX-DQM-CMS-2025 at 46b11c3 with its template set to `cqf.fhir.template#2.0.0`, tx.fhir.org; run 2 switches `path-liquid-ig` to `path-liquid` | `resources/probes/2026-12-03/` | none | `resources/probes/2026-12-03/` | 2026-12-03 |

## Looking up a citation at another version

No local copy is needed to check a claim. Every pinned source is published online, and a citation
names the exact file and lines, so the same place can be read at the pinned version or at the
version an IG was actually built with:

| Source | URL for a citation at version `<v>` |
| --- | --- |
| IGPUB, IGPUB-DOCS | `https://github.com/HL7/fhir-ig-publisher/blob/<v>/<path>#L<a>-L<b>` (tags are the version numbers) |
| CORE | `https://github.com/hapifhir/org.hl7.fhir.core/blob/<v>/<path>#L<a>-L<b>`. The core version a publisher release builds against is `core_version` in that release's root `pom.xml` |
| TPL-CQF, TPL-BASE2, TPL-BASE, TOOLS | `https://packages.fhir.org/<package>/<v>` (a `.tgz`); template files sit at the tarball root, the tools IG's resources under `package/` |
| TOOLS-PAGES, SAMPLE-IG | `https://github.com/FHIR/fhir-tools-ig/blob/<commit>/input/pagecontent/<file>`, `https://github.com/FHIR/sample-ig/blob/<commit>/<path>` |

Line numbers move between releases, so at another version, find the cited code by its content near
the cited lines rather than trusting the numbers. The CQL translator version a publisher release uses
is `info_cqframework_version` in its `org.hl7.fhir.publisher.core/pom.xml`.

**Cited files.** A `…` in a git locator elides the middle of the path. The full paths, which the
URLs need:

| Source | Path |
| --- | --- |
| CORE | `org.hl7.fhir.convertors/src/main/java/org/hl7/fhir/convertors/conv40_50/resources40_50/ImplementationGuide40_50.java` |
| CORE | `org.hl7.fhir.utilities/src/main/java/org/hl7/fhir/utilities/PathBuilder.java` |
| CORE | `org.hl7.fhir.r5/src/main/java/org/hl7/fhir/r5/model/Enumerations.java` |
| CORE | `org.hl7.fhir.utilities/src/main/java/org/hl7/fhir/utilities/npm/NpmPackage.java` |
| CORE | `org.hl7.fhir.services/src/main/java/org/hl7/fhir/services/renderers/RendererFactory.java` |
| CORE | `org.hl7.fhir.utilities/src/main/java/org/hl7/fhir/utilities/settings/FhirSettings.java` |
| CORE | `org.hl7.fhir.utilities/src/main/java/org/hl7/fhir/utilities/settings/FhirSettingsPOJO.java` |
| IGPUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/publisher/CliParams.java` |
| IGPUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/publisher/CqlSubSystem.java` |
| IGPUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/publisher/FSHRunner.java` |
| IGPUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/publisher/IGPublisherLiquidTemplateServices.java` |
| IGPUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/publisher/Publisher.java` |
| IGPUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/publisher/PublisherBase.java` |
| IGPUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/publisher/PublisherFields.java` |
| IGPUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/publisher/PublisherGenerator.java` |
| IGPUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/publisher/PublisherIGLoader.java` |
| IGPUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/publisher/PublisherProcessor.java` |
| IGPUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/publisher/R4ToR4BAnalyser.java` |
| IGPUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/publisher/SuppressedMessageInformation.java` |
| IGPUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/templates/TemplateManager.java` |
| IGPUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/publisher/CommittedScriptPermission.java` |
| IGPUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/renderers/ExperimentalContentRenderer.java` |
| CORE | `org.hl7.fhir.utilities/src/main/java/org/hl7/fhir/utilities/FileUtilities.java` |
| IGPUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/templates/TrustedTemplates.java` |
| IGPUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/publisher/PublisherUtils.java` |
| IGPUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/publisher/ExternalLinkPermission.java` |
| IGPUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/publisher/comparators/PreviousVersionComparator.java` |
| IGPUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/publisher/loaders/AdjunctFileLoader.java` |
| IGPUB | `org.hl7.fhir.publisher.core/pom.xml` |
| IGPUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/renderers/ValidationPresenter.java` |
| IGPUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/templates/Template.java` |
| IGPUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/web/PublicationProcess.java` |
| IGPUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/web/WebSourceProvider.java` |
| IGPUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/web/PublishBoxStatementGenerator.java` |
| IGPUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/publisher/HTMLInspector.java` |
| IGPUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/publisher/PageScriptPolicy.java` |
| IGPUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/publisher/OutputFileSecurity.java` |
| IGPUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/publisher/TrustedScripts.java` |
| IGPUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/publisher/SpecialCodeSystemsAccess.java` |
| CORE | `org.hl7.fhir.r5/src/main/java/org/hl7/fhir/r5/fhirpath/FHIRPathEngine.java` |

## Notes

- **Local copies are for maintenance.** The skill doesn't need them to answer a question (see above).
  The linter and the generator for `ig-parameters.md` do.
- **Rebuild.** `scripts/fetch-sources.sh` rebuilds every local copy from these locators, unmodified,
  and caches shallow clones of IGPUB-3.0.11 and CORE-7.0.10 under `~/.cache/ig-publisher-skill/` (or `$IGPUB_SKILL_CACHE`). Nothing under `resources/sources/` except its README is committed.
  Binary assets (images, jars, package indexes) are not copied. See
  [sources/README.md](sources/README.md).
- **What each kind is evidence of.** TOOLS-1.3.1 says what a parameter or extension is *meant* to do.
  IGPUB-3.0.11 and CORE-7.0.10 show what the publisher *does* at that version: evidence of behaviour, not
  of intent. TPL-CQF-2.2.0 and TPL-BASE2-1.1.1 show what a template *adds or removes*. SAMPLE-IG and
  EX-DQM-CMS-2025 show what one IG *configures*, never what is required.
- **IGPUB-DOCS-3.0.11 is stale.** Its `documentation.md` lists command-line parameters that don't
  match `Publisher.java` at the same tag. Prefer IGPUB-3.0.11 for behaviour.
- **EX-DQM-CMS-2025's publisher version can't be determined.** The checkout has no `out/qa.*` and no
  `input-cache/publisher.jar`, and its `_updatePublisher.sh` downloads `releases/latest`, so each
  build uses whichever release was current when the script last ran.
- **TOOLS-PAGES-1.3.1's commit is inferred, not stated.** The 1.3.1 package names no source commit.
  dc094ca is the one used because it is the last commit before the package was built (2026-12-01 11:47;
  dc094ca is 11:06 that day, "qa clean up + publication request"), and its
  `input/resources/codesystem-ig-parameters.xml` gives exactly the package's 139 codes with identical
  definitions. The repository has no release tags. (For 1.3.0 the same check picked 360be18.)
- **Not used as sources.** The Confluence "IG Publisher Documentation" pages
  (<https://confluence.hl7.org/display/FHIR/IG+Publisher+Documentation>) can't be pinned, and
  `confluence.hl7.org` returns a human-verification page to scripted requests. build.fhir.org HTML is
  a moving CI build. Both are pointers only, never cited.
- **Re-pinned 2026-11-14.** The skill was written against IG Publisher 3.0.1, org.hl7.fhir.core 7.0.2,
  cqf.fhir.template 0.7.1 and fhir.base.template 0.8.1. Every line citation was moved to the new pins by
  finding the cited text again; 423 of 455 were unchanged, and the rest were checked by hand. The
  3.0.1 to 3.0.4 and 0.8.1 to 1.0.0 differences that change a claim are noted where they apply.
  PROBES-2026-10-22 records 3.0.1 behaviour and is cited only as that.
- **Re-pinned 2026-11-24** to IG Publisher 3.0.5 (core library and CQL translator unchanged). Of 258
  line citations, 243 had the same text at 3.0.5 (157 at new line numbers); the other 15 were re-read and
  rewritten where 3.0.5 changed the behaviour (template trust, folder and cache checks, the Jekyll timeout
  on the ci-build, new flags). No probe build was run on 3.0.5: what it changed is read from source.
- **Re-pinned 2026-12-03** to IG Publisher 3.0.9, org.hl7.fhir.core 7.0.9 and hl7.fhir.uv.tools 1.3.1 (the
  CQL translator is still 4.9.0). Of 289 line citations of the publisher, its docs, core and the tools pages,
  246 had the same text (most at new line numbers); 21 more were the same code once the new file-access
  calls (`ManagedFileAccess`) are allowed for, and the other 22 were re-read and rewritten where the
  behaviour changed (template overrides and local trust, the trusted list, external links, publication,
  committed scripts). The CQL loader only changed how it opens files. No probe build was run on 3.0.9.
- **Templates re-pinned 2026-12-03** from cqf.fhir.template 1.0.0 (on fhir.base.template 1.0.0) to 2.0.0
  (on fhir2.base.template 1.0.0). Of 36 template citations, 9 had the same text and 14 the same text at
  new lines; the rest were re-read. TPL-BASE-1.0.0 stays registered, cited only to say what changed.
  PROBES-2026-12-03 built one IG on 3.0.9 with the new template.
- **Re-pinned 2026-12-15** to IG Publisher 3.0.11, org.hl7.fhir.core 7.0.10 and cqf.fhir.template 2.2.0
  on fhir2.base.template 1.1.1 (hl7.fhir.uv.tools and the CQL translator unchanged). Of 344 citations
  of the publisher, core, its docs and the templates, 329 had the same text (184 at new line numbers);
  the other 15 were re-read and rewritten where the behaviour changed (the language check, the
  suppressed-message rewrite, publication, the trusted list, the template's base). What 3.0.10 and
  3.0.11 check in an IG's pages is new, read from source; PROBES-2026-12-15 built one IG on 3.0.11 with
  the new template and recorded what those checks report on it.
