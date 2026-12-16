# Running the Publisher and Reading QA

Baseline: IG Publisher 3.0.11, fhir2.base.template 1.1.1. Untagged statements hold at these versions only.
Sources: IGPUB-3.0.11, CORE-7.0.10, IGPUB-DOCS-3.0.11, TPL-BASE2-1.1.1, SAMPLE-IG, EX-DQM-CMS-2025, PROBES-2026-10-22, PROBES-2026-11-14, PROBES-2026-12-15

## Getting a pinned publisher

The usual `_updatePublisher.sh` downloads `releases/latest/download/publisher.jar`
[src: SAMPLE-IG ./_updatePublisher.sh#L2-L4].

EX-DQM-CMS-2025's copy does the same [src: EX-DQM-CMS-2025 _updatePublisher.sh:2-4], so each IG builds
with whichever release was current when the script last ran. 3.0.0 was a new major version, and the
publisher is released often. To know what built an IG, download a fixed release, for example
`https://github.com/HL7/fhir-ig-publisher/releases/download/3.0.11/publisher.jar` (3.0.11 ships
`publisher.jar`, 244,755,093 bytes, and a `publisher.jar.asc` signature, checked 2026-12-15), and record
its version:

```sh
java -jar input-cache/publisher.jar -v
```

`-v` prints the version and exits [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:1446-1447].
For 3.0.4 it prints `3.0.4` [src: PROBES-2026-11-14 RESULTS.md].

## Running a build

`_genonce.sh` runs [src: SAMPLE-IG ./_genonce.sh#L19]:

```sh
java -jar input-cache/publisher.jar -ig . $txoption
```

where `$txoption` is `-tx n/a` when `tx.fhir.org` can't be reached. On Windows, `_genonce.bat` runs the
same command [src: SAMPLE-IG ./_genonce.bat#L27-L32], with these differences:

| | macOS / Linux: `_genonce.sh` | Windows: `_genonce.bat` |
| --- | --- | --- |
| Jar locations tried, in order | `./input-cache/publisher.jar`, `../publisher.jar` [src: SAMPLE-IG ./_genonce.sh#L17-L27] | `%CD%\input-cache\publisher.jar`, `..\publisher.jar`, then `%FHIR_PUBLISHER_HOME%\publisher.jar` or, if that is unset, `%USERPROFILE%\.fhir\tools\publisher\publisher.jar` [src: SAMPLE-IG ./_genonce.bat#L2-L8] [src: SAMPLE-IG ./_genonce.bat#L27-L35] |
| Online check | `curl -sSf tx.fhir.org` [src: SAMPLE-IG ./_genonce.sh#L5] | PowerShell request to `https://tx.fhir.org/r4/metadata`, 4 s timeout [src: SAMPLE-IG ./_genonce.bat#L11] |
| At the end | exits | `PAUSE` waits for a key press [src: SAMPLE-IG ./_genonce.bat#L37], so don't use it unattended |

The sample's `.bat` sets `-Dfile.encoding=UTF-8` through `JAVA_TOOL_OPTIONS`
[src: SAMPLE-IG ./_genonce.bat#L23]; the sample's `.sh` doesn't, but the dqm example's `.sh` does
[src: EX-DQM-CMS-2025 _genonce.sh:17]. These are the FHIR sample IG's scripts at 74c54cd; an IG's own
copies may differ. `n/a` means "run without a
terminology server" [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:1488-1491].
`java -jar publisher.jar <folder>`, with a single argument, works too
[src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:1740-1741].

**Flags match exactly and take their value from the next argument**
[src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/CliParams.java:15-40] [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/CliParams.java:66-73]: `-tx n/a`, not `-tx=n/a`. Only the
first occurrence of a valued flag counts.

### Build flags (verified in `Publisher.main` at 3.0.11)

IGPUB-DOCS lists 29 flags [src: IGPUB-DOCS-3.0.11 documentation.md#L26-L57]. It omits flags the code reads,
such as `-no-errors`, `-packages` and `-devtx`, so `Publisher.java` at the same tag is the authority.

| Flag | Effect | Evidence |
| --- | --- | --- |
| `-ig <folder or file>` | The IG to build | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:1780] |
| `-tx <url>` / `-tx n/a` / `-devtx` | Terminology server; none; the development tx server. New in 3.0.x after 3.0.1: naming a server with `-tx` also turns the terminology ecosystem off, so every request goes to that server, unless `-ecosystem` is given too | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:2004-2018] |
| `-ecosystem <url>` / `-ecosystem n/a` | The terminology ecosystem coordination server (tx-reg); default `https://ecosystem.hl7.org/tx-reg`. Not in 3.0.1 | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:1493-1495] [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:2024-2030] |
| `-threads <n>` | Use up to n extra threads for parallel work, capped at one less than the number of cores; a value that isn't a whole number of 0 or more is an error. Not in 3.0.1 | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/CliParams.java:13] [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/CliParams.java:42-64] [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:1996-2002] |
| `-rapido -watch` (or `-cascais -watch`) | Watch mode: rebuild when `ig.ini`, `sushi-config.yaml`, `publication-request.json`, `fsh.ini`, `input/`, `fsh/` or `fsh-generated/` changes. From 3.0.4 it waits for files to go quiet, ignores what the build itself wrote, and skips SUSHI when only page content changed (read from source; not yet observed) | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:1685-1689] [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:206-218] [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherIGLoader.java:216-220] |
| `-no-network` | Prohibit all web access; output is correct only if the caches are complete | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:1703-1715] |
| `-trust-template <id>` / `-trust-template all` | Let a template that runs scripts but isn't on the trusted list run locally (the id as the IG names it, without a version, or its folder); recorded in `trustedTemplates` in `fhir-settings.json`, so it's needed once. A template in a local folder is recorded by its absolute folder (from 3.0.8; trust given by name before then is asked again). Without it such a build stops. New in 3.0.5; see [templates.md](templates.md#how-a-template-chain-is-assembled) | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:1783-1785] [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/TemplateManager.java:263-271] [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/TemplateManager.java:346-379] |
| `-allow-external-links` | Allow symbolic links in the IG's folder that lead outside it, for this IG: its folder is recorded in `allowExternalLinks` in `fhir-settings.json`, and its builds then warn. Another IG has to be allowed separately (in 3.0.5 to 3.0.8 one allowance covered every IG; that's no longer honoured, so you're asked again). Without it such a build stops; on the ci-build they are always refused. New in 3.0.5 | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:1786-1788] [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/ExternalLinkPermission.java:12-63] |
| `-allow-committed-scripts` | Accept the scripts and programs committed in this IG's root folder (`_genonce.sh`, `_updatePublisher.bat`, a jar…); its folder is recorded in `allowCommittedScripts` in `fhir-settings.json`. Since 3.0.6 they are an error in `qa.html` until accepted (then a warning); a future version will refuse them on the ci-build and stop a local build without this. Ones in sub-folders are always a warning. Only files git tracks count. New in 3.0.6 | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:1789-1791] [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/CommittedScriptPermission.java:24-54] |
| `-publish-allow-active-content` | For a build for publication (`-publish`, or the publication process, which passes it on): report script and other active content in pages as other local builds do, as errors and warnings in `qa.html`, instead of stopping the build. For publishers whose own policy allows it; HL7 doesn't use it. It never applies to the ci-build, nor to files a web server would run (`.php`, `.htaccess`…), which always stop the build. New in 3.0.10; see [Active content in pages](#active-content-in-pages) | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:1792-1794] [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherIGLoader.java:1313-1315] [src: IGPUB-DOCS-3.0.11 documentation.md#L48] |
| `-ssrf-protection-enabled false` | Let the build reach private-network and plain-http servers. From 3.0.5 it is ignored on the ci-build (`-auto-ig-build`), where only public https servers are reached unless `fhir-settings.json` allows a server with `allowPrivateNetwork` or `allowHttp` | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:1901-1907] [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:1910-1923] |
| `-no-sushi` | Don't run SUSHI even if `fsh/` or `input/fsh/` exists | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:1841-1843] |
| `-validation-off` | Skip validation (for authoring only) | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:1717-1720] |
| `-generation-off` | Skip narrative generation (for authoring only) | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:1721-1724] |
| `-no-validate <type/id,…>`, `-no-narrative <type/id,…>` | Skip validation or narrative for the listed resources | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:1695-1702] |
| `-resetTx`, `-resetTxErrors` | Clear the terminology cache, or only its cached errors | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:1834-1840] |
| `-packages <folder>` | Load `*.tgz` packages from a folder before resolving dependencies. The help text says it may be repeated, but only the first value is read | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:1505-1506] [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:1814] |
| `-package-cache-folder <folder>` | Use a different package cache. Not for everything: in a 3.0.4 build, one package needed while validating conformance resources went into the default `~/.fhir/packages` [src: PROBES-2026-11-14 RESULTS.md] | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:1844-1846] |
| `-proxy <host:port>` | HTTP(S) proxy. The help text shows `-proxy=host:port`, which the exact-match parser doesn't recognise | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:1529] [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:1802-1810] |
| `-debug` | Extra logging | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:1824] |
| `-no-errors` | Exit with status 1 if the build has errors (see below) | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:1856-1858] |
| `-no-exit` | Don't call `System.exit` (embedding) | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:1883-1885] |

**Exit status.** It starts at 0 [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:1422] and
becomes 1 only if the build throws, or if `-no-errors` is given and errors were found
[src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:1854-1875]. **Without `-no-errors`, a build
with QA errors exits 0** (read from source; not yet observed). With `-no-errors`, a build that finished
with 1505 errors exited 1 [src: PROBES-2026-11-14 RESULTS.md], as a 3.0.1 build did [src: PROBES-2026-10-22 RESULTS.md]. For CI, pass `-no-errors` or read the
`errs` count in `qa.json`.

A template's `xsl:message terminate="yes"`, such as the missing-`ImplementationGuide.version` check,
surfaces as "Publishing Content Failed" followed by "This error was created by the template"
[src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:1859-1863].

## Outputs

With the base template's defaults (`path-output` = `output`, `path-qa` = `temp/qa`; see
[layout.md](layout.md)):

| File | Contents | Evidence |
| --- | --- | --- |
| `output/qa.html` | The QA report: every message, by file, with suppressed messages counted | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:618] [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/renderers/ValidationPresenter.java:974] |
| `output/qa.min.html` | The same report without hints | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/renderers/ValidationPresenter.java:974] |
| `output/qa.txt` | Plain-text messages, easiest to `grep` | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/renderers/ValidationPresenter.java:850] |
| `output/qa.compare.txt`, `output/qa-eslintcompact.txt` | Text forms for diffing between builds and for editors | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/renderers/ValidationPresenter.java:822] [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/renderers/ValidationPresenter.java:917] |
| `output/qa.json` | Summary counts (`errs`, `warnings`, `hints`, suppressed counts) and run metadata. Its `tool` field is **not** the publisher version: 3.0.1 and 3.0.4 builds both wrote `6.0.0-snapshot1 (3)` | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:962-979] [src: PROBES-2026-11-14 run1-qa.json] |
| `output/qa-experimental.html` | The IG's own resources marked `experimental` (new in 3.0.7) | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/renderers/ExperimentalContentRenderer.java:16-24] |
| `output/qa-tx.html`, `output/qa-txservers.html` | Terminology server traffic and servers used | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:599] [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/renderers/ValidationPresenter.java:658] |
| `<java.io.tmpdir>/fhir-ig-publisher.log` | Build report and log for a local (manual-mode) run | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:1877-1879] |

The help text says it plainly: "The most important output from the publisher is qa.html"
[src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:1519].

## Active content in pages

From 3.0.10 the publisher checks what a browser would run in the IG's output. The rules for template
authors are in the `trusted-ig-template` skill; these are the ones an IG's own pages, descriptions and
files meet. Read from source; PROBES-2026-12-15 shows what a local build reported for one IG.

**How strict depends on the build** [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/HTMLInspector.java:2019-2040]
[src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/HTMLInspector.java:2543-2546]:

- **On the ci-build, and in a build for publication** (`-publish`, `-go-publish`), a page that breaks a
  rule stops the build (a fatal message, which `ignoreWarnings.txt` can't suppress).
  `-publish-allow-active-content` turns that back into messages for a build for publication, never for
  the ci-build [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherIGLoader.java:1313-1315].
- **In any other local build** it is an error in an HL7 IG (a canonical under `hl7.org/fhir`) and a
  warning otherwise, with "(this is not allowed on the HL7 ci-build)". Fix these before pushing.
  **Observed:** EX-DQM-CMS-2025 overrides the header with its own `input/includes/fragment-header.html`,
  which loads the IG's `cql.js`; a 3.0.11 build gave 1052 such warnings, one per content page, which
  would each stop the ci-build [src: PROBES-2026-12-15 RESULTS.md].

**What a page may not have** [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PageScriptPolicy.java:23-39]:

- **Scripts of its own.** A `<script src>` must load a file whose content is exactly one a trusted
  template or the publisher provides; an IG can't add its own `.js`, and copying a trusted file under
  its name with other content doesn't count [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/TrustedScripts.java:12-24]. No inline `<script>`
  either. From 3.0.11 a `src` that starts with `/` or contains `%` is refused too
  [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PageScriptPolicy.java:314-326].
- **Event handlers** (`onclick` and every other `on…` attribute), `javascript:` or `vbscript:` URLs
  anywhere a URL goes, a `data:` URL as a frame's or object's content, `<base>`, or `srcdoc`.
- **On the ci-build and for publication, a page must start with the content security policy**, the
  first element in `<head>`. The template puts it there for pages it lays out; a page the IG provides
  as it is must carry it itself [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/HTMLInspector.java:497-502] [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PageScriptPolicy.java:42-53].
  Not checked locally, where the policy would stop scripts on pages opened from disk (observed: no page
  of the 3.0.11 probe build had it [src: PROBES-2026-12-15 run1-output-checks.txt]).

**Other files in the output:**

- **Files a web server would run or read as its configuration** (`.php`, `.asp`, `.jsp`, `.shtml`,
  `web.config`, `.htaccess`…, by any of the name's extensions) stop every build
  [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/HTMLInspector.java:1892-1905] [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/OutputFileSecurity.java:47-54], and `-go-publish`
  checks again before it writes to the website.
- **XML files** may not have an `xml-stylesheet`, and their XHTML, SVG and MathML parts are checked like
  inserted HTML [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/OutputFileSecurity.java:28-42] [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/OutputFileSecurity.java:201-202].
  `.svgz` is not allowed; use `.svg` [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/HTMLInspector.java:1926-1929].

**Jekyll's configuration.** The publisher gives Jekyll its own configuration (the kramdown settings the
templates used to provide) and nothing else [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherGenerator.java:4742-4752]. A `_config.yml`
(or `.yaml`, `.toml`) in a page folder isn't copied: one from the template is a QA hint
(`TEMPLATE_JEKYLL_CONFIG`); one from the IG stops the ci-build and is otherwise a warning
(`IG_JEKYLL_CONFIG`). Remove it from the IG [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherBase.java:665-708].

**Descriptions.** A `description` with raw HTML in it (a tag, end tag, comment or declaration; a
`<https://…>` autolink is fine) is an error, `DESCRIPTION_RAW_HTML`, and on the ci-build stops it.
Descriptions are markdown [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherGenerator.java:819-859]. Observed: three
Measure population descriptions in EX-DQM-CMS-2025 [src: PROBES-2026-12-15 run1-qa-excerpts.txt].

**The publish box.** From 3.0.11 the `no-publish-box-ok` and `frameset content` page comments are gone;
exempt a page from the publish box with the `html-exempt` IG parameter, a regular expression matched
against the page's path [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherIGLoader.java:566-567] [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/HTMLInspector.java:423-431].
It exempts the page from nothing else.

## ignoreWarnings.txt

The base template points `path-suppressed-warnings` at `input/ignoreWarnings.txt` unless the IG sets
another file [src: TPL-BASE2-1.1.1 scripts/onLoad.xslt#L277-L282]. A missing file is an error
[src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherIGLoader.java:1770-1774].

**Format** [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherIGLoader.java:1782-1801]:

```text
== Suppressed Messages ==

# Reason the next messages are acceptable
The exact text of a message
Constraint failed: dom-6%
```

- The first line must be `== Suppressed Messages ==` (case-insensitive). Older files without it still
  load, but the publisher reports an error that the file isn't in the new format.
- A line starting with `#` and a space starts a reason, which applies to the messages after it. A message before any reason is an
  error.
- **Matching** is case-insensitive, against the message text, its HTML, its message id or its
  invariant id. A trailing `%` matches a prefix, a leading `%` a suffix, and both a substring
  [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/SuppressedMessageInformation.java:29-56]
  [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/SuppressedMessageInformation.java:83-95]
  [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/SuppressedMessageInformation.java:105-112].
  `Rule …' Failed (` is rewritten to the validator's current `Constraint failed: …' (` wording first.
- **Old wording is updated on load (3.0.10).** Where the validator has reworded a message, the
  publisher rewrites the old phrase in the file and saves it: "was not found in the value set" becomes
  "is not in the value set", and "(the validator" becomes "(note that the validator". Expect the file to
  change in your working tree after the first build
  [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherIGLoader.java:1753-1781]. Observed on EX-DQM-CMS-2025's file, two lines
  [src: PROBES-2026-12-15 run1-output-checks.txt].
- **A fatal message can't be suppressed (3.0.10).** Fatal messages are what stop the build, such as
  script in a page on the ci-build [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/renderers/ValidationPresenter.java:1073-1075].
- **`qa.compare.txt` ignores the file (3.0.10).** The file the QA delta compares across builds lists
  every message, suppressed or not, so a reworded message shows as a changed line rather than as one
  appearing [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/renderers/ValidationPresenter.java:852-859].

**Errors in resource files are not suppressed.** The per-file listing filters only non-error messages
[src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/renderers/ValidationPresenter.java:503]
[src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/renderers/ValidationPresenter.java:1075]. A matching
error stays an error; the matched line only adds its reason as a comment
[src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/renderers/ValidationPresenter.java:1083-1089]. Errors not
tied to a file, such as broken links, can be suppressed
[src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/renderers/ValidationPresenter.java:514].
**Observed** on 3.0.1 and again on 3.0.4 [src: PROBES-2026-10-22 RESULTS.md]
[src: PROBES-2026-11-14 RESULTS.md]: lines matching 72 warnings and two errors were added to a copy of
EX-DQM-CMS-2025's file. Warnings fell by 72 and `suppressed-warnings` rose by 72. The two errors stayed
in `qa.txt` and in the error count, and `qa.html` showed each with "Editor's Comment :" and the reason.
The matched errors also raised `suppressed-hints` by 2, so that count includes errors that are still
reported.

**A publisher upgrade can make a line stop matching.** The warning line that worked on 3.0.1 matched
nothing on 3.0.4, because the message is now worded with the CQL translator's type labels
[src: PROBES-2026-11-14 RESULTS.md]. After upgrading, compare the `suppressed-*` counts in `qa.json`
with the previous build's.

EX-DQM-CMS-2025's own `ERROR:` lines [src: EX-DQM-CMS-2025 input/ignoreWarnings.txt:4-6] no longer even
match: they name `cms.madie`, `extension[10]` and value set `|0.7.1`, while 3.0.1 and 3.0.4 builds report
`madie.cms.gov.dqms`, `extension[13]` and `|1.3.0` [src: PROBES-2026-10-22 qa-excerpts.txt]
[src: PROBES-2026-11-14 qa-excerpts.txt].

## Reading a QA report

1. **Note the version.** Record the publisher version from `qa.txt`'s header ("IG Publisher Version:")
   or `-v` with any finding. Not `qa.json`'s `tool`.
2. **Start with errors in `qa.txt`.** `grep` it before opening `qa.html`.
3. **Check the IG resource's messages first.** `Unknown Parameters: […]` means a parameter code is
   handled by no layer: a typo, or a code a newer publisher reads
   (see [ig-ini-and-ig-resource.md](ig-ini-and-ig-resource.md#writing-a-parameter)).
4. **CQL messages.** See [cql-loader.md](cql-loader.md#messages-to-know). And from 3.0.6, "The IG's
   repository has … in its root folder" is about `_genonce.sh` and the like, committed to the IG: remove
   them from the repository, or accept them once with `-allow-committed-scripts` (see the flags above).
5. **New in 3.0.10: active content and FHIRPath type names.** `HTML_SCRIPT_NOT_ALLOWED`,
   `IG_JEKYLL_CONFIG` and `DESCRIPTION_RAW_HTML` are warnings or errors locally but stop the ci-build
   (see [Active content in pages](#active-content-in-pages)). In an invariant, a type name in `is`, `as`
   or `ofType` is now case-sensitive: `String` is `System.String`, not `FHIR.string`
   [src: CORE-7.0.10 org.hl7.fhir.r5/…/fhirpath/FHIRPathEngine.java:2583-2603]. Fix the invariant; the IG
   parameter `fhirpath-types-case-insensitive` restores the old matching, with a warning that it is
   strongly discouraged [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/PublisherIGLoader.java:766-777].
6. **Before suppressing, read the reason.** Only warnings and hints can be suppressed (above).
