---
title: Lithos Interchange
path: /
---

# Lithos Interchange

Lithos Interchange is an open standard for apps that share data with each other. An app publishes
what it offers as an **interface**. Another app asks to connect, both sides' owners approve, and
data flows between them through a connector that maps one app's records onto the other's, with no
integration code written by hand.

This site is version 1 of the standard, published under [Apache-2.0](https://github.com/Ascot-Software/lithos-interchange/blob/main/LICENSE).

## The parts

| Part | What it says |
| --- | --- |
| [Settings](/spec/settings/) | How an app's owner declares the interfaces it offers, who may see and connect to each, and how it changes |
| [Contract](/spec/contract/) | The operations and events an interface offers, each with JSON Schemas for what goes in and out |
| [Card extension](/ext/card/v1/) | How an interface advertises itself: an [A2A](https://a2a-protocol.org) Agent Card with an Interchange extension |
| [Compatibility](/spec/compatibility/) | Which contract changes are additive and which are breaking, and the version each needs |
| [Messages and signing](/spec/messages/) | The envelope every call and event travels in, and how messages between organizations are signed |
| [Vocabulary](/vocab/) | Shared terms apps can annotate their fields with, so mappings are easier to propose and check |
| [Conformance](/spec/conformance/) | Test vectors and a runner any implementation can use to check itself |

## Roles

- **Owner:** the app that offers an interface, and the people who run it. It publishes settings,
  a contract and a card, and approves who connects.
- **Requestor:** an app that connects to someone else's interface. Its owner approves the
  connector that maps its records onto the contract.
- **Receiver:** the owner's app, answering calls and receiving events from requestors.

## Conventions

- The key words **must**, **must not**, **should** and **may** are used as in
  [RFC 2119](https://www.rfc-editor.org/rfc/rfc2119).
- Documents are JSON. Schemas are [JSON Schema 2020-12](https://json-schema.org/draft/2020-12/schema).
- A version is [SemVer](https://semver.org): `MAJOR.MINOR.PATCH`.
- Paths into a document are written with dots and brackets: `interfaces[0].visibility.connect`.

## Versions of this standard

The standard's own version is the card extension's: `v1`, in its URI
`https://interchange.lithoscloud.com/ext/card/v1`. A change that only adds keeps `v1`; anything
else publishes `v2` beside it. The vocabulary is versioned per vocabulary, as its page says.
