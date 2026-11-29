/*
@description: Common declarations for the synthetic demo IG
@comment: This header mentions keywords at the start of lines:
parameter for clinical use, and
define "Not A Declaration": which the generator must ignore.
*/
library DemoCommon version '1.2.0'

using FHIR version '4.0.1'

include FHIRHelpers version '4.0.1'

codesystem "DemoCodes": 'http://example.org/CodeSystem/demo'
codesystem private "HiddenCodes": 'http://example.org/CodeSystem/hidden'
valueset "Demo Conditions": 'http://example.org/ValueSet/demo-conditions'

// define "Commented Out": true
code "active": 'active' from "DemoCodes" display 'Active'
code "inactive": 'inactive' from DemoCodes

/*
@description: The period of interest
*/
parameter "Measurement Period" Interval<DateTime> default Interval[@2026-01-01, @2027-01-01)

context Patient

/*
@description: Returns true if the given condition is active
*/
define fluent function isActive(condition FHIR.Condition):
  condition.clinicalStatus ~ "active"

/*
@description: Returns the active conditions in the given list
*/
define fluent function active(conditions List<FHIR.Condition>):
  conditions C where C.isActive()

define fluent function active(observations List<FHIR.Observation>):
  observations O where O.status = 'final'

define private function hidden(value String):
  value

define function toText(value FHIR.string): value.value
define function toText(value FHIR.code): value.value
define function toText(value FHIR.uri): value.value
define function toText(value FHIR.id): value.value

/*
@description: Normalizes a timing choice to an interval
@deprecated: Use toInterval instead
*/
define fluent function normalize(choice Choice<FHIR.date, FHIR.dateTime, FHIR.Period, FHIR.Timing, FHIR.instant, FHIR.string, FHIR.Age, FHIR.Range, FHIR.Duration>):
  null

/*
@description: Relates a flattened element
to an encounter
*/
define fluent function isRelatedTo(
  element Tuple { id String, period Interval<DateTime> },
  encounter FHIR.Encounter
):
  element.period during encounter.period

define "Active Conditions":
  [Condition] C where C.isActive() and C.code.text = 'define "Fake": 1'

define private "Hidden Expression":
  true

define _Internal:
  1
