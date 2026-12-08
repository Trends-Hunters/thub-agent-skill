# Items: search, card, photos, moves, states

Permissions: `item:read` to read; `item-price:read` to see prices (otherwise `pricesHidden: true` and amounts are null); `evidence:read` for photos; `item-location:move` or `item:update` to move; `item:update` to change state.

## Search

```graphql
query Items($f: ItemListFilterInput, $after: String) {
  items(filters: $f, page: { first: 50, after: $after }) {
    totalCount hasNextPage endCursor
    items {
      id article name brandName state availability type
      salePrice { amount currency } consignorPayout { amount currency } pricesHidden
      consignor { id displayName }
      location { code name }
      mainPhoto { picture { thumb card } }
    }
  }
}
```

`ItemListFilterInput` (all optional):

- `search` — name substring, brand name or alias, or an article as typed: `TH-00000013`, `th 13`, `тн13`, just `13`, or the old form `НФ-00000013` / `nf 13` (all articles are `TH-…` now).
- `states: ["IN_SALE"]`, `availability: IN_STOCK | SOLD`, `archive: ACTIVE | ARCHIVED | ALL`.
- `consignorPartyId` / `consignorPartyIds`, `brandId` / `brandIds`, `locationId` / `locationIds`, `type` / `types`, `currency` / `currencies`.
- `createdFrom` / `createdTo` — calendar days `YYYY-MM-DD`, inclusive, organization time zone.
- `salePriceMin/Max`, `consignorPayoutMin/Max` (need `item-price:read`), `sortBy` (`CREATED_AT`, `ARTICLE`, `NAME`, `BRAND`, `SALE_PRICE`, …), `sortDir: ASC | DESC`.
- The default list hides `NOT_ACCEPTED`.

## Card, history, photos, moves

```graphql
query ItemCard($id: ID!) {
  item(id: $id) {
    id article name brandName brandRaw brandReview state type condition color size serialNumber
    description defects attributes currency salePriceCurrency
    salePrice { amount currency } consignorPayout { amount currency } pricesHidden
    consignor { id displayName } location { code name }
    acceptedAt soldAt soldSaleId returnId
  }
  itemHistory(id: $id) { fromState toState actorKind actorName note trigger { type id } }
  itemMoves(id: $id) { fromLocation { code } toLocation { code } actorKind note }
  itemPhotos(id: $id) { id kind position downloadUrl mediaType }
}
```

## Reference data

```graphql
query ItemRefs {
  itemStates { name labelEn labelUk labelRu sellable }
  locations { code name kind active }
  brands { id canonicalName aliases }
}
```

Item types: `GARMENT`, `JEWELLERY` (attribute `material` required), `GLASSES` (`kind`), `WATCH` (`model`), `ACCESSORY`, `PERFUME` (`volume`, `remaining`), `OTHER`. Conditions: `WITH_TAG`, `EXCELLENT`, `GOOD`, `VINTAGE`.

## Move and change state

```graphql
mutation Move($id: ID!, $to: String!, $note: String) {
  moveItem(id: $id, locationCode: $to, note: $note) { id toLocation { code name } }
}

mutation Transition($id: ID!, $to: String!, $note: String) {
  transitionItem(id: $id, toState: $to, note: $note) { id state }
}
```

- Moves are append-only records; `itemMoves` lists them newest first.
- `transitionItem` moves between business states. Moves into or out of `SOLD`, `DRAFT`, `NOT_ACCEPTED`, `AWAITING_RETURN`, `RETURN` are refused — those follow from sales, intake and returns.
- Only items in a sellable state (`itemStates.sellable`: `IN_SALE`, `RESERVED`, `AWAITING_PAYMENT`, `PAID_AWAITING_HANDOVER`, `AWAITING_SHIPMENT`) can be sold.

## Photos

Upload with `ownerType: "item"` and `label` one of `MAIN`, `DEFECT`, `SET`, `CODE_OR_STAMP`, `OTHER` — see [uploads.md](uploads.md). JPEG, PNG, WebP, AVIF, HEIC/HEIF (iPhone photos as they are; HEIC is converted to AVIF on confirmation). Re-uploading the same picture returns the existing record with `duplicate: true`. Reorder with `reorderItemPhotos`, change kind with `setItemPhotoKind`, remove with `removeItemPhoto(itemId, photoId, reason)`.
