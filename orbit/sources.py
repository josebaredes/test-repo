"""Importers for exports a person downloads by hand: LinkedIn, WhatsApp, vCard.

They return the same interaction dicts as ingest.py. LinkedIn connections and
vCards also give plain contacts, which carry no interaction weight.
"""
from __future__ import annotations

import csv
import io
import re
from datetime import datetime

MSG = re.compile(
    r"^\u200e?\[?(\d{1,2})[/.](\d{1,2})[/.](\d{2,4}),?\s+(\d{1,2}):(\d{2})(?::\d{2})?"
    r"\s*([ap]\.?\s?m\.?)?\]?\s*(?:-\s*)?([^:]{1,60}): (.*)$", re.I)


def _csv(text: str, first: str) -> list[dict]:
    """LinkedIn puts free-text notes above the header row; skip them."""
    lines = text.lstrip("\ufeff").splitlines()
    start = next((n for n, l in enumerate(lines) if l.upper().startswith(first)), None)
    return [] if start is None else list(csv.DictReader(io.StringIO("\n".join(lines[start:]))))


def linkedin_connections(text: str) -> list[dict]:
    out = []
    for r in _csv(text, "FIRST NAME"):
        name = f"{r.get('First Name', '')} {r.get('Last Name', '')}".strip()
        if name:
            out.append({"name": name, "email": (r.get("Email Address") or "").lower(),
                        "org": r.get("Company") or "", "role": r.get("Position") or "",
                        "url": r.get("URL") or "", "since": r.get("Connected On") or ""})
    return out


def linkedin_messages(text: str, me_names: set[str]) -> list[dict]:
    me = {n.lower() for n in me_names}
    out = []
    for n, r in enumerate(_csv(text, "CONVERSATION ID")):
        sender = (r.get("FROM") or "").strip()
        to = [x.strip() for x in (r.get("TO") or "").split(",") if x.strip()]
        outgoing = sender.lower() in me
        others = to if outgoing else [sender]
        ts = (r.get("DATE") or "").replace(" UTC", "").replace(" ", "T")
        if not ts or not sender:
            continue
        out.append({"id": f"linkedin:{r.get('CONVERSATION ID')}:{ts}:{n}", "source": "linkedin",
                    "kind": "chat", "ts": ts, "title": r.get("CONVERSATION TITLE") or "LinkedIn",
                    "text": (r.get("CONTENT") or "")[:400], "direction": "out" if outgoing else "in",
                    "people": [{"email": "", "name": o} for o in others if o.lower() not in me],
                    "cc": []})
    return out


def whatsapp_chat(text: str, me_names: set[str], chat: str = "", month_first: bool = False) -> list[dict]:
    """One interaction per person and day, so a chatty thread does not drown the rest."""
    me = {n.lower() for n in me_names}
    rows, senders = [], set()
    for line in text.splitlines():
        m = MSG.match(line.replace("\u202f", " "))
        if not m:
            continue
        a, b, y, hh, mm, ap, who, body = m.groups()
        day, month = (int(b), int(a)) if month_first else (int(a), int(b))
        hour = int(hh)
        if ap:
            hour = hour % 12 + (12 if ap.lower().startswith("p") else 0)
        year = int(y) + (2000 if len(y) == 2 else 0)
        try:
            ts = datetime(year, month, day, hour, int(mm))
        except ValueError:
            continue
        who = who.strip()
        rows.append((ts, who, body))
        if who.lower() not in me:
            senders.add(who)
    group = len(senders) > 1
    days: dict[tuple, dict] = {}
    for ts, who, body in rows:
        mine = who.lower() in me
        # In a group, my own messages are not aimed at one person.
        for person in ([] if mine and group else senders if mine else [who]):
            d = days.setdefault((ts.date(), person), {"in": 0, "out": 0, "ts": ts, "text": body})
            d["out" if mine else "in"] += 1
    return [{"id": f"whatsapp:{chat or person}:{person}:{day}", "source": "whatsapp", "kind": "chat",
             "ts": d["ts"].isoformat(), "title": chat or f"WhatsApp with {person}",
             "text": d["text"][:200], "messages": d["in"] + d["out"], "group": group,
             "direction": "both" if d["in"] and d["out"] else "out" if d["out"] else "in",
             "people": [{"email": "", "name": person}], "cc": []}
            for (day, person), d in days.items()]


def vcards(text: str) -> list[dict]:
    text = re.sub(r"\r?\n[ \t]", "", text)
    out = []
    for block in re.findall(r"BEGIN:VCARD(.*?)END:VCARD", text, re.S):
        def get(key):
            m = re.search(rf"^(?:item\d+\.)?{key}(?:;[^:\n]*)?:(.*)$", block, re.M)
            return m.group(1).strip() if m else ""
        if get("FN"):
            out.append({"name": get("FN"), "email": get("EMAIL").lower(),
                        "org": get("ORG").strip(";").replace(";", ", "), "role": get("TITLE")})
    return out
