# Consignment intake, signing links, contracts, returns

Permissions: `offer:create` (draft), `offer:update` (signing link, cancel), `offer:read`, `consignor-contract:read` / `:create`, `return:create` / `:update` / `:read`. Roles that hold them: `DIRECTOR`, `OPERATIONS_LEAD`, `SALES_MANAGER`.

Flow: **draft → signing link → consignor signs on the public page → webhook → items go on sale.** The platform produces the act (and the contract when needed) from its published templates; the agent never generates PDFs.

## 0. Before the intake: find the consignor and check the contract

```graphql
query FindByPhone($d: String!) {
  partiesByPhoneTail(digits: $d) { id displayName fullName roles phones { normalizedE164 } personalDataHidden }
}

query ContractCheck($p: ID!) {
  consignorContractsEnabled
  partyContracts(partyId: $p) {
    inForce { id number contractDate status }
    pending { id number status }
    missingFields
  }
}
```

`partiesByPhoneTail` takes 4–12 trailing digits and returns at most 10 active parties (`party-pii:read`). `missingFields` not empty (e.g. `identityDocument`) → ask the manager for those fields first (set them with `updateParty`), otherwise the signing link will be refused with `CONTRACT_DATA_MISSING`.

## 1. Draft (one atomic, idempotent call)

```graphql
mutation Draft($i: CreateIntakeDraftInput!) {
  createIntakeDraft(input: $i) {
    offerId partyId itemIds
    offer {
      status version
      items { id article name brandName state salePrice { amount currency } consignorPayout { amount currency } }
      consignor { displayName }
      location { code }
    }
  }
}
```

```json
{ "i": {
  "idempotencyKey": "<uuid per intake>",
  "consignorPartyId": "<existing party id>",
  "locationCode": "<locations.code>",
  "plannedState": "IN_SALE",
  "items": [
    { "name": "Speedy 30", "currency": "USD", "salePrice": "900", "consignorPayout": "650",
      "brandRaw": "LV", "type": "ACCESSORY", "color": "brown", "condition": "GOOD",
      "comment": "internal note, never printed" }
  ] } }
```

- Exactly one of `consignorPartyId` or `newConsignor` (`{ displayName, fullName, phone, identityDocument?, registrationAddress?, taxId?, email? }`). A new consignor needs a full name of two or more words and a valid phone (any spelling; without `+` read as Ukrainian; stored as E.164).
- `brandRaw` is required and resolves through brand aliases (`"LV"`, `"луи виттон"`); unknown text keeps the item with `brandReview: true`.
- Leave `article` out — the platform numbers items (`TH-` + 8 digits) and returns it.
- `plannedState`: any business state except `SOLD`; items stay `DRAFT` until the signature.
- Items of the consignor returned earlier are taken in again with `existingItems: [{ itemId, … }]`.
- The draft also creates the receipt invoice (`receiptInvoice` in the result).

## 2. Signing link (act, plus the contract if the consignor has none)

```graphql
mutation Link($i: IssueOfferSigningLinkInput!) {
  issueOfferSigningLink(input: $i) {
    url expiresAt sessionId actReused carriesContract
    contract { id number contractDate status }
  }
}
```

```json
{ "i": { "offerId": "<offerId>", "minutes": 30, "context": { "chatId": "123", "profile": "manager" } } }
```

- `url` is returned **only here**; give it to the consignor. A new link closes the previous one.
- `minutes` 5–10080 (default organization setting, 30).
- `carriesContract: true` → the same page asks to sign the contract first, then the act. Tell the manager so.
- `context` (≤ 2 KB JSON) is echoed in webhooks.

## 3. After the signature

The platform records the signature, produces the signed act and moves every item to the planned state. If a webhook receiver is configured (`SIGNING_WEBHOOK_URL`), it gets `offer.signed`, `offer.signed-act-ready` (and `contract.signed` …) signed with HMAC-SHA256 (`X-THub-Signature`). Without a webhook, poll:

```graphql
query OfferStatus($id: ID!) {
  offer(id: $id) {
    status version signedAt linkCarriesContract
    activeSession { expiresAt }
    signature { signerName signedAt }
    items { id article state }
  }
}
```

Offer statuses: `DRAFT`, `AWAITING_SIGNATURE`, `SIGNED`, `CANCELLED`.

Cancel an unsigned offer: `cancelOffer(id)` — items become `NOT_ACCEPTED`, the link closes.

## Contract without items

```graphql
mutation ContractLink($i: IssueContractSigningLinkInput!) {
  issueContractSigningLink(input: $i) { url expiresAt contractId contractDisplayNumber documentReused }
}
```

Show contracts by `displayNumber` (`YYMMDD-XXXX`); the integer `number` is internal.

## Returns to the consignor

```graphql
mutation ReturnDraft($i: CreateReturnDraftInput!) {
  createReturnDraft(input: $i) { returnId consignorPartyId itemIds }
}

mutation ReturnLink($i: IssueReturnSigningLinkInput!) {
  issueReturnSigningLink(input: $i) { url expiresAt }
}
```

`createReturnDraft({ idempotencyKey, itemIds, comment })` takes items of one consignor. Compensation (check fee, storage) is set with `setReturnCompensation` before the link; `returnCandidates` lists items due for return. Read: `itemReturn(id)`, `itemReturns(filters, page)`.
