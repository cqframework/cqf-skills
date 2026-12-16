# The Publication Process (`-go-publish`)

Baseline: IG Publisher 3.0.11. Untagged statements hold at this version only.
Sources: IGPUB-3.0.11

How a built IG becomes a published version on a FHIR website: what `-go-publish` checks, what it builds
again, and what it writes. Everything here is from reading `PublicationProcess.java` at 3.0.11 (changes since 3.0.4 are marked); the
process was not run. No pinnable guide was found: FHIR/ig-guidance has no page on it, and the HL7
Confluence pages can't be pinned (see [SOURCES.md](SOURCES.md)).

This is a website owner's tool. It needs a local copy of the whole website (with its
`publish-setup.json`, `package-registry.json` and history templates), and it changes that copy.

## Running it

```sh
java -jar publisher.jar -go-publish \
  -source /abs/path/to/ig -web /abs/path/to/website -registry /abs/path/to/fhir-ig-list.json \
  -history /abs/path/to/history-template -templates /abs/path/to/templates -temp /abs/path/to/temp \
  [-zips /abs/path] [-date yyyy-mm-dd] [-tx <url>]
```

The flags [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/Publisher.java:1567-1570]:

- **Every path must be absolute**, or nothing else is checked
  [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:183-194].
- `-date` defaults to today [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:137-143].
- `-tx` is passed on to the publication builds, and from 3.0.9 so are `-trust-template` and `-repo` (the IG's
  git origin, since the copy it builds has no `.git`). From 3.0.10, so is `-publish-allow-active-content`
  (see [Active content in pages](running.md#active-content-in-pages))
  [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:676-693].
- `-upload-server` is rejected: "Uploading files by FTP is no longer supported"
  [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:217-219].

**Exit status starts at 1** and becomes 0 only when publication finishes
[src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:53]
[src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:866]
[src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:168]. Check failures are
printed, one per line, before exit.

## What the IG folder must contain

The `-source` folder is an IG that has already been built normally:

- `output/qa.json` and `output/package.tgz` from that build
  [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:280-287];
- `publication-request.json` at the root, and **no** `package-list.json` there ("must not exist")
  [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:248-254].

### publication-request.json

The fields the 3.0.11 code reads:

| Field | Used for | Evidence |
| --- | --- | --- |
| `package-id` | Must equal the package's id; selects the website's layout rule | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:263-270] [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:289-291] |
| `version` | Must be semver and equal the built IG's version | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:258-260] [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:466] |
| `path` | The version's URL; must be `<canonical>/<last segment>` unless the website allows a mismatch. Its last segment names the version folder | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:468-472] [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:481] |
| `mode` | `working` (the default), `milestone`, `technical-correction`, `creation` or `withdrawal`; anything else stops the run | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:83-111] |
| `status`, `sequence` | Written into the new `package-list.json` entry | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:1310] |
| `desc` or `descmd` | Required. `descmd` may be `@file`, read relative to the IG folder. `changes` is added too | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:467] [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:1323-1333] |
| `first` | First publication: creates `package-list.json`, and then also requires `category`, `title`, `introduction`, `ci-build`, `registry-description`, `registry-country` and `registry-authority` | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:381-408] |
| `publish-pattern` | `current-only`: keep only the latest version (only `package.tgz` goes into the version folder) | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:405-407] [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:725-734] |
| `allow-current-dependencies` | Without it, a dependency on a `current`, `cibuild` or `dev` version stops the run (except in `creation` mode) | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:365-378] |
| `movedFrom`, `previouslyPublishedAs` | The IG moved from another location or package id on the same website. From 3.0.9 `movedFrom` is only for the first publication at the new location: if that location already has published versions, the request is refused | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:409-446] [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:494-508] |
| `registry-reason`, `replacement` | Withdrawal only: the reason, and the replacing specification | [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:1451] [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:1569-1570] |

## The checks, before anything is written

Against the website copy [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:223-246]
[src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:446-463]:

- `publish-setup.json` exists and has a layout rule for this package id;
- `package-registry.json` exists and `publish-counter.json` doesn't;
- the IG's `package-list.json` on the website names the same id and canonical, has a category and a
  CI-build entry, and has **no** entry for this version yet.

Against the built IG [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:475-479]:
`qa.json` must report the same package id, IG version, FHIR version and canonical, and must have an `errs`
count.

Against the destination [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:485-492]:
the IG's folder must already exist ("must be set up manually for first publication"), its version folder
must not, and the templates folder must have `header.template`, `preamble.template` and
`postamble.template`.

If the canonical doesn't match the layout rule, that is only printed, not counted as a failure
[src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:301-307].

## What it does

1. **Works on a copy of the website.** It clears `<temp>/web-root/run-<yyyyMMdd>` and copies in only the
   files it needs [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:206-213].
2. **Builds the IG again,** in a temporary clone of the source, with `-publish <path> -no-exit -resetTx`
   [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:672-693]. Except in `working`
   mode, it builds a second time with `-milestone`
   [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:695-699]. A build that leaves
   no `output/qa.json` stops the process. From 3.0.10, if either build's `output` holds a file a web server
   would run or read as its configuration (`.php`, `.asp`, `web.config`, `.htaccess`…), the process stops
   before it writes anything to the website
   [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:628-642]
   [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:701-707].
3. **Zips the build folder** into `-zips`, by default inside the working root
   [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:710-717].
4. **Copies the output into the version folder**
   [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:719-734] (with the package's signature, if the build signed it) and **adds the version
   to `package-list.json`**. A milestone or technical correction becomes `current`
   [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:1294-1341].
5. **For a milestone, replaces the IG's root folder** with the milestone build. Files that exist only in
   the old root are deleted first, apart from the history files, `package-list.json`,
   `package-registry.json`, `publish-setup.json` and `web.config`
   [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:803-818].
6. **Updates the website's feeds, the package registry and the IG's history page**
   (and the publish box in each past version's pages; from 3.0.10 every value taken from
   `package-list.json` is escaped in it [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublishBoxStatementGenerator.java:20-21],
   and for a current-only IG a past version with no folder in the website source is skipped with a note
   instead of stopping the process [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:1176-1187])
   [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:843-858].
7. **Copies the whole working root back over `-web`**
   [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:862]
   [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/WebSourceProvider.java:155-164]. Uploading the
   website is then up to its owner.

`creation` mode skips the builds and only creates an empty history for a new IG
[src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:667-668]. A technical correction
needs `tech-correction.template.html` and a different version from the current one, and archives the
corrected version first [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:525-540].

## Possible defects, by code read

Not run; each is what the code at 3.0.11 appears to do (unchanged since 3.0.1).

(Fixed in 3.0.9: the "no increase in errors" guard compared the draft's counts with themselves. It now
stops the process if errors, warnings or hints went up since the draft [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:1382-1394].
Fixed in 3.0.10: when the changes are applied to the website source, files removed from the site are
now deleted from the right folder, `path(existingFilesBase, s)`; before, the file name was put first as
well [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/WebSourceProvider.java:155-161].)

- **A withdrawal given as a request file does nothing.** If `-source` is a `.json` file with
  `"mode": "withdrawal"`, `publishInner` returns `null` with the actual call commented out
  [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:199-205], and `publish`
  then calls `size()` on that result. The withdrawal path that does run is the one reached through the IG
  folder's `publication-request.json` [src: IGPUB-3.0.11 org.hl7.fhir.publisher.core/…/web/PublicationProcess.java:273-277].
