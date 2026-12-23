# Probe results, 2026-12-19

Re-runs every library of the [2026-10-22](../2026-10-22/RESULTS.md) and
[2026-11-14](../2026-11-14/RESULTS.md) records on six releases of the cqframework translator and
engine, to see what changed up to **5.9.0** (released 2026-12-14).

## Method

The harness is the 2026-11-14 one, unchanged (`harness/Probe.java`, `harness/Elm.java`); only the
version in `harness/pom.xml` was changed for each run. It translates each library with the
translator's default options, prints every error and warning with its line, then evaluates each
expression definition (FHIR R4 model resolver, no data, no terminology).

- Versions run: 5.4.0, 5.5.0, 5.6.1, 5.7.0, 5.8.0 and 5.9.0 (`org.cqframework:cql-to-elm-jvm`,
  `engine-jvm`, `engine-fhir`, `elm-fhir`, `quick`, from Maven Central). 5.6.0 was not run; 5.6.1
  is its patch release.
- Libraries: all 156 `.cql` files of both records, in one folder, run in one call per version:
  `mvn -q compile dependency:build-classpath -Dmdep.outputFile=cp.txt`, then
  `java -cp "target/classes;<cp.txt>" Probe <folder> <library names>`. Java 21, Maven 3.9.11.
- Configuration: translator defaults (`signatureLevel="Overloads"`, list promotion and demotion
  disabled). The 2026-10-22 record was made through a language server with
  `signatureLevel="All"`, so compare versions within this record, not with that one's outputs.
- Every version compiled and ran (exit 0).

Files:

- `out-5.4.0.txt` and `out-5.9.0.txt`: the full output for the first and last version.
- `changes.txt`: every expression (or a library's diagnostics, `_diag`) whose output differs
  between any two versions, with the value at each version. Differences only in the order in which
  a FHIR value prints its fields are left out (below).

## Summary

26 libraries changed. One change appears in 5.5.0, one in 5.6.1, and the rest in 5.9.0; 5.7.0 and
5.8.0 changed nothing these probes see. The skill's gotchas that these changes fix are marked in
their **Affects** lines. Every other result is the same on all six versions.

## Choice overloads

Translator change, 5.9.0 (#2003: a choice whose components all derive from a type is that type).

| Library | Expression | 5.4.0 to 5.8.0 | 5.9.0 |
| --- | --- | --- | --- |
| `testChoiceSupertypeOnly` | only `f(FHIR.DomainResource)`, called on `Choice<FHIR.Condition, FHIR.AllergyIntolerance>` | `Could not resolve call to operator f with signature (choice<FHIR.AllergyIntolerance,FHIR.Condition>)` | compiles |
| `testChoiceSubtypeRuntime` | `Cond` (`f(AllergyIntolerance)` and `f(DomainResource)`) | `'null-allergy'` | `'domain'` |
| | `Allergy` | `'allergy'` | `'domain'` |
| | `BareCond` | `'domain'` | `'domain'` |

Unchanged on all six: `testChoiceOneExact` (`Str` = `'null-int'`), `testChoiceTwoExact` (the
ambiguity error), `testChoiceConvertible` (`Str` = `'null-dec'`), `testChoiceAny` (`'any'`) and
`testTqAnyVsChoiceOverload` (`'choice'`).

## Matches

Engine change, 5.9.0: partial matching.

| Library | Expression | 5.4.0 to 5.8.0 | 5.9.0 |
| --- | --- | --- | --- |
| `testMatchesPartial` | `Matches('abc', 'b')` | `false` | `true` |
| | `Matches('abc1def', '\\d')` | `false` | `true` |
| | `Matches('1,2three', '\\w+')` | `false` | `true` |
| | `Matches('abc1def', '.*\\d.*')` | `true` | `true` |
| | `Matches('abc1def', '^\\d$')` | `false` | `false` |
| `testBlankMatches` | `Matches(' a ', '\\s*')` | `false` | `true` |
| | `Matches(' a ', '^\\s*$')` | `false` | `false` |

## Seconds and milliseconds

Engine change, 5.9.0: seconds and milliseconds compare as one precision.

| Library | Expression | 5.4.0 to 5.8.0 | 5.9.0 |
| --- | --- | --- | --- |
| `testDtPrecision` | `@2024-11-15T12:30:00.0Z = @2024-11-15T12:30:00Z` | `null` | `true` |
| `testDtMsWorkaround` | the same pair | `null` | `true` |
| | the same pair with `~` | `false` | `true` |
| `testDtFollowup` | `@2024-11-15T12:30:00.0 = @2024-11-15T12:30:00` | `null` | `true` |
| | `@2024-11-15T12:30:00.5 = @2024-11-15T12:30:00` | `null` | `false` |
| | `@2024-11-15T12:30:00.5 = @2024-11-14T12:30` | `false` | `false` |

## Calendar units

Engine change, 5.9.0: calendar keywords convert in quantity comparison.

| Library | Expression | 5.4.0 to 5.8.0 | 5.9.0 |
| --- | --- | --- | --- |
| `testDtUnits` | `1 year = 12 months` | `null` | `true` |
| | `1 day = 24 hours` | `null` | `true` |
| | `1 month ~ 30 days` | `false` | `true` |
| | `1 month = 30 days` | `null` | `null` |
| `testDtUnitWorkaround` | `1 year = 12 months`, `1 day = 24 hours` | `null` | `true` |

`@2026-01-01 + 30 'd'` (`testDtAddUcumDays`) is still a run-time error on 5.9.0.

## Months between

Engine change, 5.9.0.

| Library | Expression | 5.4.0 to 5.8.0 | 5.9.0 |
| --- | --- | --- | --- |
| `testHoMonths` | `months between @2026-01-31 and @2026-02-28` | `0` | `1` |
| | `difference in months between @2026-01-31 and @2026-02-28` | `1` | `1` |

## Combine

Engine change, 5.9.0: null elements and a null separator are ignored.

| Library | Expression | 5.4.0 to 5.8.0 | 5.9.0 |
| --- | --- | --- | --- |
| `testHoCombine` | `Combine({ 'a', null, 'b' }, '-')` | `null` | `'a-b'` |
| | `Combine({ 'a', null, 'b' })` | `null` | `'ab'` |
| | `Combine({ 'a', 'b' }, null as String)` | `null` | `'ab'` |
| | `Combine({ 'a', null, 'b' }, null)` | `null` | `'ab'` |
| `testHoCombineWa` | `Control`: `Combine(L, '-')`, `L` = `{ 'a', null, 'b' }` | `null` | `'a-b'` |

## Both bounds null

Engine change, 5.9.0: `Interval[null, null]` is an interval, with the point type the ELM declares.

| Library | Expression | 5.4.0 to 5.8.0 | 5.9.0 |
| --- | --- | --- | --- |
| `testIvSuiteDisputes` | `Interval[null, null]` | `null` | `Interval[null, null]` |
| | `5 in Interval[null, null]` | `false` | `true` |
| | `5 in Interval(null, null)` | `false` | `null` |
| | `collapse { Interval(null, null) }` | `{}` | `{ Interval(null, null) }` |
| | `Interval[null, null] overlaps`, `starts`, `union` with `Interval[1, 10]` | `null` | `null` |
| `testIvTypedMax` | `Interval[null as Integer, null as Integer]` | `null` | `Interval[null, null]` |
| | `5 in` it | `false` | `true` |
| | `5 in Interval(null as Integer, null as Integer)` | `false` | `null` |
| | `overlaps Interval[1, 10]` | `null` | `true` |
| | `starts Interval[1, 10]` | `null` | `false` |
| | `union Interval[1, 10]` | `null` | `Interval[-2147483648, 2147483647]` |
| | `start of` it | `null` | `-2147483648` |
| | `start of Interval[null, null]` | `null` | `null` |
| `testIvPointFromMax` | `point from Interval[null, null]` | `null` | error: `Cannot perform PointFrom operation on intervals that are not unit intervals.` |
| `testIvPointFromTypedMax` | the same, typed | `null` | the same error |
| `testWaMaxInterval` | `5 in Interval[null as Integer, null as Integer]` | `false` | `true` |

## Null bounds and is

Engine change in 5.5.0 (one null bound) and 5.9.0 (two).

| Library | Expression | 5.4.0 | 5.5.0 to 5.8.0 | 5.9.0 |
| --- | --- | --- | --- | --- |
| `testTqIntervalNullBoundIs` | `Interval[1, null] is Interval<Integer>` | `false` | `true` | `true` |
| | `Interval[1, null) is Interval<Integer>` | `false` | `true` | `true` |
| | `Interval[null as Integer, null as Integer] is Interval<Integer>` | `false` | `false` | `true` |
| `testTqWaIntervalLow` | `Interval[1, null] is Interval<Integer>` | `false` | `true` | `true` |

## Overflow

Engine change, 5.9.0: Integer and Long overflow is null.

| Library | Expression | 5.4.0 to 5.8.0 | 5.9.0 |
| --- | --- | --- | --- |
| `testNlOverflow` | `2147483647 + 1`, `(maximum Integer) + 1` | `-2147483648` | `null` |
| | `-2147483648 - 1` | `2147483647` | `null` |
| | `2147483647 * 2` | `-2` | `null` |
| | `9223372036854775807L + 1L` | `-9223372036854775808L` | `null` |
| `testNlArith` | `2147483647 + 1` | `-2147483648` | `null` |
| `testWaOverflow2` | `2147483647 + 1`, `Sum({ 2147483647, 1 })` | `-2147483648` | `null` |

## Tuple equality

Engine change, 5.9.0: tuple `=` is a conjunction.

| Library | Expression | 5.4.0 to 5.8.0 | 5.9.0 |
| --- | --- | --- | --- |
| `testNlEquality` | `Tuple { x: 1, y: 1 } = Tuple { x: null, y: 2 }` | `null` | `false` |
| | `Tuple { x: 1, y: 1 } = Tuple { x: null, y: 1 }` | `null` | `null` |
| | `Tuple { x: 1, y: null } = Tuple { x: 1, y: null }` | `true` | `true` |

## Mixed Date and DateTime bounds

Engine change, 5.9.0: an interval is rejected only when its start is known to be after its end.
The machine was at offset `-07:00`.

| Library | Expression | 5.4.0 to 5.8.0 | 5.9.0 |
| --- | --- | --- | --- |
| `testTqIntervalMixedDate` | `Interval[@2026-01-01, @2026-01-02T00:00:00Z]` | `Invalid Interval - the ending boundary (@2026-01-02T00:00:00) must be greater than or equal to the starting boundary (@2026-01-01).` | `Interval[@2026-01-01, @2026-01-02T00:00:00]` |
| `testTqIntervalMixedDateLocal` | `Interval[@2026-01-01, @2026-01-02T00:00:00-04:00]` | the same error | `Interval[@2026-01-01, @2026-01-02T00:00:00]` |

`@2026-01-01 <= @2026-01-02T00:00:00Z` is `null` on all six. `Interval[1, 1)` still raises the
invalid-interval error, with the same message.

## Backbone element type names

Model change, 5.6.1 (5.6.0 was not run): `testBackboneId` prints an Observation component as
`FHIR.Observation.Component`, where 5.4.0 and 5.5.0 print `FHIR.ObservationComponentComponent`. The
values are the same.

## Order-only differences

In `testFhirEmptyString`, `testMdWindowFhir`, `testMdWindowQuoted`, `testQcCategory` and
`testQcIsRuntime`, the 5.9.0 output prints `extension: null` at a different place among a FHIR
value's fields. The values are the same; `changes.txt` leaves these out.
