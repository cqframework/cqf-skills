---
name: library-reference
description: Generates and maintains a Library and Declaration Reference page for the CQL libraries of a FHIR content implementation guide, like the Shared Library Reference of the CMS QMD IG or the Library Reference of Using CQL With FHIR. Parses the .cql sources and Library resources and writes a Markdown page with a shared library index (version, summary, home topics), a test library index, and an alphabetical index of every public declaration (code systems, value sets, codes, parameters, expressions, functions and fluent functions) with grouped overloads, @description text or italic summaries, and Discussed-in links to the IG's pages. Discovers a starter configuration from input/cql, input/resources and sushi-config.yaml, checks in CI that the page is current, and reports undocumented declarations. Use when creating, regenerating or reviewing a library reference, declaration index or function index page for an IG's CQL libraries, or wiring one into sushi-config.yaml and menu.xml.
license: Apache-2.0
---

# Library Reference

Generates a reference page that indexes the CQL libraries an IG publishes and every public declaration
they define, alphabetically across libraries, with links to the IG topics that discuss each one. The
layout follows the Shared Library Reference of the CMS FHIR Quality Measure Development IG
(`reference.html`) and the Library Reference of Using CQL With FHIR 3.0.0 (`reference.html`).

Assumes CQL 1.5.3 or 2.0.0 library syntax, an IG built with IG Publisher 3.0.5 (Jekyll and kramdown,
so `{: #id}` anchors and auto-generated heading ids), and a template that styles `{: .grid}` tables
(the HL7 and CQF templates do). The script needs Python 3.8+ and uses only the standard library.

## When to use

- Adding a library reference, declaration index or function index page to an IG with CQL libraries.
- Regenerating the page after a library, a Library resource or a patterns page changes.
- Checking in CI that the page is current, or listing the declarations that lack an `@description`.

## Workflow

1. **Discover a starter configuration** from the IG root:
   `python scripts/gen_library_reference.py --init --root . > scripts/reference-config.json`
   It lists as shared libraries the `.cql` files in `input/cql` that have a `Library-<name>.json` in
   `input/resources` (not `input/examples`), lists `*Tests` libraries as test libraries, takes the
   discussion pages and their titles from the `pages:` of `sushi-config.yaml`, and guesses each
   library's home page (a page named for its subject, `ConditionCommon` → `patterns-condition.md`,
   or else the page that links to `Library-<name>.html` most).
2. **Review the configuration with the user.** Decide the library order (the order of the IG's menu,
   foundational libraries first), each library's home `pages`, which pages count for Discussed-in
   (topics that teach the libraries; leave out the change log, downloads and the reference page
   itself), whether to list test libraries, and the `intro`. Set `generatedBy` to the command the
   IG's maintainers run, and keep the configuration in the IG repository.
3. **Generate the page**:
   `python scripts/gen_library_reference.py scripts/reference-config.json --report`
   `--report` lists declarations without an `@description`, libraries without home pages and missing
   discussion pages. Fix descriptions in the CQL, not on the page.
4. **Read the result**, at least one letter section and every row with no Discussed-in link for a
   function the pages do discuss. A missing link usually means the page names the function without
   a call (`isActive` rather than `isActive()`), or the section is on another page and doesn't name
   the library. Fix the page or the configuration, and regenerate. Never hand-edit the page.
5. **Wire the page into the IG** (see [Wiring](#wiring)) and build. Check the tables render and the
   letter navigation works in the built page.
6. **Keep it current.** Regenerate whenever the CQL or the pages change, and add
   `python scripts/gen_library_reference.py scripts/reference-config.json --check` to CI (exit 1 when
   the page is missing or out of date).

Copy `scripts/gen_library_reference.py` into the IG (for example as `scripts/`) so that the IG's
maintainers and CI can regenerate the page without this skill.

## Configuration

JSON; every key except `libraries` is optional. Relative paths resolve against `--root`, which
defaults to the folder holding the configuration, so with the configuration in `scripts/` pass
`--root .` from the IG root.

| Key | Default | Meaning |
|---|---|---|
| `output` | `input/pages/reference.md` | The page to write |
| `cqlDir`, `pagesDir` | `input/cql`, `input/pages` | Where the CQL and the pages are |
| `resourceDirs` | `input/resources`, `input/examples` | Where to find `Library-<name>.json` for the summary and version |
| `packageId` | none | Named in the Shared Library Index lead sentence |
| `intro` | one sentence | Markdown introduction |
| `mark` | none | kramdown class added to every block, such as `new-content` for change highlighting |
| `maxListedOverloads` | 3 | More overloads than this show the first signature and a count |
| `maxDiscussed` | 4 | Discussed-in links per row |
| `abbreviateTypesOver` | 120 | Longer parameter types are shortened to `Choice<…>` or `Tuple{ … }` |
| `generatedBy` | script name | Named in the do-not-edit comment at the top of the page |
| `discussionPages` | none | `[{file, title}]`: the pages searched for Discussed-in links, and their link titles |
| `libraries` | required | `[{name, cql?, resource?, link?, declarationLink?, version?, summary?, source?, pages?, conversionLibrary?}]` |
| `testLibraries` | none | `[{name, tests?, link?}]`; the section is left out when empty |

Per library: `link` defaults to `Library-<name>.html`; `declarationLink` (default: `link`) may contain
`{line}` for the declaration's line number; `version` and `summary` default to the CQL `library`
statement and the Library resource's `description`; `source` adds a Source column (for libraries
published elsewhere); `conversionLibrary` gives undocumented `To<X>` functions the summary "_Converts
the given value to a CQL X._" (use it for FHIRHelpers). A library published elsewhere still needs its
CQL source locally (`cql`, for example a copy from its package's `other/` folder) to be indexed.

Example for an IG that also lists a library maintained in another IG:

```json
{
  "packageId": "example.fhir.demo",
  "generatedBy": "python scripts/gen_library_reference.py scripts/reference-config.json --root .",
  "discussionPages": [{"file": "patterns.md", "title": "Patterns"},
                      {"file": "patterns-condition.md", "title": "Condition Patterns"}],
  "libraries": [
    {"name": "FHIRHelpers", "conversionLibrary": true,
     "link": "https://hl7.org/fhir/uv/cql/STU2/Library-FHIRHelpers.html",
     "source": "[Using CQL With FHIR 2.0.0](https://hl7.org/fhir/uv/cql/STU2/Library-FHIRHelpers.html)"},
    {"name": "DemoCommon", "pages": ["patterns.md"]},
    {"name": "DemoConditions", "pages": ["patterns-condition.md"]}
  ],
  "testLibraries": [{"name": "DemoCommonTests", "tests": "DemoCommon"}]
}
```

## Page layout

1. Introduction and an in-page table of contents.
2. **Shared Library Index** (`#shared-library-index`): Library | Version | (Source) | Summary |
   Discussed in.
3. **Test Library Index** (`#test-library-index`): Test Library | Tests.
4. **Declaration Index** (`#declaration-index`): a lead paragraph, a letter bar
   (`[A](#declarations-a) \| [B](#declarations-b) …`), then `#### A` (`#declarations-a`) and so on,
   each with one table: Declaration | Kind | Library | Description | Discussed in. Names that don't
   start with a letter go under **Other** (`#declarations-other`); leading underscores are ignored
   when sorting.

Example rows (shown with absolute links; the generator writes the relative links of the configuration, `Library-<name>.html` by default):

```markdown
| [`active(List<FHIR.Condition>)`](https://example.org/fhir/demo/Library-DemoCommon.html)<br>[`active(List<FHIR.Observation>)`](https://example.org/fhir/demo/Library-DemoCommon.html) | Fluent function | [DemoCommon](https://example.org/fhir/demo/Library-DemoCommon.html) | Returns the active conditions in the given list | [Patterns: Accessing Data](https://example.org/fhir/demo/patterns.html#accessing-data) |
| [`"inactive"`](https://example.org/fhir/demo/Library-DemoCommon.html) | Code | [DemoCommon](https://example.org/fhir/demo/Library-DemoCommon.html) | _Code `inactive` from “DemoCodes”._ |  |
| [`ToString(AccountStatus)`](https://example.org/fhir/demo/Library-FHIRHelpers.html) (251 overloads) | Function | [FHIRHelpers](https://example.org/fhir/demo/Library-FHIRHelpers.html) | _Converts the given value to a CQL String._ |  |
```

Kinds are Code system, Value set, Code, Concept, Parameter, Expression, Function and Fluent function.
Overloads are grouped by name, kind and library. A Description is the `@description` (lines joined),
prefixed with **Deprecated:** and the `@deprecated` text when there is one; without a description,
code systems and value sets show their URL, codes their code and code system, and parameters their
type.

## Discussed-in rule

A section (any `##` to `######` heading, up to the next heading) discusses a declaration when:

- the page is one of the library's home `pages`, **or** the section's text names the library (so the
  general patterns page links only where it says which library a function comes from); **and**
- the section mentions the declaration: a function as `name(` not preceded by a word character or a
  quote (`.isActive()`, `isActive(C)`), anything else as its quoted name (`"Claim Item"`,
  `ClaimElements."Claim Item"`).

Anchors come from `{: #id}` after the heading (or inline), otherwise from kramdown's auto id (lower
case, punctuation removed, spaces to hyphens). Headings inside code fences are ignored.

## Conventions and pitfalls

- **Mask comments and strings before finding declarations.** Library header comments often have a
  line that starts with `parameter`, `code` or `define` ("…sex parameter for clinical use…"). A
  line-based regex then invents a declaration (a Parameter named `for`). The script blanks comments
  and string literals first; do the same in any hand-written generator.
- **Code systems may be unquoted.** `code "confirmed": 'confirmed' from ConditionVerificationStatusCodes`
  is valid CQL; a parser that requires `from "..."` silently drops those codes.
- **Collapse large overload sets.** FHIRHelpers has hundreds of `ToString` overloads (one per code
  type); listing them all buries the index. Show the first and the count.
- **Link to the Library page, or to a pinned tag.** IG Library pages have no line anchors, so link
  declarations to the library page. Use `declarationLink` with `{line}` only for libraries without
  an IG page (for example MADiE libraries, as the CMS QMD IG does), and pin it to a release tag or
  commit: line numbers on a branch drift. Never link published content to `build.fhir.org`.
- **Index only the shared libraries' declarations.** Test and example libraries are listed (or left
  out), not indexed: their definitions are test cases, not API.
- **The rule finds mentions, not meaning.** A section that names a library and calls a function of
  the same name from another library gets a link for both. Keep `maxDiscussed` small, review rows
  for common names (`active`, `relevantPeriod`), and prefer naming the library near each call in the
  pages over special-casing the generator.
- **Regenerate; don't edit.** The page begins with a do-not-edit comment. Hand edits are lost on the
  next run and make `--check` fail.
- **A reference page is informative.** It restates what the libraries define; give it the
  `informative` standards status, and don't add conformance language to it.

## Wiring

- `sushi-config.yaml` `pages:` (usually next to the other CQL artifact pages):

  ```yaml
    reference.md:
      extension:
      - url: http://hl7.org/fhir/StructureDefinition/structuredefinition-standards-status
        valueCode: informative
      title: Library Reference
  ```
- `input/includes/menu.xml`: `<li><a href="reference.html" class="item">Library Reference</a></li>`
  in the menu that lists the libraries.
- Link it from the home page's list of pages, and record it in the change log.

## Scripts

- [scripts/gen_library_reference.py](scripts/gen_library_reference.py): generates the page (`--init`,
  `--check`, `--report`).
- [scripts/test_library_reference.py](scripts/test_library_reference.py): pytest tests, using the
  synthetic IG in [scripts/testdata/ig/](scripts/testdata/ig/).
