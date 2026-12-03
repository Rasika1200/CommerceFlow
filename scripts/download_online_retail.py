"""
Download the Online Retail II dataset (UCI Machine Learning Repository, id 502): every
transaction of a UK-based online gift-ware retailer, Dec 2009 to Dec 2011, 1,067,371
invoice lines. Source: Chen, D. (2019), https://doi.org/10.24432/C5CG6D. Non-commercial use.

UCI serves it as a 45 MB Excel file; this script instead fetches the same data from the
`onlineretail2` R package on GitHub (redistributed with the donor's permission), pinned to
a commit, converts it to CSV and verifies the row count.

Usage: python scripts/download_online_retail.py [--dest data/sources/online_retail_ii]
"""

import argparse
import os
import subprocess
import sys
import tempfile

REPO = "https://github.com/allanvc/onlineretail2.git"
COMMIT = "35b2729b7bb4c46831cb4fb4efde29edd3a8dd7e"
EXPECTED_ROWS = 1_067_371


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dest", default="./data/sources/online_retail_ii")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    out = os.path.join(args.dest, "online_retail_ii.csv")
    if os.path.exists(out) and not args.force:
        print(f"{out} already exists (use --force to re-download)")
        return 0
    try:
        import pyreadr
    except ImportError:
        print("pip install pyreadr  (needed to read the R data file)", file=sys.stderr)
        return 1

    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["git", "init", "-q", tmp], check=True)
        subprocess.run(["git", "-C", tmp, "fetch", "-q", "--depth", "1", REPO, COMMIT], check=True)
        subprocess.run(["git", "-C", tmp, "checkout", "-q", "FETCH_HEAD"], check=True)
        df = next(iter(pyreadr.read_r(os.path.join(tmp, "data", "onlineretail2.rda")).values()))

    if len(df) != EXPECTED_ROWS:
        print(f"Row count {len(df):,} != expected {EXPECTED_ROWS:,}", file=sys.stderr)
        return 1
    df["Quantity"] = df["Quantity"].astype("int64")
    df["CustomerID"] = df["CustomerID"].astype("Int64")      # 13085.0 -> 13085, missing stays empty
    os.makedirs(args.dest, exist_ok=True)
    df.to_csv(out, index=False)
    print(f"Wrote {out}: {len(df):,} rows, {df.InvoiceDate.min()} to {df.InvoiceDate.max()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
