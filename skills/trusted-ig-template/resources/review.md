# Reviewing a Change to a Trusted Template

Baseline: `AUTHOR-RULES.md` in HL7/ig-template-base2 at 132dfeb (16 rules); IG Publisher 3.0.9.
Sources: BASE2-1.0.0, PUB-3.0.9, PROBES-2026-11-17, PROBES-2026-12-03

Rule 16: every change to a trusted template's `scripts/` or `config.json` is reviewed against the rules
by another person and by AI before it is released [src: BASE2-1.0.0 AUTHOR-RULES.md:69]. This is a
checklist for the author before asking, and for both reviews: give the AI reviewer the diff,
[rules.md](rules.md) and this file, and ask it to answer each question below for each changed line.

## 1. Run the audit

```bash
python scripts/audit_template.py path/to/template
```

It reports each finding with its rule number. ERRORs must be fixed. WARNs need a reason, written in
the pull request: for example "PlantUML reads the IG's `.plantuml` files; it runs with
`-DPLANTUML_SECURITY_PROFILE=SANDBOX`". The audit is static and can't follow every way Ant builds a
value, so it doesn't replace the review below.

## 2. Read the diff of `scripts/` and `config.json`

For every changed line, ask:

| Question | Rule |
| --- | --- |
| Does it run or read a file? Is the path `${ig.scripts}/…`, with no relative paths and no `{$` typos? | 1, 5 |
| Is a new Ant file listed in `otherScripts`? Is a removed one taken out? | 2 |
| Is a new stylesheet `.xslt`, and do its includes name `.xslt` files in `scripts/`? | 3 |
| Does a new `<exec>` or `<java>` run a file in `scripts/` with fixed arguments? | 4 |
| Can any value it uses come from the IG: the IG resource, a page, a file generated from them, a property loaded from one? Does that value reach a command, URL, path or `eval`? If so, is it one of the exceptions in rules 7, 8 and 11? | 6 |
| Is a file name taken from IG content checked (ASCII letters, digits, `.`, `-`, `_`; at most 100 characters; not starting with `.`), does the build stop if it fails, and is the file in a folder of your own under temp, with the resolved path checked? | 7 |
| Does a stylesheet whose output is `<loadproperties>`-ed fix every property name, remove line breaks from every IG value (`normalize-space()`) and write each `\` as `\\`? | 8 |
| Does new inline JavaScript do anything but read properties, join strings and set properties? | 9 |
| Does a value from the IG or a child template go into a path, a properties file, XML, a URL or a command line? Is it checked against a strict pattern, passed as its own `<arg value>` or `<param>`, escaped for where it goes, and its path checked to stay in the template or temp folder? | 10 |
| Does it write a file outside temp, or download from a URL, named from IG content? Then: is the value checked as in rule 7, is the file in the IG root with a fixed prefix and extension, is the URL's scheme and host fixed, is `ig.networkprohibited` honoured, and does the build go on if the value doesn't match or the download fails? | 11 |
| Does a `pre-process` entry name anything but `template/scripts/<name>.xslt`? Is that file self-contained, with one output? | 12 |
| Does it add a Jekyll plugin, `Gemfile` or symlink, or `plugins` in `_config.yml`? | 13 |
| Does a changed layout or include write an IG value or a template string into the page without `escape` (or `url_encode` in a URL), put one into a `<script>`, use a link the IG supplies without checking its scheme, or build an include name from a value the IG supplies? Is each unescaped value commented as publisher HTML or FHIR markdown passed to `markdownify`? | 14 |
| Does a new `<get>` use a fixed URL (or one allowed by rule 11), and is its target gated with `unless="${ig.networkprohibited}"`? | 15 |

Then follow each value backwards. A property is only as trustworthy as everything that could have set
it first: Ant properties can't be overwritten, so a `<loadproperties>` that runs earlier wins over a
`<property>` or `<condition>` that runs later [src: PROBES-2026-11-17 RESULTS.md §1].

## 3. Build with it, and with a hostile IG

From 3.0.5 a local build checks trust too: a template that runs scripts and isn't trusted stops the
build until you pass `-trust-template` (see [publisher-trust.md](publisher-trust.md#local-builds-and-the-ci-build)).
What a local build can show:

- **Your template still works.** Build a real IG with the template from a local folder: in the `[IG]`
  section of `ig.ini`, `<template id>#<version> = <folder>`, which also works for a base template and
  is ignored on the ci-build. From 3.0.8 the override is used only if your own `fhir-settings.json` says
  `"allow-template-overrides": true`, set by hand; otherwise it is ignored, with a message
  [src: PUB-3.0.9 …/templates/TemplateManager.java:95-132]. A template loaded from an override is
  treated as your own: the publisher doesn't check its active content or its trust at all
  [src: PUB-3.0.9 …/templates/TemplateManager.java:455-461] (read from source; not run). So this shows
  the template works, not that the publisher would trust it. Naming the folder in `template =` instead
  makes it an untrusted template that needs `-trust-template`, and a folder outside the IG's also needs
  `allow-template-overrides` from 3.0.9 [src: PUB-3.0.9 …/templates/TemplateManager.java:879-900].
- **Hostile values stay text.** Build an IG whose `version`, `title`, page names and parameters contain
  line breaks, a trailing `\`, `=`, `;`, quotes, `../`, `${…}`, `&`, and HTML such as `<script>alert(1)</script>` and
  `javascript:` links (a trailing `\` is the case that removed a property in
  [src: PROBES-2026-12-03 RESULTS.md §5]). Check that the build fails safely or shows them as text on every page, and that no
  file appears outside `output/`, `temp/` and `template/`.
- **The network gate works.** Build with network access prohibited and confirm no `<get>` runs.

## 4. Release

Note both reviews in the release, and keep `scripts/` changes separate from page-content changes so the
reviewed part is easy to see. A new template, or a new id, can't run scripts until it is added to the
publisher's trusted list, which is agreed with the FHIR Product Director first.

## Responsible disclosure

If a review turns up a way for a child template or an IG to run code through a template that is
already released, don't describe it in a public issue or pull request. Report it privately to the
template's maintainers and to the IG Publisher's maintainers, and fix it before explaining it.
