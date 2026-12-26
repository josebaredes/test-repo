"""Counts per month, from the calendar. No interpretation here, only counts.

Repeating events are plans, not proof that something happened, so they are
kept apart from one-off entries.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from datetime import date

from .score import day


def months_back(as_of: date, n: int) -> list[str]:
    y, m, out = as_of.year, as_of.month, []
    for _ in range(n):
        out.append(f"{y}-{m:02d}")
        y, m = (y - 1, 12) if m == 1 else (y, m - 1)
    return out[::-1]


def series(interactions: list[dict], categories: dict[str, str], as_of: date, n: int = 13) -> dict:
    rx = {k: re.compile(v, re.I) for k, v in categories.items()}
    months = months_back(as_of, n)
    one_off, planned = defaultdict(Counter), defaultdict(Counter)
    for i in interactions:
        if i["kind"] not in ("meeting", "call") or day(i["ts"]) > as_of:
            continue
        for k, r in rx.items():
            if i["kind"] == "meeting" and r.search(i["title"]):
                (planned if i.get("recurring") else one_off)[k][i["ts"][:7]] += 1
        if i["source"] == "fireflies":
            one_off["recorded calls"][i["ts"][:7]] += 1
    keys = list(rx) + ["recorded calls"]
    return {"months": months, "one_off": {k: [one_off[k][m] for m in months] for k in keys},
            "planned": {k: [planned[k][m] for m in months] for k in rx}}


def new_people(scores: dict[str, dict], people: dict[str, dict], as_of: date, n: int = 13) -> list[int]:
    """People with a first meeting or call in each month."""
    c = Counter(s["first"][:7] for pid, s in scores.items() if s["live"])
    return [c[m] for m in months_back(as_of, n)]
