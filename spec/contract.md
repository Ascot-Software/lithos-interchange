---
title: Contract
path: /spec/contract/
---

# Contract

A contract lists what an interface offers: operations requestors call and events the receiver
sends, each with self-contained JSON Schemas. A receiver publishes a new contract version with each
change; the [compatibility rules](/spec/compatibility/) say which part of the version moves.

- **Schema:** [`contract.schema.json`](/schemas/v1/contract.schema.json)

```json
{
  "contract": "crm-lists",
  "version": "2.1.0",
  "compatibility": "BACKWARD_TRANSITIVE",
  "vocabulary": ["marketing@1.0", "party@1.0"],
  "operations": [
    {
      "name": "lead.upsert",
      "kind": "command",
      "method": "POST",
      "path": "/ix/v2/leads",
      "input": { "type": "object", "properties": { "email": { "type": "string", "x-term": "party@1.0#ContactPoint.email" } } },
      "output": { "type": "object" },
      "term": "marketing@1.0#Lead",
      "hints": { "idempotent": true, "destructive": false, "readOnly": false }
    }
  ],
  "events": [{ "name": "lead.updated", "payload": { "type": "object" } }],
  "must_understand": [{ "path": "consent.email", "values": ["opted_out"] }],
  "errors": [{ "code": "version_retired" }, { "code": "must_understand_violation" }, { "code": "proposal_created" }]
}
```

## Fields

| Field | Rule |
| --- | --- |
| `contract` | The interface's id. |
| `version` | `MAJOR.MINOR.PATCH`. |
| `compatibility` | `BACKWARD_TRANSITIVE`: each version answers requestors built against any earlier version of the same major. `BACKWARD`: against the previous version. `NONE`: no promise. |
| `vocabulary` | The [vocabularies](/vocab/) its terms come from. |
| `operations[].name` | Unique within the contract, dotted lowercase words such as `lead.upsert`. |
| `operations[].kind` | `command` changes data; `query` only reads it. |
| `operations[].method`, `path` | The HTTP method and the path the receiver answers on, under `/ix/v<major>/`. |
| `operations[].input`, `output` | JSON Schema 2020-12 for the request and response bodies. |
| `operations[].term` | Optional. The vocabulary class the operation works on. |
| `operations[].hints` | `readOnly`, `destructive`, `idempotent`. `readOnly` never pairs with either of the others. |
| `events[].name`, `payload` | An event the receiver sends, and the schema of its body. `proposal.decided` and `held_call.settled` are reserved for the platform. |
| `must_understand` | Fields a requestor **must** carry, each a path into some schema, optionally limited to listed values. |
| `errors` | The error codes the interface answers with. |

## Schemas

- **Self-contained:** every `$ref` **must** resolve inside the schema it appears in, such as
  `#/$defs/Lead`. Contracts never point at other documents.
- **Terms:** a property **may** name a vocabulary term with `x-term`, such as
  `party@1.0#ContactPoint.email`. Terms are hints for whoever proposes a mapping; they never change
  what a schema accepts.

## Standard errors

| Code | HTTP status | When |
| --- | --- | --- |
| `version_retired` | 410 | The call is for a major past its removal date. |
| `must_understand_violation` | 422 | The message would drop a must-understand field or value. |
| `proposal_created` | 202 | The receiver held a write for a person to review instead of applying it. |

The code travels in the JSON body as `{ "code": "<code>", ... }`.

## Validation

A conforming validator **must** refuse a contract that doesn't match the schema, and also:

- two operations or two events with the same name, or an event named `proposal.decided` or
  `held_call.settled`;
- an operation path that isn't under `/ix/v<major>/` for the contract's major;
- `readOnly` paired with `destructive` or `idempotent`;
- a `$ref` that doesn't resolve inside its own schema, including through a language's built-in
  object members such as `constructor`;
- a must-understand path that names no field in any operation's input or output or any event's
  payload, or a listed value that field can't take.
