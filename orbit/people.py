"""Decide who is who.

The profile lists the people worth naming, with every address, spelling and
calendar title that means them. Everyone else with a personal address becomes
a person of their own, so nobody is lost only because they were not curated.
"""
from __future__ import annotations

import re
import unicodedata

NOISE = re.compile(
    r"(no-?reply|do-?not-?reply|donotreply|notifications?@|newsletter|mailer-daemon|opt-out|"
    r"postmaster|@imip\.me\.com|hubspotemail|@resource\.calendar|@group\.calendar|bounce|"
    r"^(info|support|billing|admin|administracion|legal|legales|backoffice|instructions|"
    r"instrucciones|internacional|hello|hola|team|sales|ventas|contact|contacto)@)")


def fold(text: str) -> str:
    text = unicodedata.normalize("NFKD", text or "")
    return re.sub(r"\s+", " ", "".join(c for c in text if not unicodedata.combining(c))).strip().lower()


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", fold(text)).strip("-")


def pretty(name: str, email: str) -> str:
    name = re.sub(r"\s+", " ", (name or "").replace("\xad", "")).strip().strip("'\"")
    if "," in name:
        last, first = [x.strip() for x in name.split(",", 1)]
        name = f"{first} {last}"
    if not name or "@" in name:
        name = re.sub(r"[._\d]+", " ", email.split("@")[0]).strip()
    name = re.sub(r"(?<=[a-z])\d+$", "", name)
    return name.title() if name.isupper() or name.islower() else name


class Registry:
    def __init__(self, profile: dict):
        self.me = {a.lower() for a in profile["me"].get("emails", [])}
        self.me_names = {fold(n) for n in profile["me"].get("names", [])}
        self.exclude = [re.compile(x, re.I) for x in profile.get("exclude", [])]
        self.auto_sector = profile.get("auto_sector", {})
        self.people: dict[str, dict] = {}
        self.by_email: dict[str, str] = {}
        self.by_name: dict[str, str] = {}
        self.titles: list[tuple[re.Pattern, str]] = []
        for p in profile.get("people", []):
            pid = p.get("id") or slug(p["name"])
            self.people[pid] = {**p, "id": pid, "curated": True}
            for e in p.get("emails", []):
                self.by_email[e.lower()] = pid
            for n in [p["name"], *p.get("aliases", [])]:
                self.by_name[fold(n)] = pid
            for t in p.get("titles", []):
                self.titles.append((re.compile(t, re.I), pid))

    def noise(self, email: str) -> bool:
        return bool(NOISE.search(email)) or any(x.search(email) for x in self.exclude)

    def resolve(self, email: str, name: str) -> str | None:
        email = (email or "").lower()
        if email in self.me or fold(name) in self.me_names:
            return None
        if email in self.by_email:
            return self.by_email[email]
        if email and self.noise(email):
            return None
        # Merging on the name alone is only safe with a first and a last name.
        key = fold(pretty(name, email) if name else "")
        if key in self.by_name and (not email or " " in key):
            pid = self.by_name[key]
        elif email or name:
            shown = pretty(name, email)
            pid = slug(shown) or slug(email)
            if pid in self.people:
                pid = slug(email or name + "-2")
            domain = email.split("@")[-1]
            self.people.setdefault(pid, {"id": pid, "name": shown, "emails": [email] if email else [],
                                         "curated": False,
                                         "sector": self.auto_sector.get(domain, self.auto_sector.get("*", ""))})
            if " " in fold(shown):
                self.by_name.setdefault(fold(shown), pid)
        else:
            return None
        if email:
            self.by_email[email] = pid
        return pid

    def from_title(self, title: str) -> set[str]:
        return {pid for rx, pid in self.titles if rx.search(title)}

    def add_contact(self, c: dict) -> str | None:
        pid = self.resolve(c.get("email", ""), c.get("name", ""))
        if pid:
            p = self.people[pid]
            for k in ("org", "role", "url", "since"):
                if c.get(k) and not p.get(k):
                    p[k] = c[k]
        return pid
