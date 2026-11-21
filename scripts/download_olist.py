"""
Download the Brazilian E-Commerce Public Dataset by Olist (~100k orders, 2016-2018).

Primary source is Kaggle (https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce,
license CC BY-NC-SA 4.0). Kaggle needs an API token, so by default this script pulls
the same CSVs from a public GitHub mirror pinned to a fixed commit, which also lets CI
run on the real data without credentials. Row counts are checked after download.

Usage:
    python scripts/download_olist.py [--dest data/raw] [--force]
"""

import argparse
import csv
import os
import sys
import urllib.request

MIRROR_COMMIT = "fa0cc6d1aff713d3c8b9a1e633b56889881848bf"
BASE_URL = (
    "https://raw.githubusercontent.com/spdrio/Brazilian-E-Commerce-Public-Dataset-by-Olist/"
    f"{MIRROR_COMMIT}/files"
)

# Expected row counts of the official release (header excluded)
EXPECTED_ROWS = {
    "olist_orders_dataset.csv": 99441,
    "olist_order_items_dataset.csv": 112650,
    "olist_customers_dataset.csv": 99441,
    "olist_products_dataset.csv": 32951,
    "olist_order_payments_dataset.csv": 103886,
    "olist_order_reviews_dataset.csv": 100000,
    "olist_sellers_dataset.csv": 3095,
    "product_category_name_translation.csv": 71,
}


def count_rows(path: str) -> int:
    with open(path, newline="", encoding="utf-8") as f:
        return sum(1 for _ in csv.reader(f)) - 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--dest", default=os.getenv("DATA_RAW_DIR", "./data/raw"))
    parser.add_argument("--force", action="store_true", help="re-download existing files")
    args = parser.parse_args()
    os.makedirs(args.dest, exist_ok=True)

    failed = []
    for name, expected in EXPECTED_ROWS.items():
        path = os.path.join(args.dest, name)
        if args.force or not os.path.exists(path):
            print(f"downloading {name} ...")
            urllib.request.urlretrieve(f"{BASE_URL}/{name}", path)
        rows = count_rows(path)
        status = "ok" if rows == expected else f"MISMATCH (expected {expected})"
        print(f"  {name:<42} {rows:>8,} rows  {status}")
        if rows != expected:
            failed.append(name)

    if failed:
        print(f"Row-count check failed for: {', '.join(failed)}", file=sys.stderr)
        return 1
    print("All Olist tables present and verified.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
