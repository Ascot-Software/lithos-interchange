---
title: Settings
path: /spec/settings/
---

# Settings

The owner declares an app's interfaces in one settings document. An app with no settings offers no
interface.

- **Schema:** [`settings.schema.json`](/schemas/v1/settings.schema.json)

```json
{
  "interfaces": [
    {
      "id": "crm-lists",
      "title": "Lead lists",
      "major": 2,
      "visibility": { "card": "company", "connect": "approval_required" },
      "change_requests": "locked",
      "deprecation": { "window_days": 90 },
      "vocabulary": ["marketing@1.0", "party@1.0"],
      "must_understand": [
        { "path": "consent.email", "values": ["opted_out"] },
        { "path": "do_not_contact" }
      ],
      "blueprints": []
    }
  ]
}
```

| Field | Rule |
| --- | --- |
| `id` | Lowercase letters, digits and hyphens, 3 to 30 characters, unique within the app. |
| `title` | What the interface is, in a few words. |
| `major` | The contract's major version. The owner raises it; minor and patch versions follow from the [compatibility](/spec/compatibility/) of each change. |
| `visibility.card` | `company`: anyone in the owner's organization who can see the app. `partners`: also organizations linked with the owner's, which may read the card and contract and ask to connect, always with the owner's approval. |
| `visibility.connect` | `approval_required`: the owner approves each connection. `auto_for_listed`: a connection built from a blueprint the owner lists and endorsed is approved without asking, while it stays within what the blueprint does. `closed`: no new connections. |
| `change_requests` | Either way a breaking change raises `major`. `open`: requestors on the earlier major are warned. `locked`: the change also needs a `migration`, and the earlier major keeps answering for the deprecation window. |
| `deprecation.window_days` | How long an earlier major keeps answering. At least 90 when `change_requests` is `locked`. |
| `migration` | With a raised `major` on a locked interface: `removal_date` (`YYYY-MM-DD`), at least `deprecation.window_days` away, and `notes` on how callers move. |
| `vocabulary` | The vocabularies the contract's terms come from. |
| `must_understand` | Fields a requestor **must** map and honour, each a path into the contract's schemas, optionally limited to listed values. A message whose mapping can't carry one is refused with `must_understand_violation`. |
| `blueprints` | Ready-made connectors offered for this interface, by id. |

## Validation

A conforming validator **must** refuse settings that don't match the schema, and also:

- two interfaces with the same `id`;
- a locked interface whose `deprecation.window_days` is under 90.
