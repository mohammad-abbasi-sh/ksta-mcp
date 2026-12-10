"""Live tests — hit the real ksta.de RSS feeds and article pages.
Cautious: few requests.

Run:  pytest tests/test_live.py -v
Skip: pytest -m "not live"  (or set KSTA_SKIP_LIVE=1)
"""
import json
import os
import pathlib
import sys
import unittest

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))

from ksta_mcp import server as srv

pytestmark = pytest.mark.live
SKIP = os.environ.get("KSTA_SKIP_LIVE") == "1"


@pytest.mark.skipif(SKIP, reason="KSTA_SKIP_LIVE=1")
class TestLive(unittest.TestCase):
    def test_latest_live(self):
        out = json.loads(srv.ksta_latest(limit=3))
        self.assertNotIn("error", out)
        self.assertGreaterEqual(out["count"], 1)
        self.assertTrue(all(i["title"] and i["link"] for i in out["items"]))
        self.assertTrue(all(
            i["link"].startswith("https://www.ksta.de/") for i in out["items"]
        ))
        # Every item carries an image and a teaser.
        self.assertTrue(all(i["image_url"] for i in out["items"]))
        self.assertTrue(all(i["description"] for i in out["items"]))
        print(f"\nLIVE latest: {out['count']} items, first: {out['items'][0]['title']}")

    def test_section_live(self):
        for section in ("politik", "sport", "region"):
            out = json.loads(srv.ksta_by_section(section, limit=3))
            self.assertNotIn("error", out)
            self.assertGreaterEqual(out["count"], 1)
            self.assertTrue(all(
                i["section"] == section for i in out["items"]
            ))
            print(f"\nLIVE section {section}: {out['count']} items")

    def test_section_invalid_live(self):
        out = json.loads(srv.ksta_by_section("hamburg", limit=3))
        self.assertIn("error", out)

    def test_tiny_district_rejected_live(self):
        # chorweiler / ehrenfeld / kalk carry 5-14 items each and
        # are NOT sections (the koeln aggregate covers them).
        for section in ("chorweiler", "ehrenfeld"):
            out = json.loads(srv.ksta_by_section(section, limit=3))
            self.assertIn("error", out)

    def test_search_live(self):
        # "politik" matches the section field, so it hits.
        out = json.loads(srv.ksta_search_news("politik", limit=3))
        self.assertNotIn("error", out)
        self.assertGreaterEqual(out["total_results"], 1)
        print(f"\nLIVE search politik: {out['total_results']} hits")

    def test_by_author_live(self):
        latest = json.loads(srv.ksta_latest(limit=40))
        self.assertNotIn("error", latest)
        authors = [i["author"] for i in latest["items"] if i["author"]]
        self.assertTrue(authors, "no authored items in the latest 40")
        out = json.loads(srv.ksta_by_author(authors[0], limit=3))
        self.assertNotIn("error", out)
        self.assertGreaterEqual(out["total_results"], 1)
        print(f"\nLIVE by_author {authors[0]}: {out['total_results']} hits")

    def test_get_article_live(self):
        latest = json.loads(srv.ksta_latest(limit=10))
        free = [i for i in latest["items"] if not i["paywalled"]]
        self.assertTrue(free, "no free items in the latest 10")
        out = json.loads(srv.ksta_get_article(free[0]["link"]))
        self.assertNotIn("error", out)
        self.assertFalse(out["paywalled"])
        self.assertGreater(out["word_count"], 50)
        print(
            f"\nLIVE article: {out['title'][:60]} — {out['word_count']} words"
        )

    def test_get_paid_article_live(self):
        latest = json.loads(srv.ksta_latest(limit=40))
        paid = [i for i in latest["items"] if i["paywalled"]]
        if not paid:
            pytest.skip("no paywalled item in the latest 40 right now")
        out = json.loads(srv.ksta_get_article(paid[0]["link"]))
        self.assertNotIn("error", out)
        self.assertTrue(out["paywalled"])
        self.assertEqual(out["body"], "")
        self.assertTrue(out["description"])
        print(f"\nLIVE paid article: {out['title'][:60]} — teaser only")

    def test_health_live(self):
        out = json.loads(srv.ksta_health())
        self.assertEqual(out["status"], "ok")
        self.assertEqual(out["http_status"], 200)
