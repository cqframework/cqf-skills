library DemoElements version '1.2.0'

using FHIR version '4.0.1'

include DemoCommon version '1.2.0'

context Patient

/*
@description: Each item of each claim, flattened
*/
define "Claim Item":
  [Claim] C return C.item

define function ToWidget(value String): value
