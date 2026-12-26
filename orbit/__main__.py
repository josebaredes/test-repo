"""python -m orbit build | demo"""
from __future__ import annotations

import argparse
import json
import tempfile
from datetime import date
from pathlib import Path

from . import build as b


def main() -> None:
    ap = argparse.ArgumentParser(prog="orbit")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("build", "demo"):
        p = sub.add_parser(name)
        p.add_argument("--out", default=f"out/{'orbit' if name == 'build' else 'demo'}.html", type=Path)
        if name == "build":
            p.add_argument("--data", default="data", type=Path, help="folder with raw/, profile.json, suggestions.json")
            p.add_argument("--raw", type=Path)
            p.add_argument("--as-of", type=date.fromisoformat, default=date.today())
    a = ap.parse_args()
    if a.cmd == "demo":
        from . import demo
        with tempfile.TemporaryDirectory() as tmp:
            profile, notes, as_of = demo.write(Path(tmp))
            data = b.build(Path(tmp), profile, notes, as_of)
    else:
        def load(name, default):
            path = a.data / name
            return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default
        data = b.build(a.raw or a.data / "raw", load("profile.json", None), load("suggestions.json", {}), a.as_of)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(b.render(data), encoding="utf-8")
    t = data["totals"]
    print(f"{a.out}: {t['conversations']} conversations, {t['relationships']} relationships, "
          f"{len(data['intros'])} intros, {len(data['opportunities'])} opportunities, "
          f"{len(data['favours'])} favours, {len(data['insights'])} insights")
    if data["unknown_people"]:
        print("suggestions name people who are not in the profile:", ", ".join(data["unknown_people"]))
    bare = [f"{i['a']}|{i['b']}" for i in data["intros"] if not i.get("title")]
    if bare:
        print("intros without a written draft yet:", ", ".join(bare))


if __name__ == "__main__":
    main()
