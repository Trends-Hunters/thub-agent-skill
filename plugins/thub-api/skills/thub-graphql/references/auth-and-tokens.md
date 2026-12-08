# Auth, tokens and roles

## Getting a token

- **Personal token** — any user issues one for themself in the THub web app: profile (avatar menu → profile / `Settings → Account`, path `/settings/account`) → *API tokens* → *Issue token*, give it a label (e.g. "Claude laptop"). The raw token `crm_at_…` is shown **once**; copy it into a secret store or `THUB_API_TOKEN`.
- **Managed token** — an administrator with `api-token:manage` issues it on the user's card for automation (the user does not see it and cannot revoke it). API: `issueApiTokenForUser(userId, label, managed: true)`.
- At most 10 active tokens per user. The page *API connection* (`/settings/api`) shows the endpoints of the server you are on.

## Using it

```
POST <base>/api/graphql
Authorization: Bearer crm_at_…
Content-Type: application/json

{"query":"{ me { id name role permissions } }"}
```

The token does not expire. Revoked, unknown and malformed tokens all get `Invalid API token` with `extensions.code: "UNAUTHENTICATED"` (in a GraphQL error with HTTP 200; the REST session endpoints answer HTTP 401). With a raw bearer, the owner's role is cached for up to one minute; revocation is checked on every request.

### Optional short-lived session

When the raw token should not travel with every request:

1. `POST <base>/api/auth/token` `{"token":"crm_at_…"}` → `{ accessToken, refreshToken }` (access 15 min, refresh 7 days).
2. Send `Authorization: Bearer <accessToken>`.
3. On `401`: `POST <base>/api/auth/refresh` `{"refreshToken":"…"}`; if that fails too, exchange the token again.

## What a token session is

- It has exactly the owner's rights, evaluated per request (a role change applies at once).
- Every audit row it writes carries actor kind `agent` and the token id.
- It can **never** call `changeMyPassword`, `issueMyApiToken`, `issueApiTokenForUser` (`This operation is not available to API token sessions`).
- Manage own tokens: `myApiTokens { id label kind lastUsedAt revokedAt }`, `revokeMyApiToken(id)`.

## Permissions and roles

Every operation checks a permission code like `item:read`, `sale:create`, `payout:confirm`. Read your own: `{ me { role permissions } }`. A missing code fails with `Action not permitted: <code>` — report the code to the user; only an administrator can grant it (usually by giving the person a second role, not by widening a role).

Typical system roles (exact sets are configured per installation; always trust `me.permissions`):

| Role | Typical agent use |
|------|-------------------|
| `DIRECTOR` | everything business-side: intake, sales, payouts, contracts, reports |
| `OPERATIONS_LEAD` | intake, sales, moves, returns, debts report |
| `SALES_MANAGER` | intake, sales, buyers, photos, moves, returns (no sale reversal) |
| `FINANCE_MANAGER` | payouts (confirm/reverse), cash operations, transfers, reports, sale reversal; no `sale:create` |
| `ACCOUNTANT` | read-only: items, sales, parties incl. personal data, payouts, cash, debts and commission reports, exports |
| `EXTERNAL_FINANCIER` | read payouts, cash statement, debts report |
| `WAREHOUSE`, `CONTENT`, `AUTHENTICATOR` | items, photos, checks, publication |
| `SIGNING_SERVICE` | service account of the public signing page only |

Field-level hiding: without `item-price:read` item prices are hidden (`pricesHidden: true`); without `party-pii:read` full name, tax id, passport, email are empty (`personalDataHidden: true`); without `party-requisites:read` bank requisites are masked.
