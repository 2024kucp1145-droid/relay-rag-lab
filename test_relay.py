import csv
import unittest
from app import page
from evaluate import supported, summary
from relay import ask, BOOKS, ROOT


class RelayTests(unittest.TestCase):
    def test_labels(self):
        with (ROOT / "questions.csv").open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 72)
        self.assertEqual(len(set(r["question"] for r in rows)), len(rows))
        self.assertEqual(len(BOOKS), 24)
        for book in BOOKS.values():
            self.assertEqual(len(book.fields), 2)
        for r in rows:
            if r["doc"]:
                self.assertEqual(BOOKS[r["doc"]].fields[r["field"]], r["value"])
            else:
                self.assertEqual(r["kind"], "unknown")

    def test_near_duplicates(self):
        for site, value in [("Studio", "4 minutes"), ("Court", "9 minutes")]:
            self.assertEqual(ask(f"How long until {site} lights dim?")["claim"][2], value)

    def test_ambiguous(self):
        for q in ("", "🌀", "wind alert threshold", "Studio Court dimming delay"):
            self.assertIsNone(ask(q)["claim"])

    def test_support_requires_units_field_and_citation(self):
        hits = [("R05", 1)]
        self.assertTrue(supported(["R05", "reconnect delay", "15 seconds"], hits))
        for claim in [["R05", "reconnect delay", "15 minutes"],
                      ["R05", "offline buffer capacity", "15 seconds"],
                      ["R06", "reconnect delay", "40 seconds"]]:
            self.assertFalse(supported(claim, hits))

    def test_no_answers(self):
        self.assertEqual(summary([]), ["n/a"] * 5)
        self.assertIsNone(supported(None, []))

    def test_generator_cannot_silently_change_units(self):
        r = ask("Dock gateway reconnect delay", generate=lambda *_: "15 hours")
        self.assertFalse(supported(r["claim"], r["hits"]))

    def test_escape(self):
        self.assertNotIn("<script>", page('"><script>'))

