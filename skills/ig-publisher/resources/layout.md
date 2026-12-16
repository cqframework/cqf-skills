# IG Folder Layout, by Layer

Baseline: IG Publisher 3.0.11, fhir2.base.template 1.1.1, cqf.fhir.template 2.2.0. Untagged statements hold at these versions only.
Sources: IGPUB-3.0.11, CORE-7.0.10, TOOLS-1.3.1, TPL-BASE2-1.1.1, TPL-CQF-2.2.0, SAMPLE-IG, EX-DQM-CMS-2025, VSCQL, PROBES-2026-12-03

The usual `input/...` layout is not built into the publisher. Three layers each set part of it:

1. **The publisher** finds `ig.ini`, runs SUSHI if there is FSH, and falls back to `resources/` and
   `pages/` only when nothing else sets a path.
2. **The template** adds most of the `input/...` folders as IG parameters when the IG is loaded.
   fhir2.base.template is the base of cqf.fhir.template 2.x
   [src: TPL-CQF-2.2.0 package/package.json#L8-L11], so every cqf IG on it gets these defaults.
   cqf.fhir.template 1.0.0 was built on fhir.base.template 1.0.0, which sets the same folders except
   where noted below.
3. **The IG** adds its own folders with `path-*` parameters in its ImplementationGuide resource.

`input/cql` belongs to layer 3: no layer sets a default for `path-binary`.

## Where each folder comes from

| Folder | Role | Set by | Evidence |
| --- | --- | --- | --- |
| `ig.ini` | Names the IG resource and the template | Publisher; its text must start with `[IG]` | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherIGLoader.java:304-323] |
| `fsh/` or `input/fsh/` | FSH source; if present, the publisher runs SUSHI first (unless `-no-sushi`; in watch mode, also not when only page content changed) | Publisher | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherIGLoader.java:190-200] [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherIGLoader.java:216-220] |
| `input/capabilities`, `input/examples`, `input/extensions`, `input/models`, `input/operations`, `input/profiles`, `input/resources`, `input/vocabulary`, `input/testing`, `input/history`, `fsh-generated/resources` | Resources to load (`path-resource`) | Template, added alongside the IG's own `path-resource` values | [src: TPL-BASE2-1.1.1 scripts/onLoad.xslt#L127-L209] |
| `input/maps` | Resources to load (`path-resource`) | Template, only if the IG sets no `path-resource` of its own | [src: TPL-BASE2-1.1.1 scripts/onLoad.xslt#L183-L188] |
| `input/pagecontent`, `input/intro-notes`, `input/pages` | Narrative pages, transformed into Jekyll includes | Template (`pre-process`) | [src: TPL-BASE2-1.1.1 config.json#L53-L84] |
| `input/includes`, `input/data`, `input/resourcedocs` | Jekyll includes and data | Template (`pre-process`) | [src: TPL-BASE2-1.1.1 config.json#L53-L84] |
| `input/includes/menu.xml` | The site's top menu, included on every page from the language folder (`{{ include.lang }}/menu.xml`). In the probe build the file was copied, unchanged, to both `_includes/` and `_includes/en/` | Template | [src: TPL-BASE2-1.1.1 includes/fragment-pagebegin.html#L109] [src: PROBES-2026-12-03 run1-output-checks.txt] |
| `input/assets`, `input/images` | Copied to the output untouched (`path-pages`). `input/assets` is new in fhir2.base.template | Template, added alongside | [src: TPL-BASE2-1.1.1 scripts/onLoad.xslt#L210-L223] |
| `input/liquid` | Liquid narrative templates (`path-liquid-template`), loaded after the template's own `template/liquid`, so it overrides it. A folder the IG gives as `path-liquid` overrides both. fhir.base.template 1.0.0 set these two folders as `path-liquid` instead (see [templates.md](templates.md#liquid-narrative-templates)) | Template, added alongside | [src: TPL-BASE2-1.1.1 scripts/onLoad.xslt#L224-L237] |
| `input/images-source` | PlantUML diagram sources the publisher renders to SVG includes (`path-image-source`), with `template/images-source`. New in fhir2.base.template | Template, added alongside | [src: TPL-BASE2-1.1.1 scripts/onLoad.xslt#L238-L252] [src: TOOLS-1.3.1 CodeSystem-ig-parameters.json#path-image-source] |
| `input/ignoreWarnings.txt` | Suppressed QA messages (`path-suppressed-warnings`) | Template, only if unset | [src: TPL-BASE2-1.1.1 scripts/onLoad.xslt#L277-L282] |
| `input-cache/txcache` | Terminology cache (`path-tx-cache`) | Template, only if unset | [src: TPL-BASE2-1.1.1 scripts/onLoad.xslt#L271-L276] |
| `temp/pages`, `temp/qa`, `output` | Jekyll work area, QA fragments, generated site (`path-temp`, `path-qa`, `path-output`). From 3.0.9 the Jekyll work area is emptied at the start of every build except Rapido, keeping `qa` and `diagrams` [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherIGLoader.java:1054-1065] | Template, only if unset | [src: TPL-BASE2-1.1.1 scripts/onLoad.xslt#L253-L270] |
| `input/cql` | CQL source and modelinfo (`path-binary`) | **The IG only.** No publisher or template default | See [cql-loader.md](cql-loader.md) |
| `input/tests` | Test cases | **Not a publisher parameter.** A CQF/MADIE convention read by other tools. `path-test` is unrelated: it adds files to the package's `/test` folder | [src: TOOLS-1.3.1 CodeSystem-ig-parameters.json#path-test] |

**Linking to the IG's root from a page.** From 3.0.7 page content can write `{{root-path}}package.tgz`
(or `full-ig.zip`, a comparison…): `root-path` is `../` in a page in a language folder and empty otherwise
[src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherGenerator.java:4209-4214].

**`package-list.json` and `publication-request.json`.** Many IGs keep a `package-list.json`, the IG's
version history, at the root, as the sample IG does [src: SAMPLE-IG package-list.json]. At 3.0.11 the
build doesn't read a local one: it fetches `package-list.json` from a dependency's or the IG's
*published* canonical URL, to resolve a dependency by version
[src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherIGLoader.java:2511-2535] and to compare against
previous versions [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/comparators/PreviousVersionComparator.java:178-184].
From 3.0.5 a dependency fetched that way can be at most 1 GB, and is refused if it is a template or
claims a trusted template's id [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherIGLoader.java:2537-2554].
The other source files that mention it (under `utils/` and `web/`) maintain published websites. The
root file the build does use is `publication-request.json`: outside publication mode it is added to the
package [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherGenerator.java:540-543], and
publication mode reads related-IG versions from it
[src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherIGLoader.java:2697-2707]. The publication
process itself (`-go-publish`) is not covered yet; see SKILL.md, Not Yet Covered.

*Added alongside* and *only if unset* come from the template's `setParameter`: a default marked
`supplement` is skipped only if the IG already has that exact value. Any other default is skipped if
the IG has any value for the code [src: TPL-BASE2-1.1.1 scripts/onLoad.xslt#L446-L480].

**Intro and notes for an artifact page.** For each artifact page, the publisher looks in the page
folders' `_includes` for `<page>-intro.xml`, else `<page>-intro.md`, and `<page>-notes.xml`, else
`<page>-notes.md`, where `<page>` is the page name without `.html`, for example
`StructureDefinition-mypatient` [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherGenerator.java:4487-4517].
The template's `pre-process` copies `input/pagecontent`, `input/intro-notes` and `input/pages` into
`_includes` [src: TPL-BASE2-1.1.1 config.json#L71-L84], and its layouts place the intro before the content
and the notes after it, under a "Notes:" heading in the page's language, both included from the
language folder [src: TPL-BASE2-1.1.1 includes/fragment-intro.html#L1-L15]
[src: TPL-BASE2-1.1.1 includes/fragment-notes.html#L1-L14]. The suffix is `-notes`, plural.

**Without a template default**, the publisher's own fallbacks apply: `resources/` and `pages/`
[src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherIGLoader.java:1096-1099], plus `temp/`,
`output/` and `txCache/` [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherIGLoader.java:431-442].
A listed folder that doesn't exist is dropped without an error
[src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherIGLoader.java:1115-1127]
[src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherBase.java:196-201].

**A `path-resource` value ending in `/*`** also loads every sub-folder
[src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherIGLoader.java:1741-1746]
[src: TOOLS-1.3.1 CodeSystem-ig-parameters.json#path-resource].

## Path values on each platform

The publisher joins each `path-*` value to the IG root with `Utilities.path`, which converts both
`\` and `/` to the build machine's separator
[src: CORE-7.0.10 org.hl7.fhir.utilities/…/PathBuilder.java:111-112]. The FHIR sample IG writes
`input\cql` [src: SAMPLE-IG input/myig.xml#L211-L212], and that works on every platform.

| Value in the IG resource | Built on macOS or Linux | Built on Windows |
| --- | --- | --- |
| `input/cql` | `<root>/input/cql` | `<root>\input\cql` |
| `input\cql` | `<root>/input/cql` | `<root>\input\cql` |
| `C:/work/cache` as `path-tx-cache` | `<root>/C:/work/cache` (inferred: not absolute on this OS) | ignored, with a QA error: outside the IG's folder (3.0.4 used `C:\work\cache`) |

`path-temp` and `path-output` must resolve inside the IG root, or the build stops; from 3.0.5 the test
follows symbolic links, so a link that leads outside the root fails it too
[src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherIGLoader.java:544-554]
[src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherIGLoader.java:2472-2477]. From 3.0.5
`path-tx-cache` must also be inside the IG's folder, because the publisher deletes files there: an
absolute path is still allowed if it is inside, but one outside is ignored, with an error in QA, and
the default cache is used [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherIGLoader.java:523-534]
[src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherIGLoader.java:2299-2309]. Whether a Windows drive
path is absolute depends on the build machine, so the last row is inferred from the code, not observed.

## Tools that assume the default layout

**The VS Code CQL extension** (VSCQL, vscode-cql 1.0.0) treats a
folder as an IG root if it has `ig.ini` or `input/cql`
[src: VSCQL src/model/igLayoutDetector.ts:56-61]. It then reads CQL from `<root>/input/cql`, tests
from `<root>/input/tests` and results from `<root>/input/tests/results`, all hard-coded
[src: VSCQL src/model/cqlProject.ts:230-232]. No file under `src/` reads `path-binary` or
`path-resource` (searched at v1.0.0). So the extension reads CQL from `input/cql` whatever the IG's
`path-binary` says. The `vscode-cql` skill covers the extension and its language server in detail.

## Example: one cqf measure IG

EX-DQM-CMS-2025 shows what one IG configures, not what is required:

- `path-binary` = `input/cql` [src: EX-DQM-CMS-2025 input/dqm-content-cms-2025.xml:177-178].
- Four `path-resource` values (`input/resources/library`, `…/measure`, `…/parameters`,
  `input/vocabulary/valueset`) [src: EX-DQM-CMS-2025 input/dqm-content-cms-2025.xml:161-174]. These are
  added to the template's eleven `added alongside` defaults; they don't replace them.
- `path-pages` = `input/pagecontent` [src: EX-DQM-CMS-2025 input/dqm-content-cms-2025.xml:157-158].
  The template already pre-processes that folder.
- `path-liquid-ig` = `templates/liquid` [src: EX-DQM-CMS-2025 input/dqm-content-cms-2025.xml:181-182].
  The publisher reads this code [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherIGLoader.java:541-543],
  but the tools CodeSystem doesn't define it (see [ig-parameters.md](ig-parameters.md)).
- `find-other-resources` [src: EX-DQM-CMS-2025 input/dqm-content-cms-2025.xml:152-153]. The tools
  CodeSystem doesn't define it, and no publisher Java file mentions it. For an R4 IG, the base
  template drops it [src: TPL-BASE2-1.1.1 scripts/onLoad.xslt#L108] [src: TPL-BASE2-1.1.1 scripts/onLoad.xslt#L115],
  so it has no effect.
