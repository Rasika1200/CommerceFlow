"""
Data-quality and capability report for a store, written after every ingestion.

It answers the two questions a new store has: "what is wrong with my data?" (type
conversion failures, quarantined rows and why, missing optional data) and "which
CommerceFlow features can my data support?" (the capability checks).
"""

import json
import os
from dataclasses import asdict
from datetime import UTC, datetime

# A capability is on when the share of rows with the needed data reaches the threshold
CAPABILITY_RULES = {
    "core_sales_analytics": "Orders, line items, revenue, customers, products",
    "delivery_performance": "On-time rate and delivery times (needs delivered_at and estimated_delivery_at)",
    "late_delivery_model": "Late-delivery risk model (needs enough delivered orders with promised dates)",
    "review_analytics": "Review scores and their link to delivery (needs reviews)",
    "payment_mix": "Payment types and instalments (needs a payments mapping)",
    "seller_analytics": "Seller performance and seller-to-customer routes (needs sellers with a location)",
    "customer_value_models": "RFM segments always; CLV needs enough repeat customers",
}


def _share(frame_stats: dict, table: str, column: str) -> float:
    return frame_stats.get(table, {}).get("non_null_share", {}).get(column, 0.0)


def assess_capabilities(mapping, validation, stats) -> dict:
    sources = {r.table: r.source for r in mapping}
    rows = {r.table: validation[r.table]["records_written"] for r in mapping}
    delivered_dates = min(_share(stats, "orders", "delivered_at"), _share(stats, "orders", "estimated_delivery_at"))
    caps = {
        "core_sales_analytics": (rows["orders"] > 0 and rows["order_items"] > 0, f"{rows['orders']:,} orders"),
        "delivery_performance": (delivered_dates >= 0.5,
                                 f"{delivered_dates:.0%} of orders have delivery and promised dates"),
        "late_delivery_model": (delivered_dates >= 0.5 and rows["orders"] >= 2000,
                                "needs >= 50% of orders with both dates and >= 2,000 orders; "
                                "final check (enough late orders) runs at training time"),
        "review_analytics": (rows["reviews"] > 0, f"{rows['reviews']:,} reviews"
                             if rows["reviews"] else "no reviews mapped"),
        "payment_mix": (sources["payments"] == "mapped", "mapped" if sources["payments"] == "mapped"
                        else "payments derived from line items as one 'not_defined' payment per order"),
        "seller_analytics": (sources["sellers"] == "mapped" and _share(stats, "sellers", "state") > 0.5,
                             "mapped with locations" if sources["sellers"] == "mapped" else "no sellers mapped"),
        "customer_value_models": (rows["customers"] > 0, "RFM on; CLV checked at scoring time"),
    }
    return {k: {"enabled": bool(v[0]), "detail": v[1], "what": CAPABILITY_RULES[k]} for k, v in caps.items()}


def write_quality_report(cfg, mapping_reports, validation, frames_stats: dict | None = None) -> dict:
    stats = frames_stats or {}
    report = {
        "store": cfg.name,
        "adapter": cfg.adapter,
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "tables": {
            r.table: {
                **asdict(r),
                "rows_loaded": validation[r.table]["records_written"],
                "rows_quarantined": validation[r.table]["records_rejected"],
                "quarantine_reasons": validation[r.table].get("rejection_reasons", {}),
                "non_null_share": stats.get(r.table, {}).get("non_null_share", {}),
            }
            for r in mapping_reports
        },
        "capabilities": assess_capabilities(mapping_reports, validation, stats),
    }
    os.makedirs(os.path.dirname(cfg.quality_report_path), exist_ok=True)
    with open(cfg.quality_report_path, "w") as f:
        json.dump(report, f, indent=2, default=str)
    with open(cfg.quality_report_path.replace(".json", ".md"), "w") as f:
        f.write(render_markdown(report))
    return report


def render_markdown(report: dict) -> str:
    lines = [f"# Data-quality report: {report['store']}", "",
             f"Adapter `{report['adapter']}`, generated {report['generated_at']}.", "",
             "## Capabilities", "", "| Feature | Status | Detail |", "| :-- | :-- | :-- |"]
    for c in report["capabilities"].values():
        lines.append(f"| {c['what']} | {'on' if c['enabled'] else 'off'} | {c['detail']} |")
    lines += ["", "## Tables", "", "| Table | Source | Rows loaded | Quarantined | Columns not provided |",
              "| :-- | :-- | --: | --: | :-- |"]
    for name, t in report["tables"].items():
        lines.append(f"| {name} | {t['source']} | {t['rows_loaded']:,} | {t['rows_quarantined']:,} | "
                     f"{', '.join(t['columns_defaulted']) or '-'} |")
    issues = [(n, t) for n, t in report["tables"].items() if t["cast_failures"] or t["quarantine_reasons"]]
    lines += ["", "## Issues found", ""]
    if not issues:
        lines.append("None: every value converted to its contract type and passed validation.")
    for name, t in issues:
        for col, n in t["cast_failures"].items():
            lines.append(f"- `{name}.{col}`: {n:,} values could not be read as the contract type and were set to NULL")
        for reason, n in t["quarantine_reasons"].items():
            lines.append(f"- `{name}`: {n:,} rows quarantined: {reason}")
    return "\n".join(lines) + "\n"
