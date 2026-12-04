"""
CommerceFlow command line.

    python -m commerceflow check --config configs/mystore.yml   validate the mapping only
    python -m commerceflow run   --config configs/mystore.yml   full pipeline + models
    python -m commerceflow init  --source path/to/exports --name "My Store"
                                                                write a starter config and adapter

`check` runs the adapter and prints the data-quality and capability report without
touching the warehouse, so a new store can iterate on its mapping quickly.
"""

import argparse
import os
import subprocess
import sys

import yaml

from commerceflow.config import activate
from commerceflow.quality import render_markdown


def cmd_check(args) -> int:
    from commerceflow.quality import assess_capabilities
    from ingestion.adapters import AdapterError, AdapterRunner
    from ingestion.validate import DataValidator

    cfg = activate(args.config)
    try:
        frames, mapping = AdapterRunner(cfg.adapter, cfg.source_dir).run()
    except AdapterError as e:
        print(f"Mapping error: {e}", file=sys.stderr)
        return 2
    validator = DataValidator(quarantine_dir=os.path.join(cfg.artifacts_dir, "check_quarantine"))
    validation = {t: validator.validate(f, t)[2] for t, f in frames.items()}
    stats = {t: {"non_null_share": {c: float(f[c].notna().mean()) if len(f) else 0.0 for c in f.columns}}
             for t, f in frames.items()}
    report = {
        "store": cfg.name, "adapter": cfg.adapter, "generated_at": "check (nothing written to the warehouse)",
        "tables": {r.table: {**r.__dict__, "rows_loaded": validation[r.table]["records_written"],
                             "rows_quarantined": validation[r.table]["records_rejected"],
                             "quarantine_reasons": validation[r.table].get("rejection_reasons", {})}
                   for r in mapping},
        "capabilities": assess_capabilities(mapping, validation, stats),
    }
    print(render_markdown(report))
    return 0


def _run(cmd: list[str]) -> None:
    print(f"\n$ {' '.join(cmd)}", flush=True)
    subprocess.run(cmd, check=True, env={**os.environ, "PYTHONPATH": os.getcwd()})


def cmd_run(args) -> int:
    cfg = activate(args.config)
    print(f"CommerceFlow: building '{cfg.name}' into {cfg.duckdb_path}")
    _run([sys.executable, "orchestration/runner.py"])
    if not args.skip_ml:
        _run([sys.executable, "ml/train_late_delivery.py"])
        _run([sys.executable, "ml/customer_value.py"])
        _run([sys.executable, "ml/decision_policy.py"])
    print(f"\nDone. Data-quality report: {cfg.quality_report_path.replace('.json', '.md')}")
    print(f"Dashboard: COMMERCEFLOW_CONFIG={args.config} streamlit run dashboard/app.py")
    return 0


STARTER_ADAPTER = """# Starter adapter for {name}. Replace each SELECT so its output columns use the
# contract names (contract/contract.yml). Only orders and order_items are required;
# customers, products, sellers and payments are derived if you leave them out, and
# reviews / category_translations are optional. Run:
#   python -m commerceflow check --config {config}
name: {slug}
description: {name} export

# Files found in {source}:
{files}

tables:
  orders:
    sql: |
      SELECT order_number AS order_id, customer_email AS customer_id,
             'delivered' AS order_status, created_at AS purchased_at
      FROM src('{first}')

  order_items:
    sql: |
      SELECT order_number AS order_id,
             row_number() OVER (PARTITION BY order_number ORDER BY sku) AS order_item_id,
             sku AS product_id, quantity, price AS unit_price
      FROM src('{first}')
"""


def cmd_init(args) -> int:
    import duckdb

    slug = args.slug or "".join(ch if ch.isalnum() else "_" for ch in args.name.lower()).strip("_")
    files = sorted(f for f in os.listdir(args.source) if f.lower().endswith((".csv", ".parquet")))
    if not files:
        print(f"No CSV or Parquet files in {args.source}", file=sys.stderr)
        return 2
    lines = []
    for f in files:
        reader = "read_parquet" if f.lower().endswith(".parquet") else "read_csv"
        cols = [r[0] for r in duckdb.sql(f"DESCRIBE SELECT * FROM {reader}('{os.path.join(args.source, f)}')").fetchall()]
        lines.append(f"#   {f}: {', '.join(cols)}")
    config_path, adapter_path = f"configs/{slug}.yml", f"adapters/{slug}.yml"
    for p in (config_path, adapter_path):
        if os.path.exists(p) and not args.force:
            print(f"{p} exists; use --force to overwrite", file=sys.stderr)
            return 2
    with open(adapter_path, "w") as f:
        f.write(STARTER_ADAPTER.format(name=args.name, slug=slug, config=config_path, source=args.source,
                                       files="\n".join(lines), first=files[0]))
    with open(config_path, "w") as f:
        yaml.safe_dump({"name": args.name, "slug": slug,
                        "currency": {"code": args.currency, "symbol": args.currency_symbol},
                        "source": {"adapter": adapter_path, "path": args.source},
                        "warehouse": {"duckdb_path": f"./data/{slug}.duckdb"},
                        "artifacts_dir": f"./artifacts/{slug}"}, f, sort_keys=False)
    print(f"Wrote {config_path} and {adapter_path} (columns of each file listed at the top).")
    print(f"Next: edit the SQL in {adapter_path}, then: python -m commerceflow check --config {config_path}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="commerceflow", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="command", required=True)
    c = sub.add_parser("check", help="run the adapter and print the data-quality report")
    c.add_argument("--config", default="configs/olist.yml")
    r = sub.add_parser("run", help="ingest, build and test the warehouse, train models")
    r.add_argument("--config", default="configs/olist.yml")
    r.add_argument("--skip-ml", action="store_true")
    i = sub.add_parser("init", help="write a starter config and adapter for a folder of exports")
    i.add_argument("--source", required=True)
    i.add_argument("--name", required=True)
    i.add_argument("--slug")
    i.add_argument("--currency", default="USD")
    i.add_argument("--currency-symbol", default="$")
    i.add_argument("--force", action="store_true")
    args = ap.parse_args(argv)
    return {"check": cmd_check, "run": cmd_run, "init": cmd_init}[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
