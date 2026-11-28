# modelinfo-docs Skill Trigger Prompts

Prompts for checking when the `modelinfo-docs` skill loads. Run each one in a fresh session with the
skill installed and no other instructions, and record whether the skill loaded.

## Should load the skill

1. Generate the fhir-modelinfo.md page from input/modelinfo/fhir-modelinfo-4.0.1.xml.
2. Is the ModelInfo embedded in Library-FHIR-ModelInfo.json the same as the XML in input/cql?
3. Change the primary code path of Communication to topic in our ModelInfo.
4. Document the implicit conversions and context relationships defined in the USCore modelinfo.
5. Check that every conversionInfo in the FHIR ModelInfo has a matching FHIRHelpers function.
6. The ModelInfo page lists the wrong primary code paths. Can you regenerate it from the model?

## Should not load the skill

1. What does the `~` operator do for two Concepts in CQL?
2. Write a FHIR Library resource for my CQL library.
3. Configure ig.ini and path-binary for the IG Publisher.
4. Which US Core profile should I use for blood pressure?
5. Write a FSH profile of Observation with a required code binding.

In the should-not list, prompt 1 belongs to the `cql` skill, prompt 2 to `cql-ig`, prompt 3 to
`ig-publisher`, prompt 4 to `uscore` and prompt 5 to `fsh`.
