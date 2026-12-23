# Templates and Liquid

Baseline: IG Publisher 3.0.11 (org.hl7.fhir.core 7.0.10), cqf.fhir.template 2.2.0, fhir2.base.template 1.1.1. Untagged statements hold at these versions only.
Sources: IGPUB-3.0.11, CORE-7.0.10, TPL-CQF-2.2.0, TPL-BASE2-1.1.1, TPL-BASE-1.0.0, TOOLS-1.3.1, EX-DQM-CMS-2025, PROBES-2026-10-22, PROBES-2026-11-14, PROBES-2026-12-03, PROBES-2026-12-15

A template supplies an IG's page layouts, includes, styles and build scripts, and many of its default
parameters. Liquid templates are per-resource-type narrative templates. The base template ships some of
its own (fhir.base.template from 1.0.0, and fhir2.base.template), as well as any the IG supplies. How `ig.ini` names a template,
and how versions are resolved, is in [ig-ini-and-ig-resource.md](ig-ini-and-ig-resource.md#the-template-value).

## How a template chain is assembled

1. The publisher clears `<root>/template/` [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/TemplateManager.java:179-184].
2. It installs the named template. If that package's `package.json` names a `base`, it installs the base
   **first**, at the version listed in `dependencies`, recursively
   [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/TemplateManager.java:428-439].
3. Each package is unpacked into `template/` after its base
   [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/TemplateManager.java:443]. A file with the same name
   replaces the base's file. A file named `_append.<name>` is **appended** to the base's `<name>` instead
   [src: CORE-7.0.10 org.hl7.fhir.utilities/…/npm/NpmPackage.java:1755-1793].

**Scripts.** A template's `config.json` names an Ant script and its `onLoad`, `onGenerate` and, from
fhir.base.template 1.0.0, `onCheck` targets [src: TPL-BASE2-1.1.1 config.json#L2-L9]. `onCheck` runs
after generation, and its Ant target writes `onCheck-validation.json`, whose messages are added to QA
[src: TPL-BASE2-1.1.1 scripts/ant.xml#L209-L225] [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/templates/Template.java:785-792]
[src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherGenerator.java:5279].

**Which templates may run scripts** (changed in 3.0.5; the rules for template authors are in the
`trusted-ig-template` skill):

- **The trusted list** is in `TrustedTemplates.java`, with the GitHub repository each template is built
  from. It includes `fhir2.base.template` and `cqf.fhir.template`, built from `cqframework/cqf-ig-template`.
  **`fhir.base.template` is not on it from 3.0.6** ("no longer trusted: GG decision, 19-11-2026"), and
  3.0.9 dropped five more. 3.0.10 put two of them back (`hl7.be.fhir.template`, `ch.fhir.ig.template`),
  and 3.0.11 added `fhir.experimental.template`; `ihe.fhir.template`, `ans.fr.template` and
  `ans.cda.fr.template` are still off ("no claimants")
  [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/templates/TrustedTemplates.java:24-51].
- **Only a released version is trusted**: `n.n.n`, `#current`, or no version. `#dev`, a branch build
  (`current$branch`) or a labelled version such as `-cibuild` isn't, and on the ci-build its scripts don't
  run [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/TemplateManager.java:768-796].
- **On the ci-build**, a template that claims a trusted id must be built from that repository, and an IG
  can't use a trusted template's package id [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherIGLoader.java:1592-1625].
- **Locally, an untrusted template that runs scripts stops the build** (before 3.0.5 it just ran). That
  includes a template loaded from a folder or GitHub URL while you work on it. Run once with
  `-trust-template <id>` (the id as the IG names it, without a version) or `-trust-template all`; it is
  recorded in `trustedTemplates` in `fhir-settings.json`, so later runs don't ask. From 3.0.8 a template in
  a local folder is recorded by its absolute folder, not its name, so trust given by name before then is
  asked for again [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/TemplateManager.java:197-201]
  [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/TemplateManager.java:263-271]
  [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/TemplateManager.java:346-379]. A template outside the IG's folders also needs `"allow-template-overrides": true`
  in `fhir-settings.json` from 3.0.9 (see [ig-ini-and-ig-resource.md](ig-ini-and-ig-resource.md#the-template-value)).

**Accessibility routines** (new in IG Publisher 3.0.x after 3.0.1). Each template can list JavaScript
routine names under `accessibility-routines` in its `config.json`. The publisher writes calls to them
into `content/assets/js/accessible.js` in place of a marker line, and rejects a name that isn't a valid
JavaScript function name [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/TemplateManager.java:654-691].
fhir2.base.template 1.1.1 lists none.

## What each template in the cqf chain contributes

| Template | Contributes | Evidence |
| --- | --- | --- |
| fhir2.base.template 1.1.1 | `config.json` (scripts, template parameters, page types, formats, `pre-process`, `script-mappings`, per-type defaults), `scripts/onLoad.xslt` (the default IG parameters in [layout.md](layout.md)), `includes/`, `layouts/`, and 80 files in `liquid/`: Liquid narrative templates for ActivityDefinition, Group, Library, Measure and PlanDefinition, and the fragments they include | [src: TPL-BASE2-1.1.1 config.json] [src: TPL-BASE2-1.1.1 scripts/onLoad.xslt] [src: TPL-BASE2-1.1.1 liquid/Measure.liquid] |
| cqf.fhir.template 2.2.0 | Cosmetic only: `cqf.css` and images, and text appended to the header, footer and CSS includes. No `config.json`, scripts or Liquid. 2.0.0 differs from 1.0.0 in its CSS, in dropping `cql.js`, and in its base, which became fhir2.base.template 1.0.0. 2.1.0 and 2.2.0 change only that base: 1.1.0, then 1.1.1 | [src: TPL-CQF-2.2.0 includes/_append.fragment-header.html#L1-L3] [src: TPL-CQF-2.2.0 includes/_append.fragment-footer.html#L1-L2] [src: TPL-CQF-2.2.0 includes/_append.fragment-css.html#L1] [src: TPL-CQF-2.2.0 package/package.json#L8-L11] |

So for a cqf IG, **every parameter default, page rule and template Liquid comes from the base template**.
cqf.fhir.template 1.0.0 (2025-09-30) is built on fhir.base.template 1.0.0, which IG Publisher no longer
trusts from 3.0.6; 2.0.0 (package dated 2026-12-02) moves to fhir2.base.template, which it does. An IG
whose `ig.ini` names no version gets whichever version the package cache picks (see
[ig-ini-and-ig-resource.md](ig-ini-and-ig-resource.md#the-template-value)).

**What changed from fhir.base.template 1.0.0** to fhir2.base.template 1.0.0 that an IG can notice (by
comparing the two packages):

- **Liquid folders.** `template/liquid` and `input/liquid` are now `path-liquid-template`, not
  `path-liquid`, so an IG's own `path-liquid` folder overrides the template's Liquid (see
  [Liquid narrative templates](#liquid-narrative-templates)). The template adds a Group narrative and many
  more fragments.
- **New default folders**: `input/assets` (`path-pages`) and `input/images-source` and
  `template/images-source` (`path-image-source`, PlantUML diagrams) (see [layout.md](layout.md)).
- **New defaults**: `i18n-default-lang` = `en` unless the IG sets one; and if the IG sets `excludejson`,
  `excludettl` or `excludexml` to `true`, the matching `wantGen-*` parameters are set to `false` too (see
  [ig-parameters.md](ig-parameters.md)).
- **An extra "AI-Friendly View" page**, `<Type>-<id>.ai.html` from `layout-ai.html`, set in the `Any`
  defaults [src: TPL-BASE2-1.1.1 config.json#L40-L44] [src: TPL-BASE2-1.1.1 config.json#L99-L110]. In the
  probe build only Libraries got one: 74 pages, all under `output/en/`
  [src: PROBES-2026-12-03 run1-output-checks.txt]. Why the other types didn't is not traced.
- **Per-language includes.** `config.json` sets `multilanguage-format`
  [src: TPL-BASE2-1.1.1 config.json#L4], which the publisher reads into its new multi-language template
  format [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherIGLoader.java:1227], and the layouts
  include the menu, intros and notes from a language folder (`{{include.lang}}/menu.xml`)
  [src: TPL-BASE2-1.1.1 includes/fragment-pagebegin.html#L109].

**What changed from fhir2.base.template 1.0.0 to 1.1.1** (cqf.fhir.template 2.0.0 to 2.2.0), from the
template's change log and by comparing the two packages:

- **IG Publisher 3.0.10 or later is required.** Pages load the publisher's `fhir-publisher-scripts.js`,
  and the artifact descriptions, the AI-friendly view and the language redirect use data older
  publishers don't produce [src: TPL-BASE2-1.1.1 CHANGELOG.md#L20-L22].
- **No `_config.yml` and no `config` folder.** The publisher gives Jekyll its own configuration (see
  [running.md](running.md#active-content-in-pages)) [src: TPL-BASE2-1.1.1 CHANGELOG.md#L31], so the
  template no longer adds `template/config` as a `path-pages` folder, as 1.0.0 did.
- **No inline scripts or event handlers in the pages,** which start with a content security policy on the
  ci-build [src: TPL-BASE2-1.1.1 CHANGELOG.md#L32]. An IG's own pages are held to the same rules.
- **Artifact titles and descriptions.** A title is a link only to a page in the IG; descriptions come
  from the HTML the publisher renders [src: TPL-BASE2-1.1.1 CHANGELOG.md#L9]
  [src: TPL-BASE2-1.1.1 CHANGELOG.md#L16].
- **The `liquid/` folder has 80 files, not 88.** Nine unused fragments (copies and old Measure
  metadata and population-criteria fragments) are gone and `default-markdown.html` is new. The five
  narrative templates are unchanged in name. A 3.0.11 build with cqf.fhir.template 2.2.0 loaded the
  chain without a trust prompt and had these 80 files in `template/liquid`
  [src: PROBES-2026-12-15 RESULTS.md] [src: PROBES-2026-12-15 run1-output-checks.txt].

## fhir2.base.template's config.json

| Key | What it controls | Evidence |
| --- | --- | --- |
| `template-parameters` | Parameter codes passed to the template instead of being reported as unknown: `copyrightyear`, `excludelogbinaryformat`, `excludejson`, `excludemap`, `excludettl`, `excludexml`, `fmm-definition`, `globals-in-artifacts`, `releaselabel`, `shownav` and, new in fhir2.base.template, `term-params-in-artifacts`, `toggle-changes` and `old-artifacts`. If a template lists none, a short built-in list applies | [src: TPL-BASE2-1.1.1 config.json#L10] [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/templates/Template.java:799-801] |
| `extraTemplates` | Extra pages per artifact: mappings, testing, examples, format, profile history, change history and, new, the AI-friendly view | [src: TPL-BASE2-1.1.1 config.json#L12-L45] |
| `formats` | Order of the format pages (`xml`, `json`, `ttl`) | [src: TPL-BASE2-1.1.1 config.json#L46-L51] |
| `pre-process` | Folders copied into Jekyll's `_includes` and `_data` (see [layout.md](layout.md)) | [src: TPL-BASE2-1.1.1 config.json#L53-L84] |
| `script-mappings` | Media types `text/x-gherkin`, `text/markdown` and `text/graphql` mapped to script names | [src: TPL-BASE2-1.1.1 config.json#L86-L90] |
| `defaults` | Per resource type: the layout for each page, and each page's file name. "Anything not mentioned defaults to true" | [src: TPL-BASE2-1.1.1 config.json#L91-L110] |

For example, a Library or a Measure gets `layout-canonical.html` as its main page, named
`{{[type]}}-{{[id]}}.html` (for example `Library-AdultOutpatientEncounters.html`), plus format, testing and
change-history pages [src: TPL-BASE2-1.1.1 config.json#L322-L341].

## Liquid narrative templates

A Liquid template replaces the publisher's built-in narrative for every resource of one type: if one
exists for the type, the renderer factory returns a Liquid renderer instead
[src: CORE-7.0.10 org.hl7.fhir.services/…/renderers/RendererFactory.java:48-52]
[src: CORE-7.0.10 org.hl7.fhir.services/…/renderers/RendererFactory.java:108-112].

**Naming.** In each Liquid folder, `<Type>.liquid` is stored under the resource type, lowercased: the file
name up to its first `.`. Files ending `.html` are stored under their full name, as include fragments.
Sub-folders are not read [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/IGPublisherLiquidTemplateServices.java:44-58].
The template for a resource is looked up by `fhirType()`, lowercased
[src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/IGPublisherLiquidTemplateServices.java:60-64].

**Three parameters, loaded in a fixed order.** A later load of the same name **replaces** an earlier one
(a map `put`), so the last folder loaded wins:

| Order | Parameter | Defined in the tools CodeSystem? | Evidence |
| --- | --- | --- | --- |
| 1 | `path-liquid-template` | yes: "provided by the template" | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherIGLoader.java:538-540] [src: TOOLS-1.3.1 CodeSystem-ig-parameters.json#path-liquid-template] |
| 2 | `path-liquid` | yes | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherIGLoader.java:535-537] [src: TOOLS-1.3.1 CodeSystem-ig-parameters.json#path-liquid] |
| 3 | `path-liquid-ig` | **no** | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherIGLoader.java:541-543] |

Within one parameter, folders load in parameter order [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherIGLoader.java:1085-1093].
fhir2.base.template adds `template/liquid` and then `input/liquid` as `path-liquid-template`, both *added
alongside* the IG's own values [src: TPL-BASE2-1.1.1 scripts/onLoad.xslt#L224-L237]. The template's
defaults are written after the IG's parameters [src: TPL-BASE2-1.1.1 scripts/onLoad.xslt#L93-L106]. So,
by the code:

- **The template's own Liquid applies to every IG on it.** An IG with no Liquid of its own gets the
  template's ActivityDefinition, Group, Library, Measure and PlanDefinition narratives in place of the
  publisher's built-in ones.
- **`input/liquid` wins over `template/liquid`**, because the template adds it last.
- **A folder the IG gives as `path-liquid` wins over both**, because `path-liquid` loads after
  `path-liquid-template`.
- **`path-liquid-ig` wins over all of them.**

This is what the CodeSystem says: "any liquid templates found in path-liquid override ones found in
path-liquid-template" [src: TOOLS-1.3.1 CodeSystem-ig-parameters.json#path-liquid-template].

**On fhir.base.template 1.0.0 (cqf.fhir.template 1.0.0) it was different.** That template added both
folders as `path-liquid` [src: TPL-BASE-1.0.0 scripts/onLoad.xslt#L224-L237], after the IG's own values,
so an IG folder given as `path-liquid` **lost** to `template/liquid` for the four types it shipped
(ActivityDefinition, Library, Measure, PlanDefinition). Only `input/liquid` or the undefined
`path-liquid-ig` overrode it. fhir.base.template 0.8.1 shipped no Liquid.

### Example: one cqf measure IG

EX-DQM-CMS-2025 puts five Liquid templates in `templates/liquid`, `ActivityDefinition`, `Group`, `Library`,
`Measure` and `PlanDefinition`, with 74 `.html` fragments alongside (79 files tracked at 46b11c3), and
loads them with `path-liquid-ig` [src: EX-DQM-CMS-2025 input/dqm-content-cms-2025.xml:181-182]. Its
`ignoreWarnings.txt` explains that this is "a temporary workaround for getting the IG to make use of
liquid templates in the IG when the fhir template includes liquid templates for the same resources"
[src: EX-DQM-CMS-2025 input/ignoreWarnings.txt:3].

That IG pins `cqf.fhir.template#0.7.1`, and with it fhir.base.template 0.8.1, which ships no Liquid. A
3.0.1 build found no `.liquid` file in the template chain, so the workaround had nothing to override
[src: PROBES-2026-10-22 run3-liquid-search.txt]. With 1.0.0 it does: four of the IG's five types are
also in the template's `liquid/` folder. A 3.0.4 build of the same IG with the template set to `#1.0.0` had
`ActivityDefinition.liquid`, `Library.liquid`, `Measure.liquid` and `PlanDefinition.liquid` in
`template/liquid` [src: PROBES-2026-11-14 run1-template-liquid.txt], so with 1.0.0 the workaround is needed.
With 2.0.0 all five types are in the template's `liquid/` folder
[src: PROBES-2026-12-03 run1-output-checks.txt], but the workaround is no longer needed (below).

**What `path-liquid-ig` costs.** It is not in the tools CodeSystem, so in an R4 IG, where the template
rewrites it into the `ig-parameter` extension, the validator reports two errors on the IG resource
[src: PROBES-2026-10-22 qa-excerpts.txt] [src: PROBES-2026-11-14 qa-excerpts.txt], and they can't be suppressed (see
[running.md](running.md#ignorewarningstxt)). With fhir.base.template 1.0.0, the only defined
alternative that still overrides the template's Liquid is to put the files in `input/liquid`, which the
template loads last among the `path-liquid` folders. Listing the folder as `path-liquid` would not:
`template/liquid` is added after it (by the load order above; not observed).

**With cqf.fhir.template 2.x, use `path-liquid`.** A 3.0.9 build of the same IG with `path-liquid-ig`
changed to `path-liquid` (same folder), and a marker line added to the IG's `Measure.liquid`, showed the
marker on the Measure pages, so the IG's narrative won. The two `path-liquid-ig` errors were gone, and
nothing else changed apart from errors caused by the marker itself
[src: PROBES-2026-12-03 RESULTS.md] [src: PROBES-2026-12-03 run2-output-checks.txt]. That run wasn't repeated on 3.0.11
with 2.2.0; fhir2.base.template 1.1.1 still adds its folder as `path-liquid-template`
[src: TPL-BASE2-1.1.1 scripts/onLoad.xslt#L224-L237].
