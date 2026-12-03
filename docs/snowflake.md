# Running CommerceFlow on Snowflake

The same dbt project runs on DuckDB (local development and CI) and on Snowflake.
Warehouse-specific SQL lives in `transformations/macros/cross_db.sql` and dispatches on
the adapter, so the models themselves are identical on both. The ML feature mart stays
on DuckDB, where the models are trained.

```
DuckDB raw (validated) --Parquet--> PUT @RAW.OLIST_STAGE --COPY INTO--> RAW.*  (Snowflake)
                                                                          |
                                     dbt build --target snowflake         v
                                     ANALYTICS_STAGING -> ANALYTICS_INTERMEDIATE -> ANALYTICS_MARTS
                                     SNAPSHOTS.DIM_CUSTOMERS_SNAPSHOT (SCD2), 51 tests
```

## Verified run (December 2026, Snowflake trial account)

- **Load:** all 8 raw tables (551,535 rows) were staged as Parquet and copied in, and every row count matched DuckDB.
- **Build:** `dbt build --target snowflake` ran 21 models, the SCD2 snapshot and 51 tests with 0 errors.
- **Reconcile:** `compare_warehouses.py` found every mart row count and business total, including R$ 16,008,872.12 in payments, identical to DuckDB.

| Layered schemas | Querying a mart as `COMMERCEFLOW_ROLE` |
| :---: | :---: |
| ![Schemas](screenshots/snowflake_schemas.png) | ![Query](screenshots/snowflake_query.png) |

dbt's statements in Snowflake query history, all successful on `COMMERCEFLOW_WH`:

![Query history](screenshots/snowflake_query_history.png)

## One-time setup

1. **Key pair (Terminal):**
   ```bash
   mkdir -p ~/.snowflake && cd ~/.snowflake
   openssl genrsa 2048 | openssl pkcs8 -topk8 -nocrypt -out commerceflow_rsa_key.p8
   openssl rsa -in commerceflow_rsa_key.p8 -pubout -out commerceflow_rsa_key.pub
   chmod 600 commerceflow_rsa_key.p8
   grep -v "PUBLIC KEY" commerceflow_rsa_key.pub | tr -d '\n' | pbcopy   # public key -> clipboard
   ```
   The private key (`.p8`) never leaves your machine and is not in the repo.

2. **Snowflake objects (Snowsight):** open a SQL worksheet, paste
   `infrastructure/snowflake/setup.sql`, replace `PASTE_PUBLIC_KEY_HERE` with the
   clipboard contents, and **Run All**. It creates an X-Small warehouse with 60-second
   auto-suspend, a 20-credit resource monitor, a `COMMERCEFLOW_ROLE` role that owns the
   `COMMERCEFLOW` database, and registers your public key on the logged-in user. Use the
   `login_name` from `SHOW USERS` as `SNOWFLAKE_USER`.

## Run

```bash
cd ~/Documents/GitHub/CommerceFlow
python3.11 -m venv .venv && source .venv/bin/activate
pip install ".[dev,snowflake]"
export PYTHONPATH=. SNOWFLAKE_USER=<login name from step 2>

python scripts/download_olist.py
python orchestration/runner.py                    # build + validate locally (DuckDB)
python scripts/load_to_snowflake.py               # Parquet -> stage -> COPY INTO RAW.*
DBT_TARGET=snowflake dbt build --project-dir transformations --profiles-dir transformations
python scripts/compare_warehouses.py              # Snowflake marts == DuckDB marts
```

Done means: all 8 raw tables reconcile on load, `dbt build` passes (21 models, snapshot,
51 tests), and `compare_warehouses.py` reports every check matching.

## Cost

An X-Small warehouse uses 1 credit per hour while running and suspends after 60 seconds
idle. A full load and build takes a few minutes. The resource monitor suspends the
warehouse at 20 credits per month as a hard stop.
