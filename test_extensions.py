import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import neural
from dense import fuse
from relay import Book, ask, sites_in


class ExtensionTests(unittest.TestCase):
    def test_multiword_site(self):
        sites = {"north", "north hall", "dock"}
        self.assertEqual(sites_in("North Hall and Dock", sites), {"north hall", "dock"})

    def test_one_field(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "X.md"
            path.write_text("<!-- site: North Hall | device: gateway -->\n"
                            "# Gateway at North Hall\n- reconnect delay: 3 seconds\n")
            book = Book.read(path)
            with patch("relay.BOOKS", {"X": book}), patch("relay.SITES", {"north hall"}), \
                    patch("relay.rank", return_value=[("X", 1)]):
                self.assertEqual(ask("North Hall reconnect delay")["claim"],
                                 ["X", "reconnect delay", "3 seconds"])

    def test_identity(self):
        for q in ("Studio camera dimming delay", "Vault CO2 sampling interval",
                  "Archive humidity probe firmware"):
            self.assertIsNone(ask(q)["claim"])
        self.assertEqual(ask("How often does Library sample CO2?")["claim"][0], "R02")

    def test_rank_fusion(self):
        ranking = fuse([("A", 100), ("B", 2)], [("B", .1), ("C", .01)])
        self.assertEqual(ranking[0][0], "B")
        self.assertAlmostEqual(ranking[0][1], 1/61 + 1/62)

    def test_lazy_error(self):
        neural.load.cache_clear()
        with tempfile.TemporaryDirectory() as tmp, patch("neural.MODEL", Path(tmp)):
            with self.assertRaisesRegex(FileNotFoundError, "fetch_model"):
                neural.load()

