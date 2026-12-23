# Probe results, 2026-12-22

Whether `=`, `~`, `!=` and the ordering operators normalize timezone offsets when both DateTimes
stop at day precision, and what the precision operators do with the same values.

## Method

- Library: `testDayOffsetNormalization.cql`, literals only (no model, no data).
- cqframework: run with cql-mcp `cql_execute` through cql-language-server 5.2.0 (translator and
  engine 5.9.0), with the language server's options (`signatureLevel="All"`). The evaluation offset
  is the machine's, `-07:00` (`EvalOffset`).
- cql-execution 3.3.2 (the version fqm-execution 1.8.6 uses): the same expressions as ELM `Equal`,
  `Equivalent`, `Not`, `Less`, `LessOrEqual`, `Greater`, `GreaterOrEqual`, `SameAs` and `After` of
  two `DateTime` literals, matching the 5.9.0 translator's ELM, run with
  `Executor.exec(patientSource, DateTime.fromJSDate(new Date(), offset))` at offsets `0`, `-7` and
  `+9`. It gave the same results at all three.

## Results

"Expected" reads the comparison precision as the precision the operator requests (millisecond when
none is given); see [datetime.md](../../datetime.md#normalisation-when-the-requested-precision-is-hours-or-finer).
`@2026-01-01T+12:00` and `@2025-12-31T-12:00` both start at 2025-12-31T12:00Z, so normalized to any
offset they are the same day.

| Define | CQL | Expected | Engine 5.9.0 | cql-execution 3.3.2 |
| --- | --- | --- | --- | --- |
| `SameInstantsEq` | `@2026-01-01T+12:00 = @2025-12-31T-12:00` | `true` | `false` | `true` |
| `SameInstantsEqRev` | `@2025-12-31T-12:00 = @2026-01-01T+12:00` | `true` | `false` | `true` |
| `SameInstantsEquiv` | `@2026-01-01T+12:00 ~ @2025-12-31T-12:00` | `true` | `false` | `true` |
| `SameInstantsNotEq` | `@2026-01-01T+12:00 != @2025-12-31T-12:00` | `false` | `true` | `false` |
| `SameInstantsLess` | `@2026-01-01T+12:00 < @2025-12-31T-12:00` | `false` | `false` | `false` |
| `SameInstantsLessEq` | `@2026-01-01T+12:00 <= @2025-12-31T-12:00` | `true` | `false` | `true` |
| `SameInstantsGreater` | `@2026-01-01T+12:00 > @2025-12-31T-12:00` | `false` | `true` | `false` |
| `SameInstantsGreaterEq` | `@2026-01-01T+12:00 >= @2025-12-31T-12:00` | `true` | `true` | `true` |
| `SameInstantsSameDay` | `@2026-01-01T+12:00 same day as @2025-12-31T-12:00` | `false` | `false` | `false` |
| `SameInstantsAfterDay` | `@2026-01-01T+12:00 after day of @2025-12-31T-12:00` | `true` | `true` | `true` |
| `SameDateFarEq` | `@2026-01-01T+12:00 = @2026-01-01T-12:00` | `false` | `true` | `false` |
| `DayApartEq` | `@2026-01-01T+14:00 = @2026-01-01T-12:00` | `false` | `true` | `false` |
| `SameDateFarSameDay` | `@2026-01-01T+12:00 same day as @2026-01-01T-12:00` | `true` | `true` | `true` |
| `NearEq` | `@2026-01-01T-07:00 = @2026-01-01T+00:00` | `true` at offset `0`, `false` at `-7` | `true` | `false` |
| `NearEqRev` | `@2026-01-01T+00:00 = @2026-01-01T-07:00` | `true` at offset `0`, `false` at `-7` | `true` | `true` |
| `HourSameInstantEq` | `@2026-01-01T00+12:00 = @2025-12-31T00-12:00` | `true` | `true` | `true` |

- The engine compares day-precision values as written with every operator: it normalizes only when
  the values have an hour. `DateTime.compare` passes the values' own precision to
  `compareToPrecision`, and `getNormalized` converts only at a precision finer than day
  (`engine/src/commonMain/kotlin/org/opencds/cqf/cql/engine/runtime/DateTime.kt:236-314` at
  `v5.9.0`). Reported as cqframework/clinical_quality_language#2034.
- cql-execution normalizes, but converts the second operand to the first operand's offset rather
  than the evaluation offset, so `NearEq` and `NearEqRev` differ and its results don't change with
  the evaluation offset. Reported as cqframework/cql-execution#440.
- Both engines normalize to the first operand's offset, not the evaluation offset. For values with
  an hour this seldom changes the result; for day-precision values it can (`NearEq`).
