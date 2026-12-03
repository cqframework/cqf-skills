# Sources

Registry of every source the skill's resource files cite. Cite a claim inline as
`[src: ID locator]`:

- the rules, by path and lines in the base template's repository at the pinned commit:
  `[src: BASE2-1.0.0 AUTHOR-RULES.md:44]`;
- IG Publisher code the same way: `[src: PUB-3.0.9 …/templates/TemplateManager.java:487-608]` (a `…`
  elides the middle of a path; full paths are listed below);
- the FHIR core library, the same way: `[src: CORE-7.0.9 …/xml/XMLUtil.java:527-532]`;
- the probe runs: `[src: PROBES-2026-11-17 RESULTS.md §1]`, `[src: PROBES-2026-11-24 RESULTS.md §4]`,
  `[src: PROBES-2026-12-03 RESULTS.md §5]`.

| ID | Kind | Status | Version | Pinned locator | Published URL | Local copy | Retrieved |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BASE2-1.0.0 | guide | n/a | The 16-rule `AUTHOR-RULES.md` ("Rules for authors of trusted IG templates", dated Nov 20, 2026) in HL7/ig-template-base2, the source of `fhir2.base.template`. Commit 132dfeb (2026-11-30), whose `AUTHOR-RULES.md`, `config.json` and `scripts/onLoad.xslt` are the same as in the `fhir2.base.template#1.0.0` package (2026-12-02). The rules were last changed in 2d36135 (2026-11-19) | HL7/ig-template-base2@132dfeb7ba11a6e1d4f23425f01ead12a6e27f65 | <https://github.com/HL7/ig-template-base2/blob/main/AUTHOR-RULES.md> | none (the fetch script caches a clone) | 2026-12-03 |
| PUB-3.0.9 | implementation-source | n/a | HL7 FHIR IG Publisher 3.0.9 (2026-12-03), commit 38ebb47. The rules were in this repository as `trusted-template-rules.md` (12 rules at 4e7325f, 14 at 3.0.5) until it was deleted on 2026-11-30 (23ace7f) | HL7/fhir-ig-publisher@38ebb4747eecdc2a8d620d28a091625e1ccd7846 | <https://github.com/HL7/fhir-ig-publisher/tree/3.0.9> | none (the fetch script caches a clone) | 2026-12-03 |
| CORE-7.0.9 | implementation-source | n/a | org.hl7.fhir.core 7.0.9, the core library IG Publisher 3.0.9 uses; it brings Saxon-HE 13.0 | hapifhir/org.hl7.fhir.core@9fbe4d18dbb8e00d43c7734bcc7f29d462ede4fb | <https://github.com/hapifhir/org.hl7.fhir.core/tree/7.0.9> | none (the fetch script caches a clone) | 2026-12-03 |
| PROBES-2026-11-17 | observed-behavior | n/a | Ant 1.10.18 (the publisher's version) and OpenJDK 21.0.9's XSLT processor, set up as the publisher at 4e7325f sets them up | `resources/probes/2026-11-17/` | none | `resources/probes/2026-11-17/` | 2026-11-17 |
| PROBES-2026-11-24 | observed-behavior | n/a | Saxon-HE 13.0 on OpenJDK 21.0.9, set up as IG Publisher 3.0.5 runs a pre-process transform | `resources/probes/2026-11-24/` | none | `resources/probes/2026-11-24/` | 2026-11-24 |
| PROBES-2026-12-03 | observed-behavior | n/a | Ant 1.10.18 (still the publisher's version at 3.0.9) and OpenJDK 21.0.13.1's XSLT processor: a backslash in a value written to a properties file | `resources/probes/2026-12-03/` | none | `resources/probes/2026-12-03/` | 2026-12-03 |

## Reading a citation

| Source | URL |
| --- | --- |
| BASE2-1.0.0 | `https://github.com/HL7/ig-template-base2/blob/132dfeb7ba11a6e1d4f23425f01ead12a6e27f65/<path>#L<a>-L<b>` |
| PUB-3.0.9 | `https://github.com/HL7/fhir-ig-publisher/blob/3.0.9/<path>#L<a>-L<b>` |
| CORE-7.0.9 | `https://github.com/hapifhir/org.hl7.fhir.core/blob/7.0.9/<path>#L<a>-L<b>` |

For a newer publisher, read the same file on `master` or at its release tag and find the code by its
content near the cited lines. The rules file is at the root of HL7/ig-template-base2; read it on `main`.

**Cited files.** The full paths behind each `…`:

| Source | Path |
| --- | --- |
| BASE2 | `AUTHOR-RULES.md` |
| PUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/templates/TemplateManager.java` |
| PUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/templates/Template.java` |
| PUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/templates/TrustedTemplates.java` |
| PUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/publisher/PublisherGenerator.java` |
| PUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/publisher/Publisher.java` |
| PUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/publisher/PublisherIGLoader.java` |
| PUB | `org.hl7.fhir.publisher.core/src/main/java/org/hl7/fhir/igtools/publisher/XSLTransformer.java` |
| PUB | `pom.xml` |
| CORE | `pom.xml` |
| CORE | `org.hl7.fhir.utilities/src/main/java/org/hl7/fhir/utilities/xml/XMLUtil.java` |
