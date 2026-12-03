import ca.uhn.fhir.context.BaseRuntimeElementDefinition;
import ca.uhn.fhir.context.FhirContext;
import ca.uhn.fhir.repository.IRepository;
import java.nio.file.Path;
import java.util.List;
import org.hl7.fhir.instance.model.api.IBaseResource;
import org.hl7.fhir.instance.model.api.IPrimitiveType;
import org.hl7.fhir.r4.model.IdType;
import org.hl7.fhir.r4.model.Parameters;
import org.hl7.fhir.r4.model.Type;
import org.opencds.cqf.fhir.cql.EvaluationSettings;
import org.opencds.cqf.fhir.cql.engine.retrieve.RetrieveSettings;
import org.opencds.cqf.fhir.cr.CrSettings;
import org.opencds.cqf.fhir.cr.activitydefinition.ActivityDefinitionProcessor;
import org.opencds.cqf.fhir.cr.plandefinition.PlanDefinitionProcessor;
import org.opencds.cqf.fhir.utility.monad.Eithers;
import org.opencds.cqf.fhir.utility.repository.ig.IgRepository;

/**
 * Run $apply with clinical-reasoning against a folder in IG layout (input/resources, input/tests, input/vocabulary).
 * Usage: Apply ROOT plan|r5|activity ID SUBJECT [-p NAME=TYPE:VALUE]...
 *   -p passes a CQL parameter in the operation's parameters, for example -p "As Of=dateTime:2026-12-01".
 *      TYPE is any FHIR primitive type (dateTime, date, string, boolean, integer, decimal, code...).
 * Prints the result as JSON, or the exception if the operation throws.
 *
 * Two settings differ from the processors' defaults, both needed for a file repository:
 * - Value set retrieves are filtered in memory. By default the engine asks the repository to search
 *   by value set, which IgRepository can't do, so a retrieve such as [Condition: "Diabetes"] fails
 *   with "Only the NOT modifier is supported on tokens at this time".
 * - No separate data, content or terminology repository is passed. Passing the same repository again
 *   federates it with itself: every retrieve returns each resource twice.
 */
public class Apply {
    public static void main(String[] a) throws Exception {
        if (a.length < 4) {
            System.err.println("Usage: Apply ROOT plan|r5|activity ID SUBJECT [-p NAME=TYPE:VALUE]...");
            System.exit(2);
        }
        FhirContext ctx = FhirContext.forR4Cached();
        ctx.setValidationSupport(new ca.uhn.fhir.context.support.DefaultProfileValidationSupport(ctx));
        IgRepository repo = new IgRepository(ctx, Path.of(a[0]));
        String mode = a[1], id = a[2], subject = a[3];
        Parameters parameters;
        try {
            parameters = parameters(ctx, a);
        } catch (IllegalArgumentException | ca.uhn.fhir.parser.DataFormatException e) {
            System.err.println("Bad -p argument: " + e.getMessage());
            System.exit(2);
            return;
        }

        EvaluationSettings evaluation = EvaluationSettings.getDefault();
        evaluation.setRetrieveSettings(new RetrieveSettings()
                .setTerminologyParameterMode(RetrieveSettings.TERMINOLOGY_FILTER_MODE.FILTER_IN_MEMORY));
        CrSettings settings = CrSettings.getDefault().withEvaluationSettings(evaluation);

        IBaseResource out;
        try {
            switch (mode) {
                case "plan" -> out = new PlanDefinitionProcessor(repo, settings).apply(
                        Eithers.forMiddle3(new IdType("PlanDefinition", id)), subject,
                        null, null, null, null, null, null, null, null,
                        parameters, true, null, null, (IRepository) null, (IRepository) null, (IRepository) null);
                case "r5" -> out = new PlanDefinitionProcessor(repo, settings).applyR5(
                        Eithers.forMiddle3(new IdType("PlanDefinition", id)), List.of(subject),
                        null, null, null, null, null, null, null, null,
                        parameters, true, null, null, (IRepository) null, (IRepository) null, (IRepository) null);
                case "activity" -> out = new ActivityDefinitionProcessor(repo, settings).apply(
                        Eithers.forMiddle3(new IdType("ActivityDefinition", id)), subject,
                        null, null, null, null, null, null, null, null,
                        parameters, true, null, (IRepository) null, (IRepository) null, (IRepository) null);
                default -> throw new IllegalArgumentException(mode);
            }
        } catch (Exception e) {
            System.out.println("THROWS " + e.getClass().getSimpleName() + ": " + e.getMessage());
            return;
        }
        System.out.println(ctx.newJsonParser().setPrettyPrint(true).encodeResourceToString(out));
    }

    /** Builds Parameters from the -p NAME=TYPE:VALUE arguments after SUBJECT, or null if there are none. */
    static Parameters parameters(FhirContext ctx, String[] a) {
        Parameters parameters = new Parameters();
        for (int i = 4; i < a.length; i++) {
            if (!a[i].equals("-p") || i + 1 >= a.length) {
                throw new IllegalArgumentException("Expected -p NAME=TYPE:VALUE, found: " + a[i]);
            }
            String spec = a[++i];
            int eq = spec.indexOf('='), colon = spec.indexOf(':', eq + 1);
            if (eq < 1 || colon < 0) {
                throw new IllegalArgumentException("Expected NAME=TYPE:VALUE, found: " + spec);
            }
            String type = spec.substring(eq + 1, colon);
            BaseRuntimeElementDefinition<?> def = type.isEmpty() ? null : ctx.getElementDefinition(type);
            if (def == null || !(def.newInstance() instanceof IPrimitiveType<?>)) {
                throw new IllegalArgumentException("Not a FHIR primitive type: " + type);
            }
            IPrimitiveType<?> value = (IPrimitiveType<?>) def.newInstance();
            value.setValueAsString(spec.substring(colon + 1));
            parameters.addParameter().setName(spec.substring(0, eq)).setValue((Type) value);
        }
        return parameters.hasParameter() ? parameters : null;
    }
}
