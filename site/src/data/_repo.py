"""Shared helpers for the site's data loaders: locate the repo and its built stores."""

import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, ROOT)
os.chdir(ROOT)

from commerceflow.config import load_config  # noqa: E402

STORES = ["configs/olist.yml", "configs/online_retail_ii.yml", "configs/shopify_demo.yml"]


def store(path):
    return load_config(path)


def read_json(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path) as f:
        return json.load(f)


def emit(obj):
    json.dump(obj, sys.stdout, default=lambda x: None if x != x else float(x), allow_nan=False)
