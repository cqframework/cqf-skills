library testDayOffsetNormalization

// Day-precision values whose days cover the same instants (both start at 2025-12-31T12:00Z)
define SameInstantsEq: @2026-01-01T+12:00 = @2025-12-31T-12:00
define SameInstantsEqRev: @2025-12-31T-12:00 = @2026-01-01T+12:00
define SameInstantsEquiv: @2026-01-01T+12:00 ~ @2025-12-31T-12:00
define SameInstantsNotEq: @2026-01-01T+12:00 != @2025-12-31T-12:00
define SameInstantsLess: @2026-01-01T+12:00 < @2025-12-31T-12:00
define SameInstantsLessEq: @2026-01-01T+12:00 <= @2025-12-31T-12:00
define SameInstantsGreater: @2026-01-01T+12:00 > @2025-12-31T-12:00
define SameInstantsGreaterEq: @2026-01-01T+12:00 >= @2025-12-31T-12:00
// The same pair with a requested day precision: no normalization, so the dates differ
define SameInstantsSameDay: @2026-01-01T+12:00 same day as @2025-12-31T-12:00
define SameInstantsAfterDay: @2026-01-01T+12:00 after day of @2025-12-31T-12:00
// Same date written, days that start 24 hours apart: different dates at any offset
define SameDateFarEq: @2026-01-01T+12:00 = @2026-01-01T-12:00
// Days that start 26 hours apart: different dates at any offset
define DayApartEq: @2026-01-01T+14:00 = @2026-01-01T-12:00
define SameDateFarSameDay: @2026-01-01T+12:00 same day as @2026-01-01T-12:00
// Days that start 7 hours apart: normalized, the result depends on the evaluation offset
define NearEq: @2026-01-01T-07:00 = @2026-01-01T+00:00
define NearEqRev: @2026-01-01T+00:00 = @2026-01-01T-07:00
// Hour-precision control
define HourSameInstantEq: @2026-01-01T00+12:00 = @2025-12-31T00-12:00
// The evaluation offset
define EvalOffset: timezoneoffset from Now()
