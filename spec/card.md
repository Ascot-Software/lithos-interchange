---
title: Card extension v1
path: /ext/card/v1/
---

# Card extension v1

```text
https://interchange.lithoscloud.com/ext/card/v1
```

An interface advertises itself with an [A2A](https://a2a-protocol.org) 1.0 Agent Card that carries
this extension in `capabilities.extensions`. An agent reading the card learns who owns the interface,
which contract versions it serves, and how to ask to connect, before it reads the contract.

- **Schema of `params`:** [`schema.json`](/ext/card/v1/schema.json)
- **Required:** `false`. A client that doesn't understand the extension can still use the card as
  an ordinary Agent Card.

## Example

```json
{
  "name": "CRM Lists",
  "description": "Lead lists",
  "supportedInterfaces": [
    { "url": "https://crm-lists.apps.example.com", "protocolBinding": "HTTP+JSON", "protocolVersion": "1.0" }
  ],
  "version": "2.1.0",
  "capabilities": {
    "extensions": [
      {
        "uri": "https://interchange.lithoscloud.com/ext/card/v1",
        "description": "Lithos Interchange interface card",
        "required": false,
        "params": {
          "owner": "org://acme-realty",
          "interface": "crm-lists",
          "contract": {
            "version": "2.1.0",
            "url": "registry://acme-realty/crm-lists/2.1.0",
            "served_versions": ["1.4.2", "2.1.0"]
          },
          "change_requests": "locked",
          "deprecation": { "window_days": 90 },
          "visibility": { "card": "company", "connect": "approval_required" },
          "instructions": "https://crm-lists.apps.example.com/skills",
          "vocabulary": ["marketing@1.0", "party@1.0"],
          "test_data": "preview://app_crm_staging",
          "blueprints": []
        }
      }
    ]
  },
  "defaultInputModes": ["application/json"],
  "defaultOutputModes": ["application/json"],
  "skills": [
    { "id": "lead.upsert", "name": "lead.upsert", "description": "Creates or updates a lead by email", "tags": ["command"] },
    { "id": "lead.get", "name": "lead.get", "description": "Reads one lead by its id or email", "tags": ["query"] }
  ]
}
```

## Parameters

| Parameter | Meaning |
| --- | --- |
| `owner` | The organization that owns the interface, as `org://<organization>`. |
| `interface` | The interface's id, from the owner's [settings](/spec/settings/). |
| `contract.version` | The newest contract version. It **must** equal the card's own `version`. |
| `contract.url` | Where the requestor reads that contract. |
| `contract.served_versions` | Every contract version the receiver still answers. It **must** include `contract.version`. |
| `change_requests` | `open` or `locked`, as in the settings. |
| `deprecation.window_days` | How long an earlier major keeps answering after a new one is published. |
| `visibility` | Who can read the card (`card`) and how connections are approved (`connect`), as in the settings. |
| `instructions` | Where an agent reads how to use the interface well. |
| `vocabulary` | The [vocabularies](/vocab/) the contract's terms come from, as `<name>@<MAJOR.MINOR>`. |
| `test_data` | Optional. A copy of the receiver seeded with synthetic records, which requestors test against instead of the live app. |
| `blueprints` | Ready-made connectors the owner offers for this interface, by id. |

## Rules

- A card **must** carry exactly one entry with this URI, and its `params` **must** match the schema.
- `contract.served_versions` **must** include `contract.version`.
- Each contract operation **should** also appear as an A2A skill whose `id` is the operation's name,
  so an agent sees what it can call before it reads the contract.
- A reader **must** ignore parameters it doesn't know: later versions of `v1` only add.
