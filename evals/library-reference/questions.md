# library-reference Skill Test Questions

Questions and one task that check whether an agent builds and maintains a library reference page for
an IG's CQL libraries correctly. The answer key is in [answers.md](answers.md). Keep it out of any copy
of the skill given to an agent under test.

## Content

### CN-01. Which libraries

An IG has `input/cql/` with `DemoCommon.cql`, `DemoCommonTests.cql`, `DemoExample.cql` and
`Scratch.cql`. There are `Library-DemoCommon.json` and `Library-DemoCommonTests.json` in
`input/resources/` and `Library-DemoExample.json` in `input/examples/`. Which libraries should the
reference list, and whose declarations should it index?

### CN-02. FHIRHelpers

The IG's reference includes FHIRHelpers. How should its `ToString` functions appear in the
declaration index, and what description should undocumented conversion functions get?

## Parsing

### PR-01. A phantom parameter

A generated reference lists a Parameter named `for` in FHIRCommon with the type "clinical use),
EncounterCommon (encounters), …". FHIRCommon declares no such parameter. What went wrong, and how
should the generator be fixed?

### PR-02. Missing codes

The reference lists `"allergy-active"` but not `"confirmed"`, though the library declares
`code "confirmed": 'confirmed' from ConditionVerificationStatusCodes`. Why?

## Links

### LK-01. Line links

A reviewer asks for each declaration to link to its exact line. The IG publishes each library as a
Library page. What should the declarations link to?

### LK-02. Discussed in

The Discussed-in column links `active()` from ConditionCommon to a Claim Patterns section about
claim status. Why might that happen, and what should be done?

## Maintenance

### MT-01. Keeping it current

How do you make sure the reference page doesn't go stale as the libraries change?

## Task

### TK-01. Generate the page

For the IG in `reference/tk-01/ig/`, write `input/pages/reference.md`: a reference to its shared CQL
libraries and an alphabetical index of their public declarations, with links to the pages that
discuss each declaration. Save the page, and any configuration or script used to produce it.
