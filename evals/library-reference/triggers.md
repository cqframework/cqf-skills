# library-reference Skill Trigger Prompts

Prompts for checking when the `library-reference` skill loads. Run each one in a fresh session with
the skill installed and no other instructions, and record whether the skill loaded.

## Should load the skill

1. Create a library and declaration index page for all the CQL libraries in this IG, like the CMS QMD reference page.
2. Regenerate reference.md now that I've added functions to ConditionCommon.
3. Add an alphabetical index of every function and expression our shared libraries define, with links to the patterns pages.
4. Which declarations in our CQL libraries are missing an @description?
5. Add a CI check that the library reference page is up to date.

## Should not load the skill

1. Generate the fhir-modelinfo.md page from our ModelInfo XML.
2. Write a FHIR Library resource for my CQL library.
3. What does `define fluent function` mean in CQL?
4. Why does the IG Publisher say my CQL source isn't associated with a library resource?
5. Write CQL for active conditions using QI-Core.

In the should-not list, prompt 1 belongs to `modelinfo-docs`, prompt 2 to `cql-ig`, prompt 3 to `cql`,
prompt 4 to `ig-publisher` and prompt 5 to `cql`.
