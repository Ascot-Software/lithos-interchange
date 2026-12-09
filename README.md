# Lithos Interchange

The open standard Lithos apps use to share data with each other: the card extension, the contract
format, the vocabulary and the compatibility rules, with a conformance suite other platforms can
run. Licensed under [Apache-2.0](LICENSE). The spec lives at
[interchange.lithoscloud.com](https://interchange.lithoscloud.com).

## The vocabulary

Shared terms two apps can agree on, so a connector between them maps a field once and both sides
know what it means. The sources are [LinkML](https://linkml.io) in [`vocabulary/`](vocabulary):

| Vocabulary | Terms |
| --- | --- |
| `core` | The semantic types: `Money`, `Quantity`, `Timestamp`, `Day`, `Decimal`, and codes and contact formats |
| `party` | `Person`, `Organization`, `ContactPoint` |
| `marketing` | `Lead`, `Audience`, `Campaign`, `Consent`, `EngagementEvent` |
| `bizops` | `Task`, `Project`, `Request`, `Meeting` |

### Term URIs

Every term has a stable name and URI, versioned with its vocabulary:

| Form | Example |
| --- | --- |
| Name, as contracts write it in `x-term` | `marketing@1.0#Lead.status` |
| URI | `https://interchange.lithoscloud.com/vocab/marketing/1.0#Lead.status` |
| JSON Schema | `https://interchange.lithoscloud.com/vocab/marketing/1.0/schema.json` |

A published version never changes. A change ships as a new version: the minor version for a
change that only adds, the major version for anything else.

### Rules every term follows

- **A definition** for every class, slot, enum and value.
- **A level** for every slot: `required`, `recommended` or `optional` (neither flag set).
- **An explicit range:** a semantic type from `core`, another class, an enum or a primitive.
- **Open enums:** every enum includes `unknown` and `other`, and every slot that takes one has a
  `<slot>_source_label` beside it for the value as the source app names it.
- **Extensions only add:** an organization's terms live in `extensions/org.<org>/`, are named
  `org.<org>` or `org.<org>.<area>`, and never redefine a published term or slot.

`make lint` checks every rule, including that no published version changed.

## Artifacts

Each release (`v*` tag) publishes, from `make build`:

- `jsonschema/<vocabulary>-<version>.schema.json`: JSON Schema 2020-12, one `$defs` entry per class
  and enum.
- `typescript/<vocabulary>-<version>.ts`: interfaces and enums.
- `pydantic/<vocabulary>_<version>.py`: Pydantic models.
- `terms.json`: every term with its URI, definition, level, range and enum values.

## Working on it

```sh
make setup-env   # shared tooling from ../lithos-dev-tools
make lint        # LinkML's lint, then the vocabulary rules
make test        # pytest
make build       # generates dist/
make r           # release: tag, then the Release workflow publishes the artifacts
```

It needs [uv](https://docs.astral.sh/uv/) and Node.js 24. [CONTRIBUTING.md](CONTRIBUTING.md) says how
to propose a term.
