"""Invented people, so the page can be tried without anyone's data."""
from __future__ import annotations

import json
from datetime import date, timedelta
from pathlib import Path

AS_OF = date(2026, 1, 31)
PEOPLE = [  # name, sector, role, days between contacts, days since last, touches
    ("Ada Moreno", "team", "Co-founder", 3, 1, 60), ("Ben Okafor", "founders", "Founder, Tidewater", 20, 6, 9),
    ("Marco Lindt", "investors", "Partner, Northgate", 25, 15, 8), ("Priya Shah", "mentors", "Former CTO", 40, 130, 5),
    ("Lena Fischer", "founders", "Founder, Ostra", 30, 45, 6), ("Tom Reyes", "friends", "Friend", 14, 9, 12),
    ("Ines Duarte", "friends", "Friend", 30, 100, 6), ("Yuki Tanaka", "mentors", "Operator", 60, 20, 4),
    ("Omar Haddad", "investors", "Angel investor", 50, 210, 3), ("Sofia Rossi", "team", "Designer", 5, 2, 40),
    ("Karl Berg", "founders", "Founder, Fjordline", 90, 400, 2), ("Nia Cole", "friends", "Friend", 45, 60, 4)]


def write(folder: Path) -> tuple[dict, dict, date]:
    items, people = [], []
    for name, sector, role, gap, last, n in PEOPLE:
        email = name.lower().replace(" ", ".") + "@example.com"
        people.append({"name": name, "sector": sector, "role": role, "emails": [email], "value": 3})
        for k in range(n):
            day = AS_OF - timedelta(days=last + gap * k)
            kind = "meeting" if k % 3 == 0 else "email"
            title = f"{'Dinner' if sector == 'friends' else 'Call'} with {name}" if kind == "meeting" else f"Note {k}"
            items.append({"id": f"{email}:{k}", "source": "calendar" if kind == "meeting" else "gmail",
                          "kind": kind, "ts": f"{day}T12:00", "title": title,
                          "direction": "both" if kind == "meeting" else "out" if k % 2 else "in",
                          "people": [{"email": email, "name": name}]})
    (folder / "demo.json").write_text(json.dumps({"interactions": items}), encoding="utf-8")
    by = {p["name"]: p for p in people}
    by["Ben Okafor"]["needs"] = [{"tag": "seed", "text": "Raising a seed round", "date": "2026-01-12", "src": "call"}]
    by["Marco Lindt"]["offers"] = [{"tag": "seed", "text": "Leads seed rounds"}]
    profile = {"demo": True, "me": {"name": "Alex", "emails": ["alex@example.com"], "names": ["Alex"]},
               "sectors": [["team", "Team"], ["founders", "Founders"], ["investors", "Investors"],
                           ["mentors", "Mentors"], ["friends", "Friends"]],
               "social": "dinner", "categories": {"social": "dinner"}, "people": people}
    notes = {"intros": {"ben-okafor|marco-lindt": {
                 "title": "Ben is raising, Marco leads seed rounds", "text": "Ask both before you connect them.",
                 "drafts": [{"to": "Marco", "via": "email", "text": "Hi Marco,\n\nBen is raising a seed round. Want to meet?"}]}},
             "opportunities": [{"id": "priya", "title": "Ask Priya about hiring", "people": ["priya-shah"],
                                "text": "Priya offered to review your plan.", "next": "Send the plan."}],
             "favours": [{"id": "yuki", "title": "Yuki Tanaka", "people": ["yuki-tanaka"], "text": "Reviewed your deck.",
                          "repay": "Share the result."}],
             "insights": [{"figure": "{social_last4}", "title": "Dinners in the last four months, {social_prev4} before that",
                           "text": "Counted from the calendar."}],
             "missing_sources": ["LinkedIn"]}
    return profile, notes, AS_OF
