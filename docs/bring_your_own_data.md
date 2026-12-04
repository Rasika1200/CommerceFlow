# Bring your own data

CommerceFlow runs on any e-commerce store's exports. You write one mapping file (SQL),
and you get the same validated warehouse, dbt star schema and tests, dashboard, and the
models the data can support, plus a report on what is wrong with the data and which
features it enables.

```
your exports (CSV / Parquet)
   -> adapter: one SQL SELECT per contract table        adapters/<store>.yml
   -> type checks, defaults, derived tables             ingestion/adapters.py
   -> validation + quarantine with reasons              ingestion/validate.py
   -> data-quality and capability report                artifacts/<store>/data_quality_report.md
   -> dbt models + tests (unchanged for every store)    transformations/
   -> models that the data supports, refusals with reasons otherwise
```

## 1. The data contract

`contract/contract.yml` defines eight canonical tables. Only two are required:

| Table | If your adapter leaves it out |
| :-- | :-- |
| `orders` | required |
| `order_items` | required |
| `customers` | built from orders (one customer per `customer_id`) |
| `products` | built from order lines |
| `sellers` | built from order lines (single-seller stores: one seller, "store") |
| `payments` | one payment per order = line totals + freight, type `not_defined` |
| `reviews` | empty; review analytics switched off |
| `category_translations` | empty; categories shown as given |

Within a table, only columns marked `required` must be mapped; the rest get their default
or NULL. `order_status` uses a fixed vocabulary (`delivered` = completed sale, `canceled`,
`processing`, ...), so map your platform's statuses onto it.

## 2. Start a store

```bash
python -m commerceflow init --source path/to/exports --name "My Store" --currency USD --currency-symbol '$'
```

This writes `configs/my_store.yml` and a starter `adapters/my_store.yml` that lists the
columns of every file it found. Edit the SQL. Each table is a DuckDB `SELECT` whose output
columns use contract names. In the SQL:

- `src('file.csv')` reads a CSV from your export folder (all columns as text; the engine casts)
- `src_parquet('file.parquet')` reads Parquet
- `pii_hash(x)` replaces a value such as an email with a salted SHA-256 hash, so personal
  data never reaches the warehouse (set `COMMERCEFLOW_PII_SALT`)

## 3. Check the mapping (writes nothing)

```bash
python -m commerceflow check --config configs/my_store.yml
```

The engine stops with a clear message if a required table or column is missing. Otherwise
it prints the report: values that did not convert to their type, rows quarantined and why
(negative prices, duplicate keys, statuses outside the vocabulary, delivery before
purchase), which columns you did not provide, and which features are on or off.

## 4. Build

```bash
python -m commerceflow run --config configs/my_store.yml
COMMERCEFLOW_CONFIG=configs/my_store.yml streamlit run dashboard/app.py
COMMERCEFLOW_CONFIG=configs/my_store.yml uvicorn api.main:app
```

Each store gets its own DuckDB file and artifacts folder. The same dbt project and all its
tests run unchanged; to build on Snowflake instead, see [snowflake.md](snowflake.md).

## What each feature needs

| Feature | Needs |
| :-- | :-- |
| Sales, revenue, customers, products | orders + order lines |
| Delivery performance | `delivered_at` and `estimated_delivery_at` on at least half the orders |
| Late-delivery model | the above, at least 2,000 labeled orders and 30 late orders in every evaluation window |
| Review analytics | a `reviews` mapping |
| Payment mix | a `payments` mapping |
| Seller analytics and routes | a `sellers` mapping with locations |
| Customer segments | at least 100 customers |
| Lifetime value (CLV) | at least 100 customers with repeat purchases before the validation window, and a well-defined spend model |

When a feature is off, the dashboard says why and the API returns 503 with the reason.
No numbers are made up to fill the gap.

## Included adapters

| Adapter | Source | Notes |
| :-- | :-- | :-- |
| `adapters/olist.yml` | Olist Kaggle export, 9 CSVs | every feature on |
| `adapters/online_retail_ii.yml` | UCI Online Retail II, one CSV of invoice lines | no delivery dates or reviews; cancellations quarantined; guest lines excluded; postage codes become freight; fees, adjustments and test codes are not sales |
| `adapters/shopify_orders_export.yml` | Shopify admin "Export orders" CSV | emails hashed; order-level fields read from each order's first row; tested on a fixture in Shopify's 71-column format |

## Results on two real stores

Same code, same dbt models and tests; only the adapter differs.

| | Olist (Brazil marketplace) | Online Retail II (UK gift-ware) |
| :-- | --: | --: |
| Adapter | 9 files, 8 tables mapped | 1 file, 3 tables mapped, 3 derived |
| Orders / order lines | 99,441 / 112,650 | 44,876 / 803,411 |
| Rows quarantined | 0 | 18,332 cancellation lines |
| Completed revenue | R$ 15.42M | £ 17.72M |
| Repeat customers (2+ completed orders) | 3.0% | 72.4% |
| dbt tests | 57 pass | 57 pass |
| Late-delivery model | trained (test ROC-AUC 0.64, 2.3x lift) | refused: no delivery dates |
| CLV out-of-time check | 813 predicted vs 700 actual repeat purchases | 6,863 predicted vs 7,150 actual |
| CLV top-decile return rate | 2.4% vs 1.0% | 95.2% vs 45.2% |

The contrast is the point: CLV is weak on Olist because almost nobody buys twice, and
strong on the UK retailer, whose customers return. The same validated model reports both
honestly.
