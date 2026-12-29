"""Turn raw connector dumps into a flat list of interactions.

An interaction is a dict:
  id, source, kind, ts (ISO date-time), title, text, people [{email, name}],
  direction ("in" | "out" | "both")

Supported dumps, recognised by content and not by file name:
  - Gmail thread search JSON      {"threads": [...]}
  - Google Calendar events JSON   {"events": [...]}
  - Outlook search, one JSON object per message, or a JSON list
  - Fireflies transcript list in its text ("toon") format
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

from . import sources


def _addr(value: str) -> str:
    return (value or "").strip().strip("<>").lower()


def _clean(text: str) -> str:
    text = re.sub(r"\s+", " ", html.unescape(text or "")).strip()
    # Account, document and phone numbers: only the last four digits are kept.
    return re.sub(r"\d{4,}(?=\d{4}(?!\d))", "…", text)


def parse_gmail(doc: dict, me: set[str]) -> list[dict]:
    out = []
    for thread in doc.get("threads", []):
        for m in thread.get("messages", []):
            names = {_addr(a.get("emailAddress")): a.get("displayName", "")
                     for a in m.get("addressDisplayNames", [])}
            sender = _addr(m.get("sender"))
            to = [_addr(a) for a in m.get("toRecipients", [])]
            cc = [_addr(a) for a in m.get("ccRecipients", []) + m.get("bccRecipients", [])]
            outgoing = sender in me
            # For an incoming mail only the sender interacted with me; people
            # who were merely copied count as weak co-presence.
            direct = to if outgoing else [sender]
            weak = cc if outgoing else to + cc
            out.append({
                "id": "gmail:" + m["id"], "source": "gmail", "kind": "email",
                "ts": m["date"], "title": _clean(m.get("subject", "")),
                "text": _clean(m.get("snippet", "")),
                "direction": "out" if outgoing else "in",
                "people": [{"email": a, "name": names.get(a, "")} for a in direct if a not in me],
                "cc": [{"email": a, "name": names.get(a, "")} for a in weak
                       if a not in me and a not in direct],
            })
    return out


def parse_calendar(doc: dict, me: set[str]) -> list[dict]:
    out = []
    for e in doc.get("events", []):
        start = e.get("start", {})
        ts = start.get("dateTime") or start.get("date")
        if not ts or e.get("status") == "cancelled":
            continue
        people = []
        for a in e.get("attendees", []):
            email = _addr(a.get("email"))
            if a.get("resource") or a.get("responseStatus") == "declined" or email in me:
                continue
            people.append({"email": email, "name": a.get("displayName", "")})
        # The same meeting can sit on two calendars under different ids.
        key = f"{ts[:16]}|{_clean(e.get('summary', ''))}"
        out.append({
            "id": "cal:" + key, "source": "calendar", "kind": "meeting", "ts": ts,
            "title": _clean(e.get("summary", "")), "text": _clean(e.get("description", ""))[:400],
            "location": e.get("location", ""), "direction": "both",
            "recurring": bool(e.get("recurringEventId")),
            # Google Tasks show up as events; a to-do is not a meeting.
            "reminder": "tasks.google.com" in (e.get("description") or ""), "people": people, "cc": [],
        })
    return out


def parse_outlook(rows: list[dict], me: set[str]) -> list[dict]:
    out = []
    for m in rows:
        if "receivedDateTime" not in m:
            continue
        names = {_addr(r["address"]): r.get("name", "") for r in m.get("namedRecipients", [])}
        sender = _addr(m.get("sender"))
        names[sender] = m.get("senderName", "")
        outgoing = sender in me
        others = [_addr(r) for r in m.get("recipients", [])]
        direct = others if outgoing else [sender]
        out.append({
            "id": "outlook:" + (m.get("internetMessageId") or m["receivedDateTime"] + sender),
            "source": "outlook", "kind": "email", "ts": m["receivedDateTime"],
            "title": _clean(m.get("subject", "")), "text": _clean(m.get("summary", "")),
            "direction": "out" if outgoing else "in",
            "people": [{"email": a, "name": names.get(a, "")} for a in direct if a not in me],
            "cc": [{"email": a, "name": names.get(a, "")} for a in others
                   if a not in me and a not in direct],
        })
    return out


def parse_fireflies(text: str, me: set[str]) -> list[dict]:
    out = []
    for block in re.split(r"\n  - id: ", "\n" + text)[1:]:
        def field(name, default=""):
            m = re.search(rf"^\s*{name}: (.*)$", block, re.M)
            if not m:
                return default
            raw = m.group(1).strip()
            if raw.startswith('"'):
                try:
                    return json.loads(raw)
                except json.JSONDecodeError:
                    return raw.strip('"')
            return "" if raw == "null" else raw
        m = re.search(r"^    participants\[\d+\]: (.*)$", block, re.M)
        emails = [_addr(e) for e in m.group(1).split(",")] if m else []
        out.append({
            "id": "call:" + block.split("\n", 1)[0].strip(), "source": "fireflies",
            "kind": "call", "ts": field("dateString"), "title": _clean(field("title")),
            "text": _clean(field("short_summary")), "actions": field("action_items"),
            "minutes": float(field("duration", "0") or 0), "direction": "both",
            "people": [{"email": e, "name": ""} for e in emails if e and e not in me], "cc": [],
        })
    return out


def parse_text(text: str, me: set[str], me_names: set[str] = frozenset(), name: str = "") -> list[dict]:
    """Recognise one dump and parse it. Unknown content gives an empty list."""
    stripped = text.lstrip("\ufeff \r\n\t")
    if re.match(r"\[\d+\]:\s*\n\s+- id: ", stripped):
        return parse_fireflies(text, me)
    if stripped.lstrip('"').startswith("CONVERSATION ID"):
        return sources.linkedin_messages(text, me_names)
    if any(sources.MSG.match(l.replace("\u202f", " ")) for l in stripped.splitlines()[:20]):
        return sources.whatsapp_chat(text, me_names, chat=name)
    try:
        doc = json.loads(stripped)
    except json.JSONDecodeError:
        rows = []
        for line in stripped.splitlines():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass
        return parse_outlook([r for r in rows if isinstance(r, dict)], me)
    if isinstance(doc, list):
        return parse_outlook([r for r in doc if isinstance(r, dict)], me)
    if not isinstance(doc, dict):
        return []
    if "threads" in doc:
        return parse_gmail(doc, me)
    if "messages" in doc and "historyId" in str(doc)[:4000]:
        return parse_gmail({"threads": [doc]}, me)
    if "events" in doc:
        return parse_calendar(doc, me)
    # Already in our own format: things read by hand or by another tool.
    return [{"cc": [], "text": "", "direction": "both", **i} for i in doc.get("interactions", [])]


def _files(raw: Path):
    return [p for p in sorted(raw.iterdir()) if p.is_file() and not p.name.startswith(".")]


def load_dir(raw: Path, me: set[str], me_names: set[str] = frozenset()) -> list[dict]:
    """Parse every dump in a folder. Overlapping dumps are fine: ids dedupe them."""
    seen: dict[str, dict] = {}
    for path in _files(raw):
        if path.suffix.lower() == ".mbox":
            items = sources.mbox(path, me)
        else:
            items = parse_text(path.read_text(encoding="utf-8", errors="replace"), me, me_names, path.stem)
        for item in items:
            item["title"] = _clean(item["title"])
            seen.setdefault(item["id"], item)
    return sorted(seen.values(), key=lambda i: i["ts"])


def load_contacts(raw: Path) -> list[dict]:
    """Address books: LinkedIn Connections.csv and .vcf files."""
    out = []
    for path in _files(raw):
        if path.suffix.lower() == ".mbox":
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if "BEGIN:VCARD" in text[:200]:
            out += sources.vcards(text)
        elif path.suffix.lower() == ".csv" and "First Name,Last Name" in text[:3000]:
            out += sources.linkedin_connections(text)
    return out
