#!/usr/bin/env python3
"""Rebuild data/codes.csv and data/codes.json from the zenlesscodes.com API.

Standard library only. Run from the repository root: python3 scripts/build.py
"""

from __future__ import annotations

import csv
import json
import re
import sys
import urllib.request
from datetime import date
from pathlib import Path

API_URL = "https://zenlesscodes.com/api/codes"
DATA = Path(__file__).resolve().parent.parent / "data"
COLUMNS = [
    "code",
    "status",
    "rewards",
    "polychromes",
    "discovered_date",
    "expired_date",
    "days_active",
    "regions",
    "verified_at",
    "verified_server",
    "source_count",
]


def clean_rewards(text: str | None) -> str:
    # "Polychrome, ×50, Denny, ×6,666" -> "Polychrome ×50, Denny ×6,666"
    return re.sub(r",\s*(×\s?\d)", r" \1", text or "").strip()


def days_between(start: str | None, end: str | None) -> int | None:
    if not start or not end:
        return None
    try:
        return (date.fromisoformat(end[:10]) - date.fromisoformat(start[:10])).days
    except ValueError:
        return None


def row(c: dict, status: str) -> dict:
    verified = c.get("verified") or {}
    expired = c.get("expired_date") if status == "expired" else None
    days = days_between(c.get("discovered_date"), expired)
    return {
        "code": c["code"],
        "status": status,
        "rewards": clean_rewards(c.get("rewards")),
        "polychromes": int(c.get("polychromes") or 0),
        "discovered_date": c.get("discovered_date"),
        "expired_date": expired,
        "days_active": days if days is not None and days >= 0 else None,
        "regions": "|".join(c.get("regions") or []) or None,
        "verified_at": verified.get("at"),
        "verified_server": verified.get("server"),
        "source_count": len(c.get("sources") or []),
    }


def main() -> int:
    request = urllib.request.Request(
        API_URL,
        headers={"Accept": "application/json", "User-Agent": "zzz-codes-dataset (+https://zenlesscodes.com)"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        raw = json.load(response)

    rows = [row(c, "active") for c in raw["codes"]] + [row(c, "expired") for c in raw.get("expired") or []]
    if len(rows) < 50:
        print(f"only {len(rows)} rows: refusing to overwrite the dataset", file=sys.stderr)
        return 1

    DATA.mkdir(exist_ok=True)
    with open(DATA / "codes.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    snapshot = {
        "source": "https://zenlesscodes.com",
        "license": "CC BY 4.0",
        "snapshot_date": (raw.get("timestamp") or "")[:10],
        "codes": rows,
    }
    (DATA / "codes.json").write_text(json.dumps(snapshot, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    active = sum(1 for r in rows if r["status"] == "active")
    print(f"{len(rows)} codes ({active} active, {len(rows) - active} expired), snapshot {snapshot['snapshot_date']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
