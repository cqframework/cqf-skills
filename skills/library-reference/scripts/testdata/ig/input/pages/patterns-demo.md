This topic describes the demo patterns, using [DemoCommon](Library-DemoCommon.html).

### Clinical Status
{: #demo-clinical-status}

Use `isActive()` to test a single condition, and the "Active Conditions" expression for a list.
The status may be active, or resolved (for example).

### Relating `Elements` to Encounters

```cql
// ### Not a heading
define "Related": DemoElements."Claim Item" I where I.isRelatedTo(E)
```

Use the "Measurement Period" parameter, and `toText()` to convert values.
