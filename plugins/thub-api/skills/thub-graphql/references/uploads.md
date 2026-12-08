# File uploads (evidence)

Every file — item photo, sale receipt, payout proof, scanned contract — is an *evidence* record attached to an owner. Upload is three steps through a presigned URL:

```graphql
mutation Slot($r: RequestEvidenceUploadInput!) {
  requestEvidenceUpload(input: $r) { uploadUrl evidence { id } }
}
```

```json
{ "r": { "ownerType": "item", "ownerId": "<item id>", "fileName": "IMG_1.HEIC",
         "sizeBytes": 2345678, "claimedMediaType": "image/heic", "label": "MAIN" } }
```

1. `requestEvidenceUpload` → `uploadUrl`.
2. `PUT` the raw bytes to `uploadUrl` (with the same `Content-Type`). No bearer header on this request.
3. Confirm (by the same user):

```graphql
mutation Confirm($id: ID!) {
  confirmEvidenceUpload(id: $id) { id sha256 mediaType duplicate status }
}
```

The helper does all three: `python3 scripts/thub_gql.py upload --owner-type item --owner-id <id> --label MAIN photo.jpg`.

| `ownerType` | Labels |
|-------------|--------|
| `item` | `MAIN`, `DEFECT`, `SET`, `CODE_OR_STAMP`, `OTHER` |
| `sale` | receipts, proofs |
| `offer` | `ACT`, `SIGNATURE_IMAGE`, `SIGNED_ACT` (legacy signing path) |
| `cash-transfer`, `consignor-contract` (`PAPER_CONTRACT`) | proofs, scans |

Read: `evidenceForOwner(ownerType, ownerId) { items { id fileName label mediaType } }`, then `evidenceDownloadUrl(id) { url }` for a short-lived link. Needs `evidence:create` to upload and `evidence:read` to read.
