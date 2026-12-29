import json
import re
import tempfile
import unittest
from datetime import date
from pathlib import Path

from orbit import build, demo, ingest, match, people, score, sources


class Sources(unittest.TestCase):
    def test_whatsapp_month_first_and_you(self):
        chat = "[11/9/25, 9:42:56 AM] You: hola\n[11/19/25, 11:49:58 AM] Sam Reed: buenas"
        got = sources.whatsapp_chat(chat, {"Alex"})
        self.assertEqual([(g["ts"][:10], g["direction"]) for g in got],
                         [("2025-11-09", "out"), ("2025-11-19", "in")])
        self.assertEqual({g["people"][0]["name"] for g in got}, {"Sam Reed"})

    def test_my_name_matches_with_or_without_accents(self):
        chat = "[1/19/25, 9:42:56 AM] René: hola\n[1/19/25, 11:49:58 AM] Sam Reed: buenas"
        got = sources.whatsapp_chat(chat, {"rene"})
        self.assertEqual([(g["people"][0]["name"], g["direction"], g["group"]) for g in got],
                         [("Sam Reed", "both", False)])

    def test_whatsapp_formats_and_direction(self):
        chat = ("12/01/2026, 10:15 - Ana Paz: hi\n12/01/2026, 10:16 - Alex: hello\n"
                "[13/1/26, 9:05:01 p. m.] Ana Paz: later\n")
        got = sources.whatsapp_chat(chat, {"Alex"})
        self.assertEqual([(i["ts"], i["direction"]) for i in got],
                         [("2026-01-12T10:15:00", "both"), ("2026-01-13T21:05:00", "in")])

    def test_linkedin_notes_above_header(self):
        text = "Notes:\n\"x\"\n\nFirst Name,Last Name,URL,Email Address,Company,Position,Connected On\nAna,Paz,u,,Acme,CEO,1 Jan 2026\n"
        self.assertEqual(sources.linkedin_connections(text)[0]["org"], "Acme")

    def test_mbox_headers_direction_and_newsletters(self):
        mail = ("From x\nFrom: =?utf-8?q?Ana_P=C3=A1z?= <Ana@a.com>\nTo: me@x.com\nDate: Mon, 5 Jan 2026 10:00:00 -0300\n"
                "Subject: Hi\nMessage-ID: <1>\n\nsecret body\n\n"
                "From x\nFrom: me@x.com\nTo: ana@a.com\nDate: Tue, 6 Jan 2026 10:00:00 -0300\nMessage-ID: <2>\n\nb\n\n"
                "From x\nFrom: shop@s.com\nTo: me@x.com\nDate: Tue, 6 Jan 2026 10:00:00 -0300\n"
                "List-Unsubscribe: <u>\nMessage-ID: <3>\n\nb\n\n"
                "From x\nFrom: scam@s.com\nTo: me@x.com\nDate: Tue, 6 Jan 2026 10:00:00 -0300\n"
                "X-Gmail-Labels: =?UTF-8?Q?Spam,No_le=C3=ADdos?=\nMessage-ID: <4>\n\nb\n")
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "m.mbox").write_text(mail)
            got = ingest.load_dir(Path(tmp), {"me@x.com"})
        self.assertEqual([i["direction"] for i in got], ["in", "out"])
        self.assertEqual(got[0]["people"], [{"email": "ana@a.com", "name": "Ana Páz"}])
        self.assertNotIn("secret", str(got))

    def test_vcard(self):
        card = "BEGIN:VCARD\nFN:Ana Paz\nitem1.EMAIL;type=INTERNET:Ana@Example.com\nEND:VCARD"
        self.assertEqual(sources.vcards(card)[0]["email"], "ana@example.com")


class Privacy(unittest.TestCase):
    def test_long_numbers_are_masked(self):
        self.assertEqual(ingest._clean("Cta 1234567890, 2026"), "Cta …7890, 2026")


class Identity(unittest.TestCase):
    def setUp(self):
        self.reg = people.Registry({"me": {"emails": ["me@x.com"], "names": ["Alex"]},
                                    "people": [{"name": "Ana Paz", "emails": ["ana@a.com", "ana@b.com"]}]})

    def test_aliases_merge_and_self_and_robots_drop(self):
        self.assertEqual(self.reg.resolve("ana@a.com", ""), self.reg.resolve("ANA@b.com", "x"))
        self.assertEqual(self.reg.resolve("ana@new.com", "Ana Paz"), "ana-paz")
        self.assertIsNone(self.reg.resolve("me@x.com", ""))
        self.assertIsNone(self.reg.resolve("no-reply@shop.com", "Shop"))

    def test_first_name_alone_does_not_merge(self):
        a, b = self.reg.resolve("sam@one.com", "Sam"), self.reg.resolve("sam@two.com", "Sam")
        self.assertNotEqual(a, b)


class Scoring(unittest.TestCase):
    def one(self, kind, days, **k):
        d = date.fromordinal(date(2026, 1, 1).toordinal() - days)
        return {"d": d, "kind": kind, "w": score.WEIGHT[kind], "title": "", "source": "x", "dir": "in", "id": str(k)}

    def test_decay_and_mail_never_inner(self):
        now = date(2026, 1, 1)
        s = score.person_score([self.one("meeting", score.HALF_LIFE)], now)
        self.assertAlmostEqual(s["strength"], 2.0)
        many = score.person_score([self.one("email_in", 1, n=n) for n in range(50)], now)
        self.assertEqual(score.ring(many["strength"]), "working")

    def test_steady_two_way_chat_can_be_inner(self):
        now = date(2026, 1, 1)
        chats = lambda way: [{**self.one("chat", n, n=n), "dir": way} for n in range(20)]
        self.assertEqual(score.ring(score.person_score(chats("both"), now)["strength"]), "inner")
        self.assertEqual(score.ring(score.person_score(chats("in"), now)["strength"]), "working")

    def test_same_day_event_and_recording_count_once(self):
        s = score.person_score([self.one("meeting", 3), self.one("call", 3)], date(2026, 1, 1))
        self.assertEqual(s["live"], 1)

    def test_radius_falls_with_strength(self):
        r = [score.radius(s) for s in (0, .1, .35, 1, 2, 6, 20, 100)]
        self.assertEqual(r, sorted(r, reverse=True))


class Matching(unittest.TestCase):
    def test_need_meets_offer_unless_closed_or_same_circle(self):
        need = {"tag": "t", "text": "n", "date": "2026-01-01"}
        a = {"id": "a", "needs": [need]}
        b = {"id": "b", "offers": [{"tag": "t", "text": "o"}]}
        run = lambda x, y: match.pairs({"a": x, "b": y}, {}, date(2026, 1, 1))
        self.assertEqual(len(run(a, b)), 1)
        self.assertEqual(run({"id": "a", "needs": [{**need, "closed": True}]}, b), [])
        self.assertEqual(run({**a, "circle": "c"}, {**b, "circle": "c"}), [])


class Page(unittest.TestCase):
    def test_demo_builds_and_data_cannot_close_the_script(self):
        with tempfile.TemporaryDirectory() as tmp:
            profile, notes, as_of = demo.write(Path(tmp))
            notes["opportunities"][0]["title"] = "</script><b>"
            data = build.build(Path(tmp), profile, notes, as_of)
        self.assertEqual(data["totals"]["relationships"], len(demo.PEOPLE))
        self.assertEqual((data["intros"][0]["a"], data["intros"][0]["b"]), ("ben-okafor", "marco-lindt"))
        page = build.render(data)
        self.assertEqual(page.count("</script>"), 1)
        self.assertNotIn("/*DATA*/null", page)
        json.loads(re.search(r"const D=(.*);\n", page).group(1))

    def test_linkedin_messages_with_quoted_header(self):
        from orbit import sources
        text = ('"CONVERSATION ID","CONVERSATION TITLE","FROM","TO","DATE","CONTENT"\n'
                '"c1","","Ana Paz","Me Self","2026-01-05 10:00:00 UTC","Hi,\nsecond line"\n')
        rows = sources.linkedin_messages(text, {"Me Self"})
        self.assertEqual([(r["people"][0]["name"], r["direction"]) for r in rows], [("Ana Paz", "in")])


if __name__ == "__main__":
    unittest.main()
