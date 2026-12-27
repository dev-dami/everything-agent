import datetime as dt
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import ea

GOOD = """- name: Alpha
  url: https://github.com/a/alpha
  description: Runs agents.
  use_case: You need to run agents.
  level: beginner
"""


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        old = ea.ROOT
        self.addCleanup(lambda: setattr(ea, "ROOT", old))
        ea.ROOT = Path(self.tmp.name)
        (ea.ROOT / "data").mkdir()
        (ea.ROOT / "x").mkdir()
        (ea.ROOT / "data/categories.yml").write_text("- {id: x, title: X, summary: Things.}\n")

    def put(self, text):
        (ea.ROOT / "x/resources.yml").write_text(text)

    def assertError(self, text, part):
        self.put(text)
        self.assertTrue(any(part in e for e in ea.validate()[0]), ea.validate()[0])


class Validate(Base):
    def test_good(self):
        self.put(GOOD)
        self.assertEqual(ea.validate(), ([], 1))

    def test_bad(self):
        self.assertError(GOOD.replace("beginner", "easy"), "level")
        self.assertError(GOOD.replace("Runs agents.", "The best agents."), "marketing")
        self.assertError(GOOD + GOOD, "duplicate")
        self.assertError(GOOD + GOOD.replace("Alpha", "Aaa").replace("/alpha", "/b"), "alphabetical")
        self.assertError(GOOD.replace("  level: beginner\n", ""), "missing level")
        self.assertError(GOOD + "  stars: 5\n", "unknown field")
        self.assertError(GOOD.replace("github.com/a/alpha", "example.com"), "license")
        self.assertError("- [", "not valid YAML")
        self.assertError(GOOD.replace("Runs agents.", "5"), "must be text")


class Render(Base):
    def test_tables_status_and_radar(self):
        self.put(GOOD)
        (ea.ROOT / "data/metadata.json").write_text(json.dumps(
            {"a/alpha": {"license": "MIT", "archived": False, "pushed": "2026-01-01", "created": "2025-12-01"}}))
        ea.render(dt.date(2026, 1, 10))
        page = (ea.ROOT / "x/README.md").read_text()
        self.assertIn("| Beginner | MIT | Active |", page)
        self.assertIn("Alpha", (ea.ROOT / "RADAR.md").read_text())
        ea.render(dt.date(2026, 1, 10))
        self.assertEqual(page, (ea.ROOT / "x/README.md").read_text())
        ea.render(dt.date(2027, 6, 1))
        self.assertIn("Dormant", (ea.ROOT / "x/README.md").read_text())
        self.assertNotIn("Alpha", (ea.ROOT / "RADAR.md").read_text())


class Pages(Base):
    def test_broken_link_is_reported(self):
        (ea.ROOT / "a.md").write_text("[ok](b.md#part) [web](https://example.com) [bad](nope.md)")
        (ea.ROOT / "b.md").write_text("# B")
        self.assertEqual(ea.pages(), (["a.md: broken link nope.md"], 2))


if __name__ == "__main__":
    unittest.main()
