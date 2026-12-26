"""Who should meet whom.

Needs and offers are tags with a date and a source line. A pair scores when
one side offers what the other needs:

  fit      how well the tags meet, both directions
  warmth   how well I know the *less* known of the two (an intro needs both)
  fresh    how recently the need was stated

Score = 100 x fit x (0.55 + 0.25 x warmth + 0.20 x fresh), +15% if both gain.
"""
from __future__ import annotations

import math
from datetime import date
from itertools import combinations


def _fresh(need: dict, as_of: date) -> float:
    if not need.get("date"):
        return 0.3
    return 0.5 ** ((as_of - date.fromisoformat(need["date"])).days / 240)


def _fit(needs: list[dict], offers: list[dict], as_of: date) -> list[tuple[float, float, dict, dict]]:
    return [(n.get("weight", 1.0) * o.get("weight", 1.0), _fresh(n, as_of), n, o)
            for n in needs if not n.get("closed") for o in offers if n["tag"] == o["tag"]]


def pairs(people: dict[str, dict], scores: dict[str, dict], as_of: date, blocked=frozenset(),
          floor: float = 35) -> list[dict]:
    pool = [p for p in people.values() if p.get("needs") or p.get("offers")]
    out = []
    for a, b in combinations(pool, 2):
        if frozenset((a["id"], b["id"])) in blocked or a.get("circle") and a.get("circle") == b.get("circle"):
            continue
        ab = _fit(a.get("needs", []), b.get("offers", []), as_of)
        ba = _fit(b.get("needs", []), a.get("offers", []), as_of)
        if not ab and not ba:
            continue
        hits = sorted(ab + ba, key=lambda h: -h[0] * (0.5 + h[1]))
        weakest = min(scores.get(p["id"], {}).get("strength", 0) for p in (a, b))
        warmth = min(1.0, math.log1p(weakest) / math.log1p(6))
        fit, fresh = min(1.0, hits[0][0]), hits[0][1]
        score = 100 * fit * (0.55 + 0.25 * warmth + 0.20 * fresh) * (1.15 if ab and ba else 1)
        if score < floor:
            continue
        out.append({"a": a["id"], "b": b["id"], "score": round(min(100, score)),
                    "fit": round(fit, 2), "warmth": round(warmth, 2), "fresh": round(fresh, 2),
                    "mutual": bool(ab and ba),
                    "why": [{"need": n["text"], "need_date": n.get("date", ""), "need_src": n.get("src", ""),
                             "offer": o["text"], "tag": n["tag"]} for _, _, n, o in hits[:3]]})
    return sorted(out, key=lambda p: -p["score"])
