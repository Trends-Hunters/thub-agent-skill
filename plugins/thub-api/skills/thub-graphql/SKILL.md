---
name: thub-graphql
description: Work with the THub (Trends Hunters Hub) consignment platform through its GraphQL API using a personal API token. Use whenever a task touches THub data or the THub API — finding items by article/brand/consignor, consignment intake (draft, act, signing link, contract), photos and evidence uploads, item moves and states, sales and buyers, parties (consignors, customers), payouts and consignor debts, cashbox statements, commission and debts reports, API tokens, GraphQL errors such as "Action not permitted", or fetching the THub schema.
---

# THub GraphQL API

THub is the single database and API of the Trends Hunters consignment shop. Everything — people, agents, scripts — goes through one GraphQL endpoint. An API token acts **as the person who owns it**: the same rights, the same audit trail (marked as an agent action).

## Connection

- Endpoint: `POST <base>/api/graphql`, JSON body `{ "query": "...", "variables": {...} }`.
- Header: `Authorization: Bearer crm_at_…` (the raw personal API token). The token does not expire; it works until revoked.
- Environment for the helper script: `THUB_API_URL` (base URL, e.g. `https://thub.cloud.1608.dev`, or a full `…/api/graphql`) and `THUB_API_TOKEN`.
- Never print, log, commit or paste the token into chat output. If it may have leaked, the owner revokes it on their profile.

Helper (Python 3 stdlib only):

```bash
D=<this skill dir>; S=$D/scripts/thub_gql.py
# Python: `python3` on Linux/macOS; on Windows use `python` or `py -3` (a bare `python3` there
# is often the Microsoft Store stub). The examples below run in bash (Git Bash on Windows).
python3 $S query '{ me { id name role permissions } }'
python3 $S query -f $D/examples/items-search.graphql -v '{"f":{"search":"TH-00000013"}}'
python3 $S introspect --sdl > thub.graphql      # schema; needs a valid token
```

## Core workflow

1. **Know who you are.** Run `{ me { name role permissions } }` first. Every operation checks one permission code; if the code is not in `permissions`, the call will fail — tell the user which right is missing instead of retrying.
2. **Know the schema.** Do not guess field names. Introspect (`thub_gql.py introspect --sdl`) or read the schema file, then grep it for the type you need. See [references/schema-discovery.md](references/schema-discovery.md).
3. **Read before you write.** Look the entity up (`items`, `parties`, `partiesByPhoneTail`, `offer`, `sale`, `payout`) and confirm with the user before any mutation that changes money, stock or documents.
4. **Mutations that create money or documents are idempotent.** Generate one `idempotencyKey` (UUID) per user intent and reuse it on retry; the same key with a different payload is refused.
5. **Branch on `errors[0].extensions.code`, not on the message.** Messages are English prose for logs. See [references/errors.md](references/errors.md).
6. **Amounts are decimal strings** (`"1500.00"`), each with its own currency code. Never send floats.
7. **Lists are keyset-paged**: `page: { first: 50, after: <endCursor> }`, read `hasNextPage` / `endCursor`.

## What an agent can do (by permission of the token owner)

| Task | Main calls | Reference |
|------|-----------|-----------|
| Tokens, sessions, who can do what | `me`, `myApiTokens`, `/api/auth/token` | [auth-and-tokens.md](references/auth-and-tokens.md) |
| Find items, photos, history; move; change state | `items`, `item`, `itemPhotos`, `itemHistory`, `moveItem`, `transitionItem` | [items.md](references/items.md) |
| Consignment intake: draft → signing link → signature webhook; contract; returns | `createIntakeDraft`, `issueOfferSigningLink`, `partyContracts`, `createReturnDraft` | [intake-and-signing.md](references/intake-and-signing.md) |
| Parties: find, create, update a consignor or buyer | `partiesByPhoneTail`, `parties`, `createParty`, `updateParty` | [parties.md](references/parties.md) |
| Sell items (cashless payments need a proof file), credit a seller, haggle with the consignor, read and reverse sales | `cashboxes`, `saleLineQuotes`, `confirmSale`, `saleSellers`, `recordSaleLineHaggle`, `sales`, `reverseSale` | [sales.md](references/sales.md) |
| Consignor debts, payouts, cashbox statement, reports | `consignorPayables`, `preparePayout`, `confirmPayout`, `cashboxMovements`, `cashCoverageSummary`, `commissionMonth` | [finance.md](references/finance.md) |
| File uploads (photos, acts, receipts) | `requestEvidenceUpload` → `PUT` → `confirmEvidenceUpload` | [uploads.md](references/uploads.md) |

## Hard rules

- A token session can never call `changeMyPassword`, `issueMyApiToken` or `issueApiTokenForUser`.
- Prices, personal data (full name, tax id, passport, email) and requisites come back empty or hidden when the owner lacks `item-price:read`, `party-pii:read` or `party-requisites:read`. `pricesHidden` / `personalDataHidden` tell you so — do not report hidden fields as "empty".
- Show articles as returned (`TH-00001234`). The old BAS form `НФ-…` was renamed to `TH-…`; it is still accepted in search.
- Do not invent workflow states. `itemStates` lists them with labels in uk/ru/en.
- The THub server (`thub.cloud.1608.dev`) holds real customer data. Do not create test records there without the user's explicit consent.
