# Parties (consignors, buyers, suppliers)

A party is a person or company with one or more `roles`: `CONSIGNOR`, `CUSTOMER`, `SUPPLIER`. Permissions: `party:read`, `party-pii:read` (full name, tax id, passport, email, phone search), `party:create`, `party:update`, `party-requisites:read` (unmasked bank details).

## Find

```graphql
query ByPhone($d: String!) {
  partiesByPhoneTail(digits: $d) { id displayName fullName roles status phones { normalizedE164 isPrimary } }
}

query Parties($f: PartyListFilterInput, $after: String) {
  parties(filters: $f, page: { first: 50, after: $after }) {
    totalCount hasNextPage endCursor
    items { id displayName roles status settlementCurrency isVip phones { normalizedE164 } }
  }
}

query PartyCard($id: ID!) {
  party(id: $id) {
    id displayName fullName roles status settlementCurrency payoutMethod
    taxId identityDocument registrationAddress email personalDataHidden
    phones { normalizedE164 isPrimary }
    requisites { id kind label value hidden }
  }
}
```

`PartyListFilterInput`: `search`, `roles`, `status`, `settlementCurrency`, `ids`, `sortBy`, `sortDir`.

## Create and update

```graphql
mutation NewBuyer($i: CreatePartyInput!) {
  createParty(input: $i) { id displayName roles }
}
```

```json
{ "i": { "displayName": "Olena K.", "fullName": "Kovalenko Olena", "roles": ["CUSTOMER"],
         "settlementCurrency": "UAH", "payoutMethod": "CASH",
         "phones": [{ "original": "067 111 22 33", "isPrimary": true }] } }
```

- Phones in any spelling; invalid → `PHONE_INVALID`; already used by an active party → `DUPLICATE_PHONE` (resend with `confirmDuplicate: true` only after the user confirms).
- `updateParty(id, input)` changes only the fields you send. For a consignor contract the full name and `identityDocument` are needed.
- Identity changes are audited by field name, never by value.
