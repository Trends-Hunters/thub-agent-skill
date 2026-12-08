# Sales

Permissions: `sale:read`; `sale:create` to sell (`DIRECTOR`, `OPERATIONS_LEAD`, `SALES_MANAGER`); `sale:reverse` to reverse (`DIRECTOR`, `OPERATIONS_LEAD`, `FINANCE_MANAGER`); `cashbox:read` to pick cashboxes; `sale:backdate` to date a sale in the past.

## Selling an item

1. Find the item (`items` with `search`) and check its `state` is sellable.
2. Find or create the buyer (`partiesByPhoneTail`, `createParty` with role `CUSTOMER`).
3. Pick the cashbox(es) the money goes into:

```graphql
query Cashboxes {
  cashboxes(filters: { status: ACTIVE }, page: { first: 100 }) {
    items { id name currency type balance { amount currency } }
  }
}
```

4. Optional — quote a line in another currency before selling (stores nothing):

```graphql
query Quote($ids: [ID!]!, $cur: String!) {
  saleLineQuotes(itemIds: $ids, currency: $cur) {
    itemId listPrice cardPrice cardCurrency rate payout missingRateCurrency missingRateDay
  }
}
```

5. Confirm (atomic, idempotent):

```graphql
mutation Sell($i: ConfirmSaleInput!) {
  confirmSale(input: $i) {
    id number status confirmedAt
    lines { itemId itemName currency listPrice salePrice discountPercent consignorPayout commission }
    payments { cashboxId amount currency }
  }
}
```

```json
{ "i": { "idempotencyKey": "<uuid per sale>", "buyerPartyId": "<party id>",
         "lines": [ { "itemId": "<item id>", "salePrice": "900.00" } ],
         "payments": [ { "cashboxId": "<USD cashbox id>", "amount": "900.00" } ] } }
```

- Payments must cover the lines exactly in each currency (`PAYMENT_SHORTFALL` / `PAYMENT_EXCESS`).
- A line is sold in the item's sale currency. To take another currency name it on the line (`"currency": "UAH"`); the list price is converted at the shop's **own rate** of the day (never NBU); a missing rate → `LEDGER_RATE_MISSING`. The consignor is then owed in the currency the buyer paid; an explicit `consignorPayout` on the line overrides the converted payout.
- `effectiveDate: "YYYY-MM-DD"` dates the sale in the past (needs `sale:backdate`; limited by the organization setting).
- The items move to `SOLD`; the consignor's debt is accrued.

## Reading

```graphql
query Sales($f: SaleListFilterInput, $after: String) {
  sales(filter: $f, page: { first: 50, after: $after }) {
    totalCount hasNextPage endCursor
    items { id number status confirmedAt lineCount totals { amount currency } }
  }
}

query SaleCard($id: ID!) {
  sale(id: $id) {
    id number status confirmedAt enteredAt confirmedByName buyerPartyId
    lines { itemId itemName currency salePrice listPrice discountPercent consignorPayout payoutCurrency commission }
    payments { cashboxId amount currency }
    reversedAt reversalReason
  }
}
```

`SaleListFilterInput`: `search`, `status` (`CONFIRMED`, `REVERSED`, `HISTORICAL`), `buyerPartyId`, `consignorPartyId`, `confirmedFrom`, `confirmedBefore`.

## Reversal

`reverseSale(input: { idempotencyKey, saleId, reason })` returns the items to their earlier state and reverses the money and the consignor accrual. Always confirm with the user first.

Receipts and other files for a sale: upload with `ownerType: "sale"` ([uploads.md](uploads.md)); list with `evidenceForOwner(ownerType: "sale", ownerId)`.
