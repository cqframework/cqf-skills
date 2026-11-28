This topic documents the content of the Demo ModelInfo (version 1.0.0), including the retrievable types it defines, the implicit conversions it declares, the contexts it supports and the context relationships defined for each retrievable type, and the non-retrievable types it defines.

> NOTE: The tables in this topic are generated from the ModelInfo, and are provided for reference. The ModelInfo itself is the normative source for this information.

### Retrievable Types
{: #retrievable-types}

Retrievable types are the types that can be the subject of a retrieve expression in CQL. The following table lists the retrievable types defined in the ModelInfo, together with the base type, label, and primary code path established for each. The primary code path is the path used for terminology filtering when a retrieve does not specify a code path; where no primary code path is defined, a retrieve of that type must specify a code path in order to use a terminology filter.

|Class Name|Base Type|Label|Primary Code Path|
|---|---|---|---|
|`Demo.Observation`|`Demo.Resource`|Observation|`category`|
|`Demo.Patient`|`Demo.Resource`|Patient||
{: .grid}

### Implicit Conversions
{: #implicit-conversions}

The ModelInfo declares implicit conversions from model types to CQL System types, so that model-typed values can be used directly in CQL expressions that expect CQL System types. Each conversion is performed by invoking the identified function in the DemoHelpers library, so libraries that make use of these conversions must include it. The following table lists the implicit conversions declared in the ModelInfo:

|From Type|To Type|Conversion Function|
|---|---|---|
|`Demo.CodeableConcept`|`System.Concept`|`DemoHelpers.ToConcept`|
|`Demo.date`|`System.Date`|`DemoHelpers.ToDate`|
|`Demo.integer`|`System.Integer`|`DemoHelpers.ToInteger`|
|`Demo.Quantity`|`System.Quantity`|`DemoHelpers.ToQuantity`|
|`Demo.string`|`System.String`|`DemoHelpers.ToString`|
|Each of the [Code Types](#code-types)|`System.String`|`DemoHelpers.ToString`|
{: .grid}

Because a conversion declared for a type also applies to the types derived from it, the following types are converted using the conversion of their base type: `Demo.positiveInt` (derived from `Demo.integer`); `Demo.Age` (derived from `Demo.Quantity`); `Demo.code` (derived from `Demo.string`).

### Contexts
{: #contexts}

The following table lists the contexts defined in the ModelInfo. The context of a CQL library is established with a `context` declaration.

|Context|Context Type|Key Element|Birth Date Element|
|---|---|---|---|
|Patient|`Demo.Patient`|`id`|`birthDate.value`|
|Practitioner|`Demo.Practitioner`|`id`||
{: .grid}

#### Context Relationships
{: #context-relationships}

Context relationships define how a retrievable type is related to each context, and are used to restrict the results of a retrieve to the data associated with the current context. The following table lists, for each retrievable type that defines context relationships, the element(s) that relate the type to each context.

|Class Name|Patient|Practitioner|
|---|---|---|
|`Demo.Observation`|`subject`|`performer`|
{: .grid}

### Non-Retrievable Types
{: #non-retrievable-types}

Non-retrievable types cannot be the subject of a retrieve expression, but may be used as the types of elements, and as the types of values in CQL expressions.

#### Data Types
{: #data-types}

The following table lists the primitive, complex, and abstract types defined in the ModelInfo:

|Class Name|Base Type|Label|
|---|---|---|
|`Demo.Age`|`Demo.Quantity`||
|`Demo.code`|`Demo.string`||
|`Demo.CodeableConcept`|`Demo.Element`||
|`Demo.date`|`Demo.Element`||
|`Demo.Element`|`System.Any`||
|`Demo.integer`|`Demo.Element`||
|`Demo.positiveInt`|`Demo.integer`||
|`Demo.Quantity`|`Demo.Element`||
|`Demo.Resource`|`System.Any`|Resource|
|`Demo.string`|`Demo.Element`||
{: .grid}

#### Backbone Elements
{: #backbone-elements}

The following table lists the types defined for backbone elements. These types are named by the path of the backbone element within its containing type:

|Class Name|Base Type|Label|
|---|---|---|
|`Demo.Observation.Component`|`Demo.Element`||
{: .grid}

#### Code Types
{: #code-types}

The following table lists the types defined for code-valued elements with required bindings. Each of these types is implicitly converted to a `System.String` (see [Implicit Conversions](#implicit-conversions)):

|Class Name|Base Type|Label|
|---|---|---|
|`Demo.ObservationStatus`|`Demo.Element`||
{: .grid}
