# Sales

Permissions: `sale:read`; `sale:create` to sell (`DIRECTOR`, `OPERATIONS_LEAD`, `SALES_MANAGER`); `sale:reverse` to reverse (`DIRECTOR`, `OPERATIONS_LEAD`, `FINANCE_MANAGER`); `cashbox:read` to pick cashboxes; `sale:backdate` to date a sale in the past; `evidence:create` to attach payment proofs; `sale-haggle:create` to record a haggle (`DIRECTOR`, `OPERATIONS_LEAD`, `SALES_MANAGER`, `FINANCE_MANAGER`).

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

5. **Cashless payment → upload the proof first.** Every payment into a cashbox whose `type` is not `SAFE` or `EMPLOYEE_CASH` (card, bank account, crypto wallet) must name at least one proof file (screenshot, receipt). The sale does not exist yet, so the files are uploaded under the sale's `idempotencyKey`, which therefore **must be a UUID**:

```bash
python3 scripts/thub_gql.py upload --owner-type sale-payment-proof --owner-id <idempotencyKey> receipt.jpg
```

   Keep the returned evidence `id` for step 6. JPEG, PNG, WebP, AVIF, HEIC, HEIF or PDF. Ask the user for the file; never confirm a cashless sale without one. (The rule is the organization setting `sales.cashlessProofRequired`, on by default.)

6. Confirm (atomic, idempotent):

```graphql
mutation Sell($i: ConfirmSaleInput!) {
  confirmSale(input: $i) {
    id number status confirmedAt
    lines { itemId itemName currency listPrice salePrice discountPercent consignorPayout commission }
    payments { cashboxId amount currency proofEvidenceIds }
    sellerId sellerName
  }
}
```

```json
{ "i": { "idempotencyKey": "<uuid per sale>", "buyerPartyId": "<party id>",
         "lines": [ { "itemId": "<item id>", "salePrice": "900.00" } ],
         "payments": [ { "cashboxId": "<card cashbox id>", "amount": "600.00", "proofEvidenceIds": ["<evidence id>"] },
                       { "cashboxId": "<safe id>", "amount": "300.00" } ] } }
```

- A cashless payment without a proof → `SALE_PAYMENT_PROOF_REQUIRED` (`extensions.paymentIndex`, `cashboxName`). `SALE_PAYMENT_PROOF_INVALID`: the id is not a confirmed `sale-payment-proof` upload of this idempotency key by the same user, is named twice, or there are more than 10 on one payment. A retry with the same key must carry the same proofs.
- **Seller.** The sale is credited to the calling user. To credit someone else (their bonus is counted from it) pass `sellerId`, picked from `saleSellers(search) { id name }`; anyone else → `SALE_SELLER_INVALID`. Ask who sold when the token's owner is not the seller.

- Payments must cover the lines exactly in each currency (`PAYMENT_SHORTFALL` / `PAYMENT_EXCESS`).
- A line is sold in the item's sale currency. To take another currency name it on the line (`"currency": "UAH"`); the list price is converted at the shop's **own rate** of the day (never NBU); a missing rate → `LEDGER_RATE_MISSING`. The consignor is then owed in the currency the buyer paid; an explicit `consignorPayout` on the line overrides the converted payout.
- Any line may name `consignorPayout`, also one sold in the card's own currency: the payout is then in the line's currency and the line is ordinary (commission = sale price − payout). A card priced 30 000 UAH and owed 450 EUR, sold in UAH with `"consignorPayout": "21000"`, owes the consignor 21 000 UAH, not 450 EUR. When the payout differs from the card's, the line returns `cardPayout` and `cardPayoutCurrency` (plus `payoutConversionRate` only when converted). A line without `consignorPayout` is confirmed as before (the card payout, converted only for a chosen currency other than the item currency).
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
    sellerId sellerName
    lines { id itemId itemName currency salePrice listPrice discountPercent consignorPayout payoutCurrency commission
            haggleAmount haggleNote haggledByName payoutAfterHaggle commissionWithHaggle }
    payments { cashboxId amount currency proofs { evidenceId fileName mediaType } }
    reversedAt reversalReason
  }
}
```

`SaleListFilterInput`: `search`, `status` (`CONFIRMED`, `REVERSED`, `HISTORICAL`), `buyerPartyId`, `consignorPartyId`, `confirmedFrom`, `confirmedBefore`.

## Haggle with the consignor after a sale

When the consignor agrees to take less than the recorded payout (the item was sold cheaper, the shop keeps more), record it on the sale line. The consignor's debt drops by the amount and the shop's commission grows by it; it counts toward the sale's seller in the commission report.

1. Upload the consignor's consent (screenshot of the chat, signed note) to the line: `thub_gql.py upload --owner-type sale-line-haggle --owner-id <sale line id> consent.jpg`. Without it → `SALE_HAGGLE_CONSENT_REQUIRED`.
2. Record:

```graphql
mutation Haggle($i: RecordSaleLineHaggleInput!) {
  recordSaleLineHaggle(input: $i) {
    id lines { id consignorPayout haggleAmount payoutAfterHaggle commissionWithHaggle }
  }
}
```

```json
{ "i": { "idempotencyKey": "<uuid>", "saleLineId": "<sale line id>", "amount": "50.00", "note": "Agreed by phone, consent attached" } }
```

`amount` is in the line's payout currency, above zero and at most the open payout (`SALE_HAGGLE_EXCEEDS_PAYABLE`); `note` is required. One haggle per line (`SALE_HAGGLE_ALREADY_RECORDED`); the sale must be confirmed (`SALE_HAGGLE_SALE_NOT_CONFIRMED`); once a payout covers the line the haggle is agreed on the payout instead (`SALE_HAGGLE_LINE_PAID_OUT`). Reversing the sale reverses its haggles too. Always confirm the amount with the user first.

## Reversal

`reverseSale(input: { idempotencyKey, saleId, reason })` returns the items to their earlier state and reverses the money and the consignor accrual. Always confirm with the user first.

Receipts and other files for a sale: upload with `ownerType: "sale"` ([uploads.md](uploads.md)); list with `evidenceForOwner(ownerType: "sale", ownerId)`.
