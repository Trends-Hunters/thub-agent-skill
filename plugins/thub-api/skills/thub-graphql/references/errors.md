# Errors

| Symptom | Meaning | Do |
|---------|---------|----|
| `extensions.code = "UNAUTHENTICATED"` (`Invalid API token`, usually HTTP 200; some paths answer HTTP `401`) | token unknown, revoked or malformed; or session expired | stop; ask the owner for a new token (session: refresh, then re-exchange) |
| HTTP 200, `errors[0].message = "Action not permitted: <code>"` | the token owner lacks that permission | tell the user which code is missing; do not retry |
| `This operation is not available to API token sessions` | password / token-issuing calls from a token | do it in the web app |
| `GRAPHQL_VALIDATION_FAILED` | unknown field/argument or wrong type | check the schema (`introspect --sdl`), fix the document |
| `INTROSPECTION_DISABLED` / introspection refused | the server does not serve the schema to this caller | use a valid token, or the schema file from the THub repository (`apps/api/schema.graphql`) |
| `errors[0].extensions.code` set | a business refusal | branch on the code (below); `message` is English prose for logs |

GraphQL errors come with HTTP 200; always check `errors` before reading `data`. Retry only network failures and 5xx, and only queries or mutations that carry an `idempotencyKey` (same key, same payload).

## Business codes you will meet

Intake draft: `INTAKE_ITEMS_REQUIRED`, `INTAKE_CONSIGNOR_REQUIRED` (exactly one of `consignorPartyId` / `newConsignor`), `INTAKE_CONSIGNOR_FULL_NAME` (two or more words), `INTAKE_CONSIGNOR_PHONE_REQUIRED`, `INTAKE_CONSIGNOR_DISPLAY_NAME_REQUIRED`, `INTAKE_REINTAKE_NEEDS_CONSIGNOR`, `CONSIGNOR_NOT_FOUND`, `CONSIGNOR_ARCHIVED`, `CONSIGNOR_ROLE_MISSING`, `LOCATION_UNKNOWN`, `LOCATION_INACTIVE`, `ITEM_PLANNED_STATE_INVALID`, per item `ITEM_NAME_REQUIRED`, `ITEM_BRAND_REQUIRED`, `BRAND_NOT_FOUND`, `ITEM_TYPE_INVALID`, `ITEM_CONDITION_INVALID`, `ITEM_ATTRIBUTE_REQUIRED` / `ITEM_ATTRIBUTE_UNKNOWN`, `ITEM_FIELD_TOO_LONG`, `ITEM_BARCODE_INVALID`, `ITEM_AMOUNT_NOT_POSITIVE`, `ITEM_AMOUNT_INVALID`, `ITEM_DUPLICATE_ARTICLE`.

Parties: `PHONE_INVALID`, `DUPLICATE_PHONE` (resend with `confirmDuplicate: true` only after the user confirms it is a different person).

Signing and contracts: `ACT_TEMPLATE_MISSING`, `OFFER_NOT_OPEN`, `CONTRACT_DATA_MISSING` (`fields`, e.g. `["identityDocument"]`), `CONTRACT_TEMPLATE_MISSING`, `CONTRACT_ALREADY_SIGNED`, `CONTRACT_CARRIED_BY_ACT`, `RETURN_COMPENSATION_SETTLEMENT_REQUIRED`.

Sales: `PAYMENT_SHORTFALL`, `PAYMENT_EXCESS`, `LINE_CURRENCY_INVALID`, `LEDGER_RATE_MISSING` (`currency`, `day`: the shop's own rate for that day is not entered), `LINE_PAYOUT_NOT_ALLOWED`, `INVALID_AMOUNT`.

Payouts and cash: `PAYOUT_CLIENT_CONFIRMATION_REQUIRED`, `PAYOUT_WITHHOLDING_STALE` (save the payout again), `EFFECTIVE_DATE_FUTURE`, `EFFECTIVE_DATE_TOO_OLD`, `CASH_EXCHANGE_RATE_DEVIATION`, `CASH_EXCHANGE_RATE_MISSING`, `CASH_TRANSFER_INSUFFICIENT_FUNDS`, `INVALID_CURSOR` (a cursor reused with another filter).

Items: `ITEM_ARTICLE_LOCKED`, `ITEM_FILTER_INVALID_DATE`, `ITEM_FILTER_INVALID_RANGE`.
