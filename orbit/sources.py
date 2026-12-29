"""Importers for exports a person downloads by hand: LinkedIn, WhatsApp, vCard.

They return the same interaction dicts as ingest.py. LinkedIn connections and
vCards also give plain contacts, which carry no interaction weight.
"""
from __future__ import annotations

import csv
import io
import mailbox
import re
from datetime import datetime
from email.header import decode_header, make_header
from email.utils import getaddresses, parsedate_to_datetime
from pathlib import Path

from .people import fold

MSG = re.compile(
    r"^\u200e?\[?(\d{1,2})[/.](\d{1,2})[/.](\d{2,4}),?\s+(\d{1,2}):(\d{2})(?::\d{2})?"
    r"\s*([ap]\.?\s?m\.?)?\]?\s*(?:-\s*)?([^:]{1,60}): (.*)$", re.I)


def _csv(text: str, first: str) -> list[dict]:
    """LinkedIn puts free-text notes above the header row; skip them."""
    lines = text.lstrip("\ufeff").splitlines()
    start = next((n for n, l in enumerate(lines) if l.lstrip('"').upper().startswith(first)), None)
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
    me = {fold(n) for n in me_names}
    out = []
    for n, r in enumerate(_csv(text, "CONVERSATION ID")):
        sender = (r.get("FROM") or "").strip()
        to = [x.strip() for x in (r.get("TO") or "").split(",") if x.strip()]
        outgoing = fold(sender) in me
        others = to if outgoing else [sender]
        ts = (r.get("DATE") or "").replace(" UTC", "").replace(" ", "T")
        if not ts or not sender:
            continue
        out.append({"id": f"linkedin:{r.get('CONVERSATION ID')}:{ts}:{n}", "source": "linkedin",
                    "kind": "chat", "ts": ts, "title": r.get("CONVERSATION TITLE") or "LinkedIn",
                    "text": (r.get("CONTENT") or "")[:400], "direction": "out" if outgoing else "in",
                    "people": [{"email": "", "name": o} for o in others if fold(o) not in me],
                    "cc": []})
    return out


def _month_first(text: str) -> bool:
    """Phones write 25/12 or 12/25. A number above 12 settles it; otherwise day first."""
    pairs = [(int(m[1]), int(m[2])) for m in map(MSG.match, text.replace("\u202f", " ").splitlines()) if m]
    return any(b > 12 for _, b in pairs) and not any(a > 12 for a, _ in pairs)


def whatsapp_chat(text: str, me_names: set[str], chat: str = "", month_first: bool | None = None) -> list[dict]:
    """One interaction per person and day, so a chatty thread does not drown the rest."""
    me = {fold(n) for n in me_names} | {"you"}  # browser exporters write "You"
    if month_first is None:
        month_first = _month_first(text)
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
        if fold(who) not in me:
            senders.add(who)
    group = len(senders) > 1
    days: dict[tuple, dict] = {}
    for ts, who, body in rows:
        mine = fold(who) in me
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


# Takeout's "All mail Including Spam and Trash" names labels in the account's language.
SKIP_LABELS = {"spam", "trash", "drafts", "draft", "papelera", "borradores", "borrador"}


def mbox(path: Path, me: set[str]) -> list[dict]:
    """A Google Takeout mailbox. Only headers are used; bodies are never kept."""
    def text(value) -> str:
        try:
            return str(make_header(decode_header(str(value or ""))))
        except (LookupError, UnicodeError, ValueError):
            return str(value or "")

    out = []
    for n, m in enumerate(mailbox.mbox(path, create=False)):
        try:
            ts = parsedate_to_datetime(str(m["Date"])).isoformat()
        except (TypeError, ValueError):
            continue
        def people(*headers):
            pairs = getaddresses([str(v) for h in headers for v in m.get_all(h, [])])
            return [{"email": a.lower(), "name": text(name)} for name, a in pairs if "@" in a]
        sender, to, cc = people("From")[:1], people("To"), people("Cc", "Bcc")
        if not sender or m["List-Unsubscribe"]:      # newsletters
            continue
        labels = {x.strip().strip('"').lower() for x in text(m["X-Gmail-Labels"]).split(",")}
        if labels & SKIP_LABELS:
            continue
        outgoing = sender[0]["email"] in me
        direct, weak = (to, cc) if outgoing else (sender, to + cc)
        near = {p["email"] for p in direct}
        out.append({"id": "mail:" + str(m["Message-ID"] or f"{path.stem}:{n}").strip(), "source": "gmail",
                    "kind": "email", "ts": ts, "title": re.sub(r"\s+", " ", text(m["Subject"])).strip(),
                    "text": "", "direction": "out" if outgoing else "in",
                    "people": [p for p in direct if p["email"] not in me],
                    "cc": [p for p in weak if p["email"] not in me | near]})
    return out
