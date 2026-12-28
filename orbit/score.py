"""Relationship strength, recency and balance.

strength = sum over interactions of  weight x 0.5 ^ (age / half-life)

A private dinner counts far more than a mail, a mail to twenty people counts
for almost nothing, and the 40th copy of the same daily mail counts for less
than the first. Every constant is here so it can be argued with.
"""
from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from datetime import date, datetime

HALF_LIFE = 150          # days
WEIGHT = {"social": 5.0, "meeting": 4.0, "call": 4.0, "chat": 1.5, "email_out": 1.2, "email_in": 0.8,
          "copied": 0.12, "mention": 1.0}
RINGS = (("inner", 6.0), ("working", 2.0), ("outer", 0.35), ("deep", 0.0))


def day(ts: str) -> date:
    return datetime.fromisoformat(ts[:10]).date()


def subject_key(title: str) -> str:
    t = re.sub(r"^((re|rv|fw|fwd|accepted|invitation|updated invitation):\s*)+", "", title.lower())
    return re.sub(r"[^a-zà-ÿ ]+", "", t)[:34].strip()


def touches(interactions: list[dict], reg, as_of: date, social: re.Pattern,
            light: re.Pattern | None = None) -> tuple[dict, dict]:
    """Split interactions into past touches and future dates, per person."""
    past, future = defaultdict(list), defaultdict(list)
    subjects = Counter()
    for i in interactions:
        d = day(i["ts"])
        subject = subject_key(i["title"])
        direct = {}
        for p in i["people"]:
            pid = reg.resolve(p.get("email", ""), p.get("name", ""))
            if pid:
                direct[pid] = True
        named = reg.from_title(i["title"]) if i["kind"] == "meeting" else set()
        for pid in named:
            direct[pid] = True
        copied = {reg.resolve(p.get("email", ""), p.get("name", "")) for p in i.get("cc", [])}
        for pid in {*direct, *(c for c in copied if c)}:
            if d > as_of:
                if pid in direct and not i.get("recurring"):
                    future[pid].append((d.isoformat(), i["title"]))
                continue
            if i["kind"] == "email":
                kind = "copied" if pid not in direct else "email_" + i["direction"]
            elif i["kind"] == "meeting":
                kind = "social" if social.search(i["title"]) else "meeting"
                if i.get("reminder") or light and light.search(i["title"]):
                    kind = "mention"
            else:
                kind = i["kind"]
            w = WEIGHT[kind]
            if kind in ("meeting", "call", "social", "email_out", "email_in"):
                w /= max(1, len(direct)) ** 0.5
            subjects[(pid, subject)] += 1
            repeat = subjects[(pid, subject)]
            if i["kind"] == "email" and repeat > 3 or i.get("recurring") and repeat > 1:
                w /= repeat ** 0.7
            past[pid].append({"d": d, "kind": kind, "w": w, "title": i["title"],
                              "source": i["source"], "dir": i["direction"], "id": i["id"]})
    return past, future


def person_score(ts: list[dict], as_of: date) -> dict:
    # The calendar event and the recording of one call are one conversation.
    best: dict[tuple, dict] = {}
    for t in ts:
        live = t["kind"] in ("meeting", "call", "social")
        key = (t["d"], "live") if live else (t["d"], t["id"])
        if key not in best or t["w"] > best[key]["w"]:
            best[key] = t
    kept = sorted(best.values(), key=lambda t: t["d"])
    strength = sum(t["w"] * 0.5 ** ((as_of - t["d"]).days / HALF_LIFE) for t in kept)
    live = sum(t["w"] * 0.5 ** ((as_of - t["d"]).days / HALF_LIFE) for t in kept
               if t["kind"] in ("meeting", "call", "social"))
    talk = sum(t["w"] * 0.5 ** ((as_of - t["d"]).days / HALF_LIFE) for t in kept
               if t["kind"] == "chat" and t["dir"] == "both")
    if live + talk / 5 < 1.5:            # mail alone never makes an inner circle; a steady two-way chat can
        strength = min(strength, RINGS[0][1] - 0.5)
    direct = [t for t in kept if t["kind"] != "copied"] or kept
    sent = sum(t["kind"] == "email_out" or t["kind"] == "chat" and t["dir"] != "in" for t in kept)
    got = sum(t["kind"] == "email_in" or t["kind"] == "chat" and t["dir"] != "out" for t in kept)
    months = Counter((t["d"].year, t["d"].month) for t in direct)
    trend = []
    y, m = as_of.year, as_of.month
    for _ in range(12):
        trend.append(months[(y, m)])
        y, m = (y - 1, 12) if m == 1 else (y, m - 1)
    return {"strength": round(strength, 3), "count": len(kept), "live": sum(
                t["kind"] in ("meeting", "call", "social") for t in kept),
            "first": kept[0]["d"].isoformat(), "last": direct[-1]["d"].isoformat(),
            "days": (as_of - direct[-1]["d"]).days, "sent": sent, "got": got,
            "channels": dict(Counter(t["source"] for t in kept)), "trend": trend[::-1],
            "recent": [{"d": t["d"].isoformat(), "t": t["title"][:90], "s": t["source"]}
                       for t in direct[-5:][::-1]]}


def ring(strength: float) -> str:
    return next(name for name, floor in RINGS if strength >= floor)


def radius(strength: float) -> float:
    """0 is the centre, 1 the edge. Log scale, continuous inside each ring."""
    edges = [(40.0, 0.14), (RINGS[0][1], 0.34), (RINGS[1][1], 0.56), (RINGS[2][1], 0.78), (0.01, 0.97)]
    s = max(edges[-1][0], min(edges[0][0], strength))
    for (hi, r0), (lo, r1) in zip(edges, edges[1:]):
        if s >= lo:
            f = (math.log(hi) - math.log(s)) / (math.log(hi) - math.log(lo))
            return round(r0 + f * (r1 - r0), 4)
    return edges[-1][1]
