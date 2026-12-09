---
title: Vocabulary
path: /vocab/
---

# Vocabulary

Shared terms apps can annotate their contracts' fields with, so that a mapping between two apps is
easier to propose and check. Nothing requires a contract to use them.

- A term is named `<vocabulary>@<MAJOR.MINOR>#<Class>` or `#<Class>.<slot>`, such as
  `marketing@1.0#Lead.status`, and its URI is the vocabulary's page with the same anchor:
  `https://interchange.lithoscloud.com/vocab/marketing/1.0#Lead.status`.
- A published version never changes. An addition raises the minor version; anything else raises
  the major.
- Every slot has a level: **required**, **recommended** or **optional**.
- Enums are open: each includes `unknown` and `other`, and a slot that takes one has a
  `<slot>_source_label` beside it for the value as the source app names it.
- Organizations add their own terms as `org.<org>` extensions, which only add.

The sources are [LinkML](https://linkml.io) in
[`vocabulary/`](https://github.com/Ascot-Software/lithos-interchange/tree/main/vocabulary). Each
release also publishes TypeScript and Pydantic models generated from them.
