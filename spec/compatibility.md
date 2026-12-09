---
title: Compatibility
path: /spec/compatibility/
---

# Compatibility

Each new contract version is compared with the newest published version of the same major. Each
change is judged from the requestor's side, and **a change the checker isn't sure of is breaking**.

| Change | Class | Version | Notice |
| --- | --- | --- | --- |
| Add an optional field | Additive | Minor | No |
| Add an operation or event | Additive | Minor | No |
| Add an enum value | Additive | Minor | Yes: requestors are told |
| Loosen a constraint | Additive | Minor | No |
| Add a required input field | Breaking | Major | |
| Remove or rename a field, operation or event | Breaking | Major | |
| Change a type or format | Breaking | Major | |
| Tighten a constraint | Breaking | Major | |
| Change a must-understand field or its values | Breaking | Major | |
| Change descriptions only | None | Patch | No |

## Details

- **Constraints** are the bounds (`minLength`, `maximum`, `maxItems` and the like), `pattern`,
  `uniqueItems` and `additionalProperties`. On an operation's output or an event's payload,
  requestors read rather than write, so a looser constraint is additive with notice and a tighter
  one is additive.
- **How an operation is called** changing (its method, path, kind, hints or term) is breaking.
- **Vocabularies:** adding one is additive; dropping one or changing its version is breaking.
- **Descriptions** are `description`, `title`, `examples`, `example`, `$comment` and `deprecated`.
- **Anything else** that changes in a schema is breaking.

## What a breaking change needs

- A raised `major` in the [settings](/spec/settings/), on any interface.
- On a locked interface, a `migration` whose `removal_date` is at least `deprecation.window_days`
  away. The earlier major keeps answering until then.

## Deprecation

- Publishing a new major deprecates every earlier major still answering.
- Answers from a deprecated major carry `Deprecation: @<notice time>`
  ([RFC 9745](https://www.rfc-editor.org/rfc/rfc9745)) and `Sunset: <removal date>`
  ([RFC 8594](https://www.rfc-editor.org/rfc/rfc8594)).
- The removal date is never sooner than 90 days after the notice. The owner may push it later,
  never earlier.
- After the removal date, calls to that major answer 410 `version_retired`.

## Conformance

The [compatibility vectors](/spec/conformance/) apply one JSON Patch per table row to a base
contract. A conforming checker **must** answer each with the row's class, version part and notice.
