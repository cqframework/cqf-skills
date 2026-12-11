# How the IG Publisher Decides What a Template May Run

Baseline: IG Publisher 3.0.9, Ant 1.10.18, org.hl7.fhir.core 7.0.9 (with Saxon-HE 13.0).
Sources: PUB-3.0.9, CORE-7.0.9, BASE2-1.0.0, PROBES-2026-11-17, PROBES-2026-11-24

What the publisher itself checks, and what it gives a template's scripts. 3.0.5 enforces much more than
3.0.4 did, and 3.0.6 to 3.0.9 changed the trusted list and local template development (see
[Changed since 3.0.4](#changed-since-304)). Everything else in [rules.md](rules.md) is the
template author's job: the rules describe what a trusted template must not do, whatever the publisher
catches.

## The template chain

A template names its base in `package.json` (`base`, which must also be a dependency). The publisher
installs the base first and then unpacks each child over it into `<IG root>/template/`, so a child's
file replaces the base's file at the same path
[src: PUB-3.0.9 …/templates/TemplateManager.java:427-442]. The `config.json` files are merged, base
first: a child's object properties merge, its primitive values replace the base's, and its **arrays
are appended** to the base's [src: PUB-3.0.9 …/templates/TemplateManager.java:462-470]
[src: PUB-3.0.9 …/templates/TemplateManager.java:680-699].

## Active content

The publisher looks at each template in the chain on its own. A template has *active content* when
[src: PUB-3.0.9 …/templates/TemplateManager.java:487-608]:

| Trigger | Lines |
| --- | --- |
| its `config.json` has `script` or `targets` | `TemplateManager.java:492-494` |
| its `config.json` has a `pre-process` entry with a `transform` (new in 3.0.5) | `TemplateManager.java:496-502` |
| it ships a file whose unpacked path is outside the template folder (new in 3.0.5) | `TemplateManager.java:532-535` |
| it ships **any** file under `scripts/`, whatever its extension (new in 3.0.5) | `TemplateManager.java:567-572` |
| it ships a file at the path of an ant file an earlier template registered (in `script` or `otherScripts`) | `TemplateManager.java:573-577` |
| it ships a file whose extension isn't on the harmless list. From 3.0.9 a pre-compressed copy (`x.js.gz`, `x.css.br`) is judged by the extension before `.gz` or `.br` | `TemplateManager.java:578-590` |

The harmless extensions are `.html .css .png .gif .oet .json .xml .ico .jpg .md .ini .po .eot .otf .svg
.ttf .woff .woff2 .txt .yml .yaml .liquid .gitignore`. `LICENSE`, `README`, `.gitignore`,
`.gitattributes`, `.gitkeep`, `.DS_Store` (from 3.0.9) and some `.github/` housekeeping files are skipped
[src: PUB-3.0.9 …/templates/TemplateManager.java:538-565]. From 3.0.9 the reason given lists every
trigger the template has, not just the first [src: PUB-3.0.9 …/templates/TemplateManager.java:593-605]. So outside `scripts/`, `.xslt`, `.jar`, `.js`,
`.rb`, `.sh` and `.bat` count as active, while `.xml`, `.txt` and `.json` don't. That is why rule 3 says
stylesheets are `.xslt`, and why rule 2 registers every ant file: the publisher notices a child that
ships either.

A template that names a `script` must also have `otherScripts` (an empty array if there are none). On
the ci-build a template without it stops the build; locally the publisher prints a warning
[src: PUB-3.0.9 …/templates/TemplateManager.java:503-521].

A template in the IG's own folder (`template = #template`) goes through the same check: it is never
trusted, so on the ci-build it can't have active content (new in 3.0.5)
[src: PUB-3.0.9 …/templates/TemplateManager.java:612-631].

## The trusted list

A template with active content is trusted only if [src: PUB-3.0.9 …/templates/TemplateManager.java:755-783]:

- it was named by its own package id;
- that id is on the trusted list, `TrustedTemplates.java`, which records the GitHub repository each
  template is built from [src: PUB-3.0.9 …/templates/TrustedTemplates.java:24-50]. `fhir.base.template` is
  off it from 3.0.6 ("no longer trusted: GG decision, 19-11-2026"; its successor `fhir2.base.template`
  is on it), and 3.0.9 dropped five more with "no claimants": `hl7.be.fhir.template`,
  `ihe.fhir.template`, `ans.fr.template`, `ans.cda.fr.template` and `ch.fhir.ig.template`;
- the version is a release: `n.n.n`, `#current`, or no version. A branch build (`current$branch`), a
  dev build or a labelled version (`-cibuild`) of a trusted template isn't trusted, whether the IG names
  it or another template names it as its base (new in 3.0.5).

On the ci-build, a build that claims a trusted template's package id must be that template, built from
its recorded repository, and an IG can't claim one at all
[src: PUB-3.0.9 …/publisher/PublisherIGLoader.java:1565-1598]. A dependency fetched from an IG's own
location (not a package server) is refused if it is a template or claims a trusted template's id
[src: PUB-3.0.9 …/publisher/PublisherIGLoader.java:2455-2472]. Adding a template to the list is agreed
with the FHIR Product Director first [src: BASE2-1.0.0 AUTHOR-RULES.md:69].

## Local builds and the ci-build

The ci-build runs the publisher with `-auto-ig-build` [src: PUB-3.0.9 …/publisher/Publisher.java:1656-1657]
[src: PUB-3.0.9 …/publisher/PublisherIGLoader.java:384].

- **On the ci-build**, an untrusted chain runs no scripts and no transforms, and `ig.ini` template
  overrides are ignored: they would let an IG substitute its own folder for a trusted template id
  [src: PUB-3.0.9 …/templates/TemplateManager.java:173-177].
- **Locally, an untrusted template that runs scripts stops the build** (new in 3.0.5; before, a local
  build ran any template). That includes your own template while you work on it from a folder. Run
  once with `-trust-template <id>` (the id as the IG names it, without a version) or `-trust-template
  all`; it is recorded in `trustedTemplates` in `fhir-settings.json`
  [src: PUB-3.0.9 …/templates/TemplateManager.java:196-200]
  [src: PUB-3.0.9 …/templates/TemplateManager.java:350-378]. From 3.0.8 a template loaded from a folder
  (`template = ../my-template`, or `#folder` in the IG) is trusted by its absolute folder, not by the name
  the IG gives it, so trust given by name before then is asked for again
  [src: PUB-3.0.9 …/templates/TemplateManager.java:241-262]. A local build of your trusted template as
  a released version shows whether it is trusted; one from a folder doesn't.
- **A template outside the IG's folders needs `"allow-template-overrides": true`** in your
  `fhir-settings.json`, set by hand, from 3.0.9; without it the build stops. So does an `ig.ini` template
  override (from 3.0.8; without it the override is ignored). A template loaded from an override isn't
  held to the active-content rules at all: it's yours [src: PUB-3.0.9 …/templates/TemplateManager.java:95-132]
  [src: PUB-3.0.9 …/templates/TemplateManager.java:879-900].
- When the chain isn't trusted, the publisher logs that the template is not trusted
  [src: PUB-3.0.9 …/templates/TemplateManager.java:201-203], **doesn't parse its ant file at all**
  (Ant runs any task outside a target while parsing; new in 3.0.5)
  [src: PUB-3.0.9 …/templates/Template.java:153-160], and running a target fails with "Unable to
  execute … is not trusted (reason: …)" [src: PUB-3.0.9 …/templates/Template.java:469-471].

## What your ant script gets

`config.json`'s `script` is loaded as an Ant project, and `targets` must be present with it
[src: PUB-3.0.9 …/templates/Template.java:140-143]. The publisher calls these targets
[src: PUB-3.0.9 …/templates/Template.java:721-780]:

| `targets` key | When | The IG |
| --- | --- | --- |
| `onLoad` | after the IG resource is loaded | written for the script to read, and the script's version is read back, so it may change the IG |
| `onGenerate` | while the Jekyll source is prepared, after the template's `content/` folders are copied into it | written to read; changes to it are read back except its resources |
| `onJekyll` | just before Jekyll runs, unless `-generation-off` [src: PUB-3.0.9 …/publisher/PublisherGenerator.java:497-500] [src: PUB-3.0.9 …/publisher/PublisherGenerator.java:4522-4529] | not written |
| `onCheck` | after the build, for QA | not written |

Properties the publisher sets [src: PUB-3.0.9 …/templates/Template.java:170-174]
[src: PUB-3.0.9 …/templates/Template.java:756]:

| Property | Value | Trust it? |
| --- | --- | --- |
| basedir | the IG's root folder | No: a relative path in any task resolves here, in the IG [src: PROBES-2026-11-17 RESULTS.md §3] |
| `ig.root` | the IG's root folder | Only as a place to write into, never to choose what runs |
| `ig.template` | `<IG root>/template`, the merged chain | Its `scripts/` folder only; the rest is replaceable by a child |
| `ig.scripts` | `<IG root>/template/scripts` | Yes: start every stylesheet, jar and data path with it |
| `ig.temp` | the Jekyll source folder (onGenerate) | A place to write |
| `ig.networkprohibited` | always set, `true` or `false` | Test its value: `unless="${ig.networkprohibited}"` [src: PROBES-2026-11-17 RESULTS.md §2] |
| `<target>.ig.source`, `<target>.ig.dest` | the IG written for the target, and where to put the changed one | The IG is hostile content (rule 6) |

XML parsers in the publisher's JVM, Ant's `<xslt>` included, don't read external DTDs or entities, so an
IG's XML can't pull a local file into your output (new in 3.0.5; `-Djavax.xml.accessExternalDTD=all`
turns it back on, and it doesn't reach a forked `<java>`) [src: PUB-3.0.9 …/publisher/Publisher.java:135-157].

## Pre-process transforms

`config.json`'s `pre-process` array lists folders to copy into the Jekyll source, each optionally
through a `transform` stylesheet. Its paths are relative to the IG root, so a template's own stylesheet
is `template/scripts/<name>.xslt` [src: PUB-3.0.9 …/publisher/PublisherIGLoader.java:405-409]
[src: PUB-3.0.9 …/publisher/PublisherIGLoader.java:1691-1712]. A transform is active content: an
untrusted template's transform isn't loaded, and the build stops (new in 3.0.5)
[src: PUB-3.0.9 …/publisher/PublisherIGLoader.java:1697-1700].

Transforms run in the publisher itself, not in Ant, with Saxon (Saxon-HE 13.0, from the core library
[src: CORE-7.0.9 pom.xml:41]), external DTD and stylesheet access off, the stylesheet given as bytes,
and a handler that refuses `xsl:result-document`; any other XSLT processor is refused
[src: PUB-3.0.9 …/publisher/XSLTransformer.java:52-77] [src: CORE-7.0.9 …/xml/XMLUtil.java:527-532].
So [src: PROBES-2026-11-24 RESULTS.md §4]:

- `xsl:include`, `xsl:import` and `document()` fail: a pre-process stylesheet is one self-contained file;
- `xsl:result-document` stops the transform: it produces its main output and nothing else;
- Saxon-HE has no Java extension functions;
- XSLT 2.0 and 3.0 are available.

## Jekyll

Jekyll always runs with `--safe` (no `_plugins/`, no `plugins_dir`, no symlinks) and an explicit
`--source`, with a publisher config file read after the IG's `_config.yml` that empties `plugins`, `gems`
and `whitelist`, and with `JEKYLL_NO_BUNDLER_REQUIRE` set. The publisher refuses to run Jekyll at all if
the folder holds a `Gemfile` or `gems.rb` [src: PUB-3.0.9 …/publisher/PublisherGenerator.java:4624-4647].

## Changed since 3.0.4

Before 3.0.5, the rules described protections the publisher didn't yet have: `scripts/` content and
pre-process transforms didn't count as active content, local builds trusted every template, an untrusted
template's ant file was still parsed, pre-process transforms ran without a trust check, and Jekyll ran
without `--safe`. All of these are enforced from 3.0.5. Build trusted templates for 3.0.5 or later, and
follow the rules anyway: they also cover what no publisher check can, such as variable injection
(rule 10) and escaping in Liquid (rule 14).

From 3.0.6 to 3.0.9: `fhir.base.template` and five other templates left the trusted list; local trust is
recorded by a template's folder (3.0.8); `ig.ini` overrides (3.0.8) and templates outside the IG's folders
(3.0.9) need `allow-template-overrides`; `.DS_Store` and pre-compressed copies are judged as harmless or by
their inner extension (3.0.9). The rules themselves moved from the IG Publisher repository to the base
template's, as `AUTHOR-RULES.md` (see [SOURCES.md](SOURCES.md)).

## Versions

Ant is 1.10.18 [src: PUB-3.0.9 pom.xml:83-86]. Pre-process transforms run on Saxon-HE 13.0.
