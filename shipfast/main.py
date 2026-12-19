"""T10: the pipeline.

    python -m shipfast.main --data data --out out --api-url http://localhost:8000 --api-key dev-key [--dsn ...]
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

import pandas as pd

from .api import ApiClient
from .cleaning import clean_shipments, load_reference, read_shipments
from .events import delivery_metrics, read_events
from .load import load_shipments
from .report import carrier_report

TIME = "%Y-%m-%d %H:%M:%S"
DATE = "%Y-%m-%d"


def fmt_column(values, pattern):
    result = []
    for value in values:
        if pd.isna(value):
            result.append("")
        else:
            result.append(format(value, pattern))
    return result


def bool_column(values):
    result = []
    for value in values:
        if pd.isna(value):
            result.append("")
        elif value:
            result.append("true")
        else:
            result.append("false")
    return result


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--api-url", required=True)
    ap.add_argument("--api-key", required=True)
    ap.add_argument("--dsn", help="optional: also load the clean shipments into PostgreSQL")
    a = ap.parse_args(argv)

    data = pathlib.Path(a.data)
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    carriers, cities = load_reference(data)
    raw = read_shipments(data / "shipments.csv")
    clean, rejects = clean_shipments(raw, carriers, cities)
    events, stats = read_events(data / "events")
    metrics = delivery_metrics(clean, events)

    client = ApiClient(a.api_url, a.api_key)
    report = carrier_report(clean, metrics, carriers, client.get_rate)
    customers = client.get_all_customers()

    if a.dsn:
        load_shipments(clean, a.dsn)

    clean_out = clean.copy()
    clean_out["created_at"] = fmt_column(clean["created_at"], TIME)
    clean_out["promised_date"] = fmt_column(clean["promised_date"], DATE)
    clean_out["weight_kg"] = fmt_column(clean["weight_kg"], ".3f")
    clean_out["cost"] = fmt_column(clean["cost"], ".2f")
    clean_out["updated_at"] = fmt_column(clean["updated_at"], TIME)
    clean_out.to_csv(out / "clean_shipments.csv", index=False)

    rejects.to_csv(out / "rejects.csv", index=False)

    metrics_out = metrics.copy()
    metrics_out["delivered_at"] = fmt_column(metrics["delivered_at"], TIME)
    metrics_out["transit_hours"] = fmt_column(metrics["transit_hours"], ".2f")
    metrics_out["on_time"] = bool_column(metrics["on_time"])
    metrics_out.to_csv(out / "delivery_metrics.csv", index=False)

    report_out = report.copy()
    report_out["on_time_rate"] = fmt_column(report["on_time_rate"], ".4f")
    report_out["avg_transit_hours"] = fmt_column(report["avg_transit_hours"], ".2f")
    report_out["revenue_usd"] = fmt_column(report["revenue_usd"], ".2f")
    report_out.to_csv(out / "carrier_report.csv", index=False)

    by_reason = {}
    for reason, count in rejects["reason"].value_counts().items():
        by_reason[reason] = int(count)
    summary = {
        "rows_read": len(raw),
        "clean": len(clean),
        "rejected": len(rejects),
        "rejects_by_reason": by_reason,
        "events": stats,
        "customers": len(customers),
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
