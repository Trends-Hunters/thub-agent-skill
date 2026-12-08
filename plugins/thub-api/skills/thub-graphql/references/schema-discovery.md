# Schema discovery

The schema is large (about 160 queries and 190 mutations). Never guess a field: look it up.

## Introspection

```bash
python3 scripts/thub_gql.py introspect --sdl > thub.graphql    # SDL text
python3 scripts/thub_gql.py introspect > thub.schema.json      # raw introspection JSON
grep -n "^type Item " -A60 thub.graphql
grep -nE "^  (items|confirmSale)\(" thub.graphql
```

Introspection needs an authenticated request (a valid API token or session). An anonymous request is refused. The schema shows every operation to every caller; whether *you* may call it is decided at call time by your permissions (`me { permissions }`).

If a server refuses introspection (older deployments switched it off in production entirely: `INTROSPECTION_DISABLED`), take the schema from the THub repository if you have access: `apps/api/schema.graphql` on the branch that is deployed. Tools like Postman, Insomnia or GraphiQL also introspect with the same bearer header.

## Reading the schema efficiently

- Root fields: `type Query {` and `type Mutation {`.
- Inputs end in `Input` (`ConfirmSaleInput`, `ItemListFilterInput`); paged results end in `KeysetPage` / `Page` with `items`, `endCursor`, `hasNextPage`, `totalCount`.
- `Money` is `{ amount currency }`; most finance fields are plain decimal strings next to a `currency` field.
- Dates: `DateTime` is ISO 8601; filters named `from`/`to`/`day`/`createdFrom` take calendar days `YYYY-MM-DD` in the organization time zone.
- `JSON` scalars (`attributes`, `context`) take any JSON object.

## Useful reference queries

```graphql
query Me { me { id name role permissions } }
query States { itemStates { name labelEn labelUk labelRu sellable sortOrder } }
query Places { locations { code name kind active } }
query Brands { brands { id canonicalName aliases } }
query Currencies { currencies { code } }
```
