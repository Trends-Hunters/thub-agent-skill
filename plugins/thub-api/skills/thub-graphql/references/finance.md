# Finance: consignor debts, payouts, cash, reports

The shop owes a consignor the payout of every sold item. Debts and cash live in a ledger; the API exposes read views and a small set of write calls.

| Need | Call | Permission |
|------|------|------------|
| Who is owed how much now | `consignorPayables`, `payoutQueue` | `payable:read` (+ `payout-plan:read` for the queue) |
| What a consignor is owed, entry by entry | `consignorPayableEntries(consignorPartyId)` | `payable:read` |
| Debts on a past day | `consignorDebtsReport(filters: { day })` | `debts-report:read` |
| Prepare / confirm / reverse a payout | `preparePayout`, `confirmPayout`, `reversePayout` | `payout:create`, `payout:confirm`, `payout:reverse` |
| Prepared payouts waiting | `preparedPayouts` | `payout:read` |
| Consignor confirmation link | `issuePayoutConfirmationLink` | `payout-confirmation:issue` |
| Cashbox statement | `cashboxMovements` | `cash-operation:read` |
| Is there enough cash to pay the consignors | `cashCoverageSummary` | `cashbox:read` + `debts-report:read` |
| Commission by month | `commissionMonth(month, year)` | `commission-report:read` |
| Shop's own exchange rates | `ownDailyRates(date)` | `exchange-rate:read` |

## Debts

```graphql
query Payables($f: ConsignorPayableFilterInput, $after: String) {
  consignorPayables(filters: $f, page: { first: 50, after: $after }) {
    totalCount hasNextPage endCursor
    items { consignorPartyId consignorDisplayName debts { amount currency } latestAccrualAt }
  }
}

query DebtsOnDay($f: DebtsReportFilterInput!) {
  consignorDebtsReport(filters: $f, page: { first: 100 }) {
    token effectiveCutoff zone baseCurrency
    totals { currency debtSum frozenEquivalentSum nonZeroHolderCount }
    items { consignorPartyId consignorDisplayName currencies { currency debt frozenEquivalent } }
  }
}
```

`DebtsReportFilterInput`: `day` (required, `YYYY-MM-DD`), `currency`, `search`, `onlyWithDebt`; pass the returned `token` back to page the same snapshot, and to `consignorDebtsReportEntries(consignorPartyId, token)` for the entries.

## Cash against debts

```graphql
query Coverage {
  cashCoverageSummary {
    day baseCurrency difference hasShortfall isPartial missingRateCurrencies
    earlierRates { currency day }
    currencies { currency cash debt pendingPayouts difference short }
  }
}
```

Per currency: `cash` in active cashboxes, `debt` to consignors (everything accrued, not only due; `pendingPayouts` is already inside it), `difference = cash − debt`, `short` when below zero. The top-level `difference` is the total in `baseCurrency` at the shop's own rate; `isPartial` means the currencies in `missingRateCurrencies` had no usable rate and are left out.

## Payouts

A payout is **prepared** (`PENDING`), then **confirmed** (money leaves the cashboxes, the debt drops) or cancelled; a confirmed one can be reversed.

```graphql
mutation Prepare($i: PreparePayoutInput!) {
  preparePayout(input: $i) { id status currency totalAmount withheldAmount lines { cashboxId amount } }
}

mutation Confirm($i: ConfirmPayoutInput!) {
  confirmPayout(input: $i) { id status confirmedAt enteredAt }
}
```

```json
{ "i": { "idempotencyKey": "<uuid>", "consignorPartyId": "<id>", "currency": "UAH",
         "lines": [ { "cashboxId": "<UAH cashbox>", "amount": "4000.00" } ] } }
```

- `confirmPayout` needs `typedAmount` equal to the total (a typed re-check) and optionally `effectiveDate` (needs `payout:backdate`).
- With the organization setting "client confirmation required", confirmation fails with `PAYOUT_CLIENT_CONFIRMATION_REQUIRED` until the consignor accepts the link from `issuePayoutConfirmationLink(input: { payoutId, minutes })`. The platform does not deliver the link; you do.
- Compensations a consignor owes after a return may be withheld from the next payout (`withheldAmount`); see `payoutWithholdings(consignorPartyId, currency)`.

```graphql
query Prepared {
  preparedPayouts { id consignorPartyId consignorDisplayName currency totalAmount waitingDays clientConfirmationState }
}
```

## Cashbox statement

```graphql
query Statement($filter: CashboxMovementFilterInput, $page: KeysetPageInput) {
  cashboxMovements(filter: $filter, page: $page) {
    totalCount hasNextPage endCursor
    totals { currency totalIn totalOut }
    items { effectiveAt postedAt kind currency amount balanceAfter cashbox { name } owner { type label secondary } }
  }
}
```

Filter: `cashboxIds`, `kinds` (`SALE_PAYMENT`, `PAYOUT`, `CASH_INCOME`, `CASH_EXPENSE`, `CASH_TRANSFER`, `CASH_EXCHANGE`, `REVERSAL`, …), `currency`, `direction` (`IN`/`OUT`), `from`/`to` (days), `search`. `totals` cover the whole filter; `balanceAfter` is filled only for exactly one cashbox and no search. `ledgerGroup(id)` explains one posting.

## Reports

```graphql
query Commission($m: Int!, $y: Int!) {
  commissionMonth(month: $m, year: $y) { currency commissionSum lineCount linesWithoutCommission }
}

query OwnRates($d: String) {
  ownDailyRates(date: $d) { date baseCurrency rows { currency own { rate } nbuRate } }
}
```

File exports run as background jobs: `startQuarterExport` (commission), `requestDebtsReportExport`, `startItemExport`; poll `commissionQuarterExports` / `debtsReportExports` / `myItemExports` and download with the matching `…Download(id)` query. Management reports (`incomeExpenseReport`, `debtAgeingReport`) need `management-report:read`.

Money rule: the shop's documents use its **own** daily rate (`ownDailyRates`), never NBU.
