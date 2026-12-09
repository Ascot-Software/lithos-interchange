---
title: Messages and signing
path: /spec/messages/
---

# Messages and signing

## The envelope

Every call and event is a [CloudEvents 1.0](https://cloudevents.io) event. Over HTTP it uses
**binary content mode**: the contract payload is the body, and the attributes travel as `ce-`
headers, so a receiver reads one shape whatever sent it.

| Attribute | Value |
| --- | --- |
| `specversion` | `1.0` |
| `type` | `<interface>.<operation>`, such as `crm-lists.lead.upsert` |
| `source` | `org://<organization>/app/<app>`, or `org://<organization>@<host>/app/<app>` from another installation |
| `id` | Unique per message from its source. Receivers deduplicate on `source` and `id`. |
| `time` | RFC 3339 |
| `dataschema` | The contract version and operation the payload follows |
| `lxpartnership` | The connection the message belongs to |
| `lxfidelity` | The lowest fidelity among the fields sent: `exact`, `broad`, `narrow`, `lossy`, `not_carried` or `must_understand` |
| `lxidempotency` | On commands, equal to `id`. Receivers **may** use it as an idempotency key. |
| `lxsignature` | Between organizations, the message's signature |

## Signing between organizations

Messages between two apps of the same organization travel over that organization's own trusted
channel. **Every message between organizations must be signed.**

### Keys

- Each organization signs with **Ed25519** keys. A key's `kid` is its
  [RFC 7638](https://www.rfc-editor.org/rfc/rfc7638) thumbprint.
- An organization publishes its public keys as a JWK Set at
  `/.well-known/interchange/<organization>/jwks.json` on its installation.
- When a key is rotated on schedule, both keys are published for 7 days. A lost key is
  unpublished at once.

### The signature

A detached JWS ([RFC 7515](https://www.rfc-editor.org/rfc/rfc7515)) with an unencoded payload
([RFC 7797](https://www.rfc-editor.org/rfc/rfc7797)):

- **Protected header:** `{"alg":"EdDSA","kid":"<kid>","b64":false,"crit":["b64"]}`.
- **Signing input:** the ASCII protected header, `.`, then the signed object in
  [RFC 8785](https://www.rfc-editor.org/rfc/rfc8785) canonical form, UTF-8.
- **Serialized** as `<protected header>..<signature>`, both base64url without padding, with the
  payload left out.

The **signed object** is the event's attributes, other than `lxsignature`, with `data`:

- **A call:** `data` is `{ "method", "path", "query", "body" }`: the method in capitals, the path
  percent-decoded, and the query as a map from each name to the list of its values.
- **An event:** `data` is the event's payload.

Because the object is canonicalized, the order of its members never matters.

### Checking a message

The receiver **must** check, in this order, and refuse the message at the first that fails:

1. `source` names the sending organization.
2. The two organizations have a live link with each other.
3. The signature verifies under a key the sender publishes. A header that isn't exactly the form
   above is `malformed`; a `kid` the sender doesn't publish is `unknown_key`; a signature that
   doesn't verify is `bad_signature`.
4. `time` is within five minutes of the receiver's clock.
5. The receiver hasn't accepted that `id` from that `source` in the last 15 minutes.

Only a message that passes every check uses up its `id`.

### Receipts

The receiver answers with a receipt, signed the same way with its own key:

```json
{
  "envelope_id": "01JEXAMPLE0000000000000000",
  "sha256": "<hex SHA-256 of the signed object's canonical form>",
  "status": "accepted",
  "received_at": "2026-12-09T14:30:01Z"
}
```

A refusal has `"status": "rejected"` and a `reason`.

### Transport

Messages travel over TLS. The signature, not the connection, proves the sender.
