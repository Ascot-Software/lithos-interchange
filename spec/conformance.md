---
title: Conformance
path: /spec/conformance/
---

# Conformance

The conformance suite checks an implementation against this standard with test vectors. Any
platform can run it; Lithos runs it on every change.

- **Vectors:** [`documents.json`](/conformance/vectors/documents.json),
  [`compatibility.json`](/conformance/vectors/compatibility.json),
  [`canonicalization.json`](/conformance/vectors/canonicalization.json) and
  [`signatures.json`](/conformance/vectors/signatures.json)
- **Runner:** [`run.py`](/conformance/run.py), Python 3.10 or later, standard library only

## The suites

| Suite | Checks |
| --- | --- |
| `documents` | Validating [settings](/spec/settings/), [contracts](/spec/contract/) and [cards](/ext/card/v1/): which are valid, and where the invalid ones go wrong |
| `compatibility` | Classifying contract changes: one JSON Patch per row of the [compatibility table](/spec/compatibility/), applied to a base contract |
| `canonicalization` | [RFC 8785](https://www.rfc-editor.org/rfc/rfc8785) canonical JSON, which signatures cover |
| `signatures` | Verifying [message signatures](/spec/messages/), and refusing malformed ones, unknown keys and bad signatures |

## Running it

Write an **adapter**: a program that reads one JSON request per line on standard input and writes
one JSON answer per line on standard output, in the same order. Then:

```sh
python3 run.py --adapter "<the command that starts your adapter>"
python3 run.py --adapter "..." --suite signatures
```

The runner prints `ok` or `FAIL` for each vector and exits non-zero when any fails.

## Requests and answers

Every request has `suite` and `id`.

| Suite | Request | Answer |
| --- | --- | --- |
| `documents` | `kind` (`settings`, `contract` or `card`), `document` | `valid`, and when invalid, `problems`: a list of `{ "path" }` |
| `compatibility` | `before`, `after`: two contracts | `class` (`none`, `additive`, `breaking`), `bump` (`patch`, `minor`, `major`), `notice` (boolean) |
| `canonicalization` | `input`: JSON text | `canonical`: the canonical form, as a string |
| `signatures` | `payload`, `signature`, `keys`: a list of public JWKs | `ok`, with `kid` when true or `reason` (`malformed`, `unknown_key`, `bad_signature`) when false |

An adapter that can't answer returns `{ "error": "<why>" }`, which fails that vector.

## What passing means

- **Required:** every answer field the table names matches.
- **Reported, not required:** for an invalid document, the runner notes when your `problems` don't
  include the paths Lithos reports. Paths help people fix documents, but their spelling may differ
  between implementations.
