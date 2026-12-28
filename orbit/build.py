"""raw dumps + private profile + private suggestions -> one data object -> HTML."""
from __future__ import annotations

import json
import math
import re
from collections import Counter
from datetime import date
from pathlib import Path

from . import ingest, life, match, score
from .people import Registry

HERE = Path(__file__).parent
SOURCE_NAMES = {"gmail": "Gmail", "calendar": "Calendar", "outlook": "Outlook", "fireflies": "Call notes",
                "linkedin": "LinkedIn", "whatsapp": "WhatsApp"}


def layout(nodes: list[dict], sectors: list[list[str]]) -> None:
    """Angles. Each sector gets an arc; inside it people spread out so that
    neighbours in angle sit at different distances, which keeps labels apart."""
    counts = Counter(n["sector"] for n in nodes)
    used = [s for s in sectors if counts[s[0]]]
    size = {s[0]: 6 + counts[s[0]] ** 0.8 for s in used}
    total, at = sum(size.values()), -math.pi / 2 - math.pi / 8
    for key, _ in used:
        arc = 2 * math.pi * size[key] / total
        group = sorted((n for n in nodes if n["sector"] == key), key=lambda n: n["r"])
        for k, n in enumerate(group):
            n["a"] = round(at + arc * (0.07 + 0.86 * ((k * 0.6180339887 + 0.5) % 1)), 4)
        for s in sectors:
            if s[0] == key:
                s[2:] = [round(at, 4), round(at + arc, 4)]
        at += arc


def build(raw: Path, profile: dict, notes: dict, as_of: date) -> dict:
    reg = Registry(profile)
    items = ingest.load_dir(raw, reg.me, reg.me_names)
    for c in ingest.load_contacts(raw):
        reg.add_contact(c)
    flag = re.compile(profile.get("social", "$^"), re.I)
    light = re.compile(profile["light"], re.I) if profile.get("light") else None
    past, future = score.touches(items, reg, as_of, flag, light)
    scores = {pid: score.person_score(t, as_of) for pid, t in past.items()}
    # "I know this person better than my mailbox does": a ring set by hand.
    for pid, p in reg.people.items():
        if p.get("ring") and pid in scores:
            floor = dict(score.RINGS)[p["ring"]] * 1.5
            scores[pid]["strength"] = max(scores[pid]["strength"], floor)

    nodes = []
    for pid, p in reg.people.items():
        s = scores.get(pid)
        if not s and not p.get("curated") and not p.get("org"):
            continue
        s = s or {"strength": 0, "count": 0, "live": 0, "first": "", "last": "", "days": None, "sent": 0,
                  "got": 0, "channels": {}, "trend": [0] * 12, "recent": []}
        nodes.append({"id": pid, "name": p["name"], "role": p.get("role", ""), "org": p.get("org", ""),
                      "sector": p.get("sector") or "earlier", "value": p.get("value", 0),
                      "r": score.radius(s["strength"]), "ring": score.ring(s["strength"]), **s,
                      "next": sorted(set(future.get(pid, [])))[:2],
                      "needs": [n for n in p.get("needs", []) if not n.get("closed")],
                      "offers": p.get("offers", [])})
    sectors = [list(s) for s in profile["sectors"]]
    layout(nodes, sectors)
    by_id = {n["id"]: n for n in nodes}

    written = {frozenset(k.split("|")): v for k, v in notes.get("intros", {}).items()}
    intros = []
    for m in match.pairs(reg.people, scores, as_of,
                         blocked={k for k, v in written.items() if v.get("skip")}):
        intros.append({**m, **written.get(frozenset((m["a"], m["b"])), {})})

    # Important people who used to be close enough to call and have gone quiet.
    cold = [n for n in nodes if n["value"] >= 3 and n["sector"] not in ("team", "earlier")
            and n["days"] is not None and n["days"] >= 75 and not n["next"]
            and not reg.people[n["id"]].get("ring")]
    cold.sort(key=lambda n: -n["days"])

    known = [i for i in items if score.day(i["ts"]) <= as_of]
    ids = {t["id"] for ts in past.values() for t in ts}
    total = sum(s["strength"] for s in scores.values()) or 1
    share = Counter()
    for pid, s in scores.items():
        share[reg.people[pid].get("sector") or "earlier"] += s["strength"]
    trends = life.series(items, profile.get("categories", {}), as_of)
    trends["new_people"] = life.new_people(scores, reg.people, as_of)
    soc, plan = trends["one_off"].get("social", [0] * 13), trends["planned"].get("sport", [0] * 13)
    talent = [n for n in nodes if n["sector"] == "talent" and n["live"]]
    advisors = [n for n in nodes if n["sector"] == "advisors"]
    facts = {"social_last4": sum(soc[-4:]), "social_prev4": sum(soc[-8:-4]),
             "sport_planned": round(sum(plan[-12:]) / 12), "sport_logged": sum(trends["one_off"].get("sport", [])),
             "talent": len(talent), "talent_quiet": sum(n["days"] > 180 for n in talent),
             "advisors": len(advisors), "advisors_quiet": sum((n["days"] or 999) > 180 for n in advisors),
             "work_share": round(100 * sum(share[k] for k in profile.get("work_sectors", ["team"])) / total),
             "recorded_half": sum(trends["one_off"].get("recorded calls", [])[-6:]),
             "recorded_prev": sum(trends["one_off"].get("recorded calls", [])[-12:-6])}

    def fill(x):
        if isinstance(x, str):
            return re.sub(r"\{(\w+)\}", lambda m: str(facts.get(m.group(1), m.group(0))), x)
        if isinstance(x, list):
            return [fill(v) for v in x]
        return {k: fill(v) for k, v in x.items()} if isinstance(x, dict) else x

    channels = Counter(i["source"] for i in known if i["id"] in ids)
    return {"me": profile["me"]["name"], "as_of": as_of.isoformat(), "sectors": [s for s in sectors if len(s) == 4],
            "nodes": nodes, "intros": intros, "opportunities": fill(notes.get("opportunities", [])),
            "favours": fill(notes.get("favours", [])), "insights": fill(notes.get("insights", [])),
            "cold": [n["id"] for n in cold], "trends": trends, "facts": facts,
            "sources": [{"name": SOURCE_NAMES.get(k, k), "n": v} for k, v in channels.most_common()]
                       + notes.get("read_only_sources", []),
            "missing": notes.get("missing_sources", []),
            "totals": {"conversations": len(ids), "relationships": len(scores),
                       "since": min((i["ts"][:4] for i in known), default="")},
            "demo": bool(profile.get("demo")),
            "unknown_people": sorted({x for o in [*notes.get("opportunities", []), *notes.get("favours", [])]
                                      for x in o.get("people", []) if x not in by_id})}


def render(data: dict) -> str:
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return (HERE / "page.html").read_text(encoding="utf-8").replace("/*DATA*/null", blob, 1)
