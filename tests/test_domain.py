"""Offline tests — parse the real captured feeds and article pages.

Run:  pytest tests/test_domain.py -v
"""
import json
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))

from ksta_mcp import domain as dom

FIX = pathlib.Path(__file__).resolve().parent / "fixtures"


def _read(name: str) -> str:
    return (FIX / name).read_text(encoding="utf-8")


class TestFeeds(unittest.TestCase):
    def test_main_feed(self):
        parsed = dom.parse_rss(_read("feed.xml"))
        self.assertEqual(parsed["feed_title"], "Kölner Stadt-Anzeiger")
        self.assertEqual(parsed["count"], 5)
        first = parsed["items"][0]
        self.assertTrue(first["title"].startswith("E-Bike jetzt zinsfrei"))
        self.assertEqual(first["author"], "Carolin Vogel")
        self.assertEqual(first["section"], "shoppingwelt")
        self.assertTrue(first["image_url"].startswith("https://image.ds.dumont.de/"))
        self.assertEqual(first["published"], "2026-12-10T09:28:54+00:00")
        self.assertFalse(first["paywalled"])
        self.assertTrue(first["description"])
        # All links are ksta.de article URLs with no .html suffix.
        self.assertTrue(all(
            i["link"].startswith("https://www.ksta.de/")
            and not i["link"].endswith(".html")
            for i in parsed["items"]
        ))

    def test_paid_feed_item_flagged(self):
        parsed = dom.parse_rss(_read("feed.xml"))
        paid = [i for i in parsed["items"] if i["paywalled"]]
        self.assertEqual(len(paid), 1)
        self.assertIn("Zintemaat", paid[0]["title"])
        self.assertEqual(paid[0]["section"], "meckenheim")
        self.assertEqual(paid[0]["author"], "Frank  Engel-Strebel")

    def test_politik_feed(self):
        parsed = dom.parse_rss(_read("feed-politik.xml"))
        self.assertEqual(parsed["count"], 5)
        self.assertTrue(all(i["section"] == "politik" for i in parsed["items"]))
        self.assertTrue(all(i["link"].startswith("https://www.ksta.de/politik/")
                            for i in parsed["items"]))

    def test_parse_rss_rejects_bad_xml(self):
        with self.assertRaises(ValueError):
            dom.parse_rss("<html>not a feed</html>")
        with self.assertRaises(ValueError):
            dom.parse_rss("")

    def test_search_and_author_filters(self):
        items = dom.parse_rss(_read("feed.xml"))["items"]
        found = dom.search_items(items, "politik")
        self.assertTrue(all(
            "politik" in (i["title"] + i["description"] + i["section"]
                          + i["author"]).casefold() for i in found
        ))
        self.assertGreaterEqual(len(found), 1)
        self.assertEqual(
            [i["title"] for i in dom.search_items(items, "Neptunbad")],
            ["Streit um Verträge: Neptunbad kündigt Mitgliedschaften – "
             "langjährige Besucher sind fassungslos"],
        )
        by_author = dom.filter_by_author(items, "carolin vogel")
        self.assertEqual(len(by_author), 1)
        self.assertEqual(by_author[0]["author"], "Carolin Vogel")
        self.assertEqual(dom.filter_by_author(items, "Niemand"), [])
        with self.assertRaises(ValueError):
            dom.search_items(items, "  ")

    def test_dedupe_sort(self):
        items = dom.parse_rss(_read("feed.xml"))["items"]
        doubled = items + [dict(items[0])]
        merged = dom.dedupe_sort(doubled)
        self.assertEqual(len(merged), len(items))
        pubs = [i["published"] for i in merged]
        self.assertEqual(pubs, sorted(pubs, reverse=True))

    def test_validate_limit_and_section(self):
        self.assertEqual(dom.validate_limit(1), 1)
        self.assertEqual(dom.validate_limit(40), 40)
        for bad in (0, 41, -3):
            with self.assertRaises(ValueError):
                dom.validate_limit(bad)
        self.assertEqual(dom.validate_section("politik"), "politik")
        self.assertEqual(dom.validate_section("KOELN"), "koeln")
        self.assertEqual(dom.validate_section("1-fc-koeln"), "1-fc-koeln")
        self.assertEqual(dom.validate_section("rhein-sieg-bonn"), "rhein-sieg-bonn")
        for bad in ("hamburg", "chorweiler", "bayer-04-leverkusen", ""):
            with self.assertRaises(ValueError):
                dom.validate_section(bad)
        self.assertEqual(len(dom.sections_directory()), 16)

    def test_german_datetime(self):
        self.assertEqual(
            dom._german_datetime("2026-12-10T10:28:51+01:00"),
            "2026-12-10T09:28:51+00:00",
        )
        self.assertEqual(
            dom._german_datetime("10.12.2026 · 10:28 Uhr"),
            "2026-12-10T09:28:00+00:00",
        )
        self.assertIsNone(dom._german_datetime("not a date"))


class TestArticles(unittest.TestCase):
    def test_free_article_json_ld_body(self):
        art = dom.parse_article(
            _read("article-free.html"),
            "https://www.ksta.de/politik/sachsen-anhalt-umfrage-zur-wahl-von-ulrich-siegmund-1436987",
        )
        self.assertIn("Siegmund", art["title"])
        self.assertEqual(art["author"], "")  # agency piece: Organization author
        self.assertEqual(art["published"], "2026-12-10T09:28:51+00:00")
        self.assertEqual(art["section"], "politik")
        self.assertFalse(art["paywalled"])
        self.assertFalse(art["teaser_only"])
        self.assertEqual(art["word_count"], 194)
        self.assertTrue(art["body"].startswith("Rund ein Drittel der Deutschen"))
        self.assertNotIn("Kommentare", art["body"])
        self.assertTrue(art["description"])

    def test_shopping_article_author_resolved(self):
        art = dom.parse_article(
            _read("article-shopping.html"),
            "https://www.ksta.de/shoppingwelt/0-prozent-finanzierung-bei-rebike-e-bike-fahrrad-sale-ohne-zinsen-zinsfrei-15-1276298",
        )
        self.assertEqual(art["author"], "Carolin Vogel")  # @id -> Person node
        self.assertEqual(art["word_count"], 382)
        self.assertFalse(art["paywalled"])
        self.assertNotIn("Produkt-Empfehlungen", art["body"])
        self.assertNotIn("Copyright:", art["body"])

    def test_paid_article_teaser_only(self):
        art = dom.parse_article(
            _read("article-paid.html"),
            "https://www.ksta.de/meckenheim/meckenheim-buergermeister-gewinnt-wette-beim-zintemaat-1436957",
        )
        self.assertEqual(
            art["title"], "Meckenheim: Bürgermeister gewinnt Wette beim Zintemaat"
        )
        self.assertTrue(art["paywalled"])
        self.assertTrue(art["teaser_only"])
        self.assertEqual(art["body"], "")
        self.assertEqual(art["word_count"], 0)
        self.assertTrue(art["description"].startswith("Zum 15. Mal organisiert"))
        self.assertEqual(art["author"], "Frank  Engel-Strebel")

    def test_ssr_fallback_without_json_ld_body(self):
        html_text = _read("article-free.html")
        # Blank the JSON-LD articleBody (via a real JSON round-trip)
        # so the SSR path is exercised.
        import re
        m = re.search(
            r'(<script[^>]*type="application/ld\+json"[^>]*>)(.*?)(</script>)',
            html_text, re.S,
        )
        self.assertIsNotNone(m)
        data = json.loads(m.group(2))
        for node in data["@graph"]:
            if isinstance(node, dict) and "NewsArticle" in str(node.get("@type")):
                node["articleBody"] = ""
        stripped = (
            html_text[:m.start(2)]
            + json.dumps(data, ensure_ascii=False)
            + html_text[m.end(2):]
        )
        art = dom.parse_article(
            stripped,
            "https://www.ksta.de/politik/sachsen-anhalt-umfrage-zur-wahl-von-ulrich-siegmund-1436987",
        )
        self.assertFalse(art["paywalled"])
        self.assertGreater(art["word_count"], 50)
        self.assertNotIn("Kommentare", art["body"])
        self.assertNotIn("Copyright:", art["body"])

    def test_flagged_page_with_json_ld_body_is_free_sample(self):
        html_text = _read("article-paid.html")
        # Give the paywalled page a real JSON-LD body: it must come
        # back as the free sample, flagged.
        import re
        m = re.search(
            r'(<script[^>]*type="application/ld\+json"[^>]*>)(.*?)(</script>)',
            html_text, re.S,
        )
        self.assertIsNotNone(m)
        data = json.loads(m.group(2))
        for node in data["@graph"]:
            if isinstance(node, dict) and "NewsArticle" in str(node.get("@type")):
                node["articleBody"] = (
                    "Dies ist eine kostenlose Leseprobe. "
                    "Der Rest des Artikels ist hinter der Paywall."
                )
        patched = (
            html_text[:m.start(2)]
            + json.dumps(data, ensure_ascii=False)
            + html_text[m.end(2):]
        )
        art = dom.parse_article(
            patched,
            "https://www.ksta.de/meckenheim/meckenheim-buergermeister-gewinnt-wette-beim-zintemaat-1436957",
        )
        self.assertTrue(art["paywalled"])
        self.assertTrue(art["teaser_only"])
        self.assertIn("kostenlose Leseprobe", art["body"])

    def test_article_without_body_raises(self):
        with self.assertRaises(ValueError):
            dom.parse_article(
                "<html><head><title>Leer</title></head><body></body></html>",
                "https://www.ksta.de/politik/leer-1",
            )


if __name__ == "__main__":
    unittest.main()
