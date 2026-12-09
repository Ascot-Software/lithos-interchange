# Contributing

## Proposing a term

1. Add it to the vocabulary that owns its subject in `vocabulary/`, or to a new one.
2. Give it a definition, a range for each slot and a level (`required: true`, `recommended: true`
   or neither). An enum includes `unknown` and `other`, and the slot that takes it gets a
   `<slot>_source_label` string slot.
3. Raise the vocabulary's version when its current version has been released: the minor version
   when the change only adds, the major version otherwise. Update `id` and the default prefix to
   match.
4. Add a valid and an invalid record for it to `tests/test_build.py`.
5. Run `make lint test build`.

Lithos proposes terms here from fields that several companies already map the same way.

## The spec and the suite

- A change to what the spec requires changes its page in `spec/`, the schemas in `schemas/` when a
  format changes, and the vectors that check it, in the same commit.
- A vector has an `id`, a `description` saying what it checks, and the answer a conforming
  implementation gives in `expect`. Lithos's implementation must give the same answers before the
  change merges.
- A change that only adds keeps the card extension at `v1`. Anything else publishes `v2` beside it.

## Extensions

An organization's own terms go in `extensions/org.<org>/`, one or more LinkML files named `org.<org>`
or `org.<org>.<area>`. They import the published vocabularies by path
(`../../vocabulary/marketing`), may subclass a published class with `is_a`, and only add: a name
or slot already published is refused.

## Conventions

- Classes are UpperCamelCase; slots and enum values are snake_case.
- Use the `core` semantic types for times, days, money, quantities, codes, email addresses, phone
  numbers and web addresses, never a bare `string`.
- Write definitions for someone who has never seen the source app.
- No comments in code or config (`scripts/comments.py check`); `.lithos/lint.sh` formats and lints
  the Python.

## Commits and releases

Commits follow [Conventional Commits](https://www.conventionalcommits.org/) with a `Why:` line, as
in the other lithos-* repos. `make r` versions the repo, tags it and waits for the Release
workflow, which publishes the artifacts as a GitHub release.
