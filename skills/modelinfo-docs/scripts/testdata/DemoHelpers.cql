/*
Synthetic helper library for testing the modelinfo-docs scripts. Not a real library: the function bodies
are placeholders, and the file is only scanned for function signatures.
*/
library DemoHelpers version '1.0.0'

using Demo version '1.0.0'

define function ToString(value string): value.value

define function ToString(value ObservationStatus): value.value

define function ToInteger(value integer): value.value

define function ToDate(value date): value.value

define function ToQuantity(quantity Quantity): null

define function ToConcept(concept CodeableConcept): null

define function ToCalendarUnit(unit String): unit
