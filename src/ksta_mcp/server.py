"""MCP server: unofficial read-only access to ksta.de, the Kölner
Stadt-Anzeiger — the daily newspaper with the largest
circulation in the Cologne–Bonn Metropolitan Region — via its
official RSS feeds (no key, no login) and article pages (full
text from the page's JSON-LD NewsArticle articleBody)."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone

from mcp.server.fastmcp import FastMCP

from . import domain as _dom
from . import http as _http

INSTRUCTIONS = """\
Unofficial read-only MCP server for ksta.de, the Kölner
Stadt-Anzeiger — the daily newspaper with the largest
circulation in the Cologne–Bonn Metropolitan Region — via its
official RSS feeds (no key, no login) and article pages.
The latest news (the main feed, 1,612 items, ~12 days,
newest first), news by section (politik, wirtschaft, sport,
kultur-medien, panorama, koeln, region, 1-fc-koeln,
fussball, rhein-sieg-bonn, leverkusen, rhein-berg,
rhein-erft, oberberg, euskirchen-eifel, gesundheit — the
sixteen section feeds), keyword search across the main feed
(title + teaser + section + author), news by author (the
feeds' dc:creator field), the sections directory, and full
article text (the page's JSON-LD NewsArticle articleBody —
a Politik article sampled 1,344 chars, a Shoppingwelt
article 2,818 chars — with the server-rendered <article>
paragraphs as fallback; the "Kommentare..." share-widget
blob, the "Copyright:" credit, the affiliate disclosure and
the PLUS promo are filtered out; the headline, teaser, date
and author come from the page's JSON-LD NewsArticle, the
author @id resolved against the @graph Person nodes).
Feed items carry an author (dc:creator), an image
(media:content / enclosure, image.ds.dumont.de) and a
paywall flag (the content-restriction category: "paid" on
15 of the 1,612 main-feed items); they carry no topic
categories, so the section comes from the link path. A
paywalled (KSTA+) page returns paywalled=true with the
teaser only (verified live on a real KSTA+ article:
isAccessibleForFree=false, articleBody empty,
"isPaywallVisible":true) — never fabricated text. Built by
Mohammad Abbasi (mohammad-abbasi-sh) — https://almanibama.ir
· https://mabbasi.ir — Germany MCP factory.\
"""


_SOURCE = "ksta.de"
_DISCLAIMER = "Unofficial read-only data from ksta.de's public RSS feeds and article pages; verify on the site before acting on it."


def _envelope() -> dict:
    return {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "source": _SOURCE,
        "disclaimer": _DISCLAIMER,
    }


def _ok(payload: dict) -> str:
    return json.dumps({**_envelope(), **payload}, ensure_ascii=False)


def _err(e: Exception) -> str:
    return _ok({"error": str(e)})


mcp = FastMCP("ksta-mcp", instructions=INSTRUCTIONS)


def _feed_items(url: str) -> dict:
    parsed = _dom.parse_rss(_http.fetch_feed(url))
    merged = _dom.dedupe_sort(parsed["items"])
    return {
        "feed_title": parsed["feed_title"],
        "total_results": len(merged),
        "items": merged,
    }


def _feed_page(url: str, limit: int) -> dict:
    data = _feed_items(url)
    return {
        "feed_title": data["feed_title"],
        "total_results": data["total_results"],
        "count": min(limit, data["total_results"]),
        "items": data["items"][:limit],
    }


def _search_feed() -> list:
    # The main feed already contains ~every section item
    # (overlap 100% for politik, wirtschaft, sport, koeln;
    # region 471/472, panorama 415/418), so searching it
    # alone covers ~everything.
    return _feed_items(_dom.MAIN_FEED)["items"]


@mcp.tool()
def ksta_latest(limit: int = 10) -> str:
    """Top ksta.de news (the official main RSS feed, 1,612 items,
    ~12 days), newest first. limit: 1..40 (default 10). Every item
    carries a title, a per-article link for ksta_get_article, a
    teaser, the section (from the link path: politik, koeln,
    region, sport, wirtschaft, kultur-medien, panorama,
    shoppingwelt, ratgeber, ... — plus other link-path sections,
    which have no section feed of their own), the author
    (dc:creator — empty on about half of the items), an image
    URL (media:content / enclosure, image.ds.dumont.de) and
    publish time, plus a paywalled flag (the
    content-restriction category: "paid" on 15 of the 1,612
    main-feed items). The feed carries no topic categories."""
    try:
        lim = _dom.validate_limit(limit)
        out = _feed_page(_dom.MAIN_FEED, lim)
    except (_http.KstaError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def ksta_by_section(section: str, limit: int = 10) -> str:
    """Latest ksta.de news from one section (the official section
    RSS feed). section: "politik", "wirtschaft", "sport",
    "kultur-medien", "panorama", "koeln", "region",
    "1-fc-koeln", "fussball", "rhein-sieg-bonn", "leverkusen",
    "rhein-berg", "rhein-erft", "oberberg", "euskirchen-eifel"
    or "gesundheit". The nine tiny Köln-district feeds
    (chorweiler, ehrenfeld, kalk, ...) and bayer-04-leverkusen,
    verbraucher and familie are NOT sections (5-23 items each;
    the koeln and region aggregates cover them).
    limit: 1..40 (default 10). Same item shape as ksta_latest."""
    try:
        if not (section or "").strip():
            return _ok({"error": "section must not be empty"})
        key = _dom.validate_section(section)
        lim = _dom.validate_limit(limit)
        out = _feed_page(_dom.SECTION_FEEDS[key], lim)
        out["section"] = _dom.SECTION_LABELS[key]
    except (_http.KstaError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def ksta_search_news(query: str, limit: int = 10) -> str:
    """Search ksta.de news by keyword (title + teaser + section
    + author) across the official main RSS feed (1,612 items,
    ~12 days — it already contains ~every section item, so the
    section feeds would add only ~3 items). query: free text,
    e.g. "Köln" or "1. FC Köln". limit: 1..40 (default 10).
    Newest first, de-duplicated by link."""
    try:
        if not (query or "").strip():
            return _ok({"error": "query must not be empty"})
        lim = _dom.validate_limit(limit)
        merged = _search_feed()
        found = _dom.search_items(merged, query.strip())
        out = {
            "query": query.strip(),
            "total_results": len(found),
            "count": min(lim, len(found)),
            "items": found[:lim],
        }
    except (_http.KstaError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def ksta_by_author(author: str, limit: int = 10) -> str:
    """Latest ksta.de news by one author (the feeds' dc:creator
    field) across the official main RSS feed (1,612 items).
    author: free text, e.g. "Carolin Vogel" (substring match,
    case-insensitive). limit: 1..40 (default 10). Newest first,
    de-duplicated by link. About half of the feed items carry
    no author, so those never match."""
    try:
        if not (author or "").strip():
            return _ok({"error": "author must not be empty"})
        lim = _dom.validate_limit(limit)
        merged = _search_feed()
        found = _dom.filter_by_author(merged, author.strip())
        out = {
            "author": author.strip(),
            "total_results": len(found),
            "count": min(lim, len(found)),
            "items": found[:lim],
        }
    except (_http.KstaError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def ksta_sections() -> str:
    """The ksta.de sections with their official RSS feed URLs —
    politik, wirtschaft, sport, kultur-medien, panorama, koeln,
    region, 1-fc-koeln, fussball, rhein-sieg-bonn, leverkusen,
    rhein-berg, rhein-erft, oberberg, euskirchen-eifel,
    gesundheit. Use ksta_by_section to read one section's
    stories. (Static directory: the feeds carry no topic
    categories to derive this from live.)"""
    out = {
        "total_results": len(_dom.sections_directory()),
        "count": len(_dom.sections_directory()),
        "sections": _dom.sections_directory(),
    }
    return _ok(out)


@mcp.tool()
def ksta_get_article(url: str) -> str:
    """Full text of one ksta.de article page (the page's JSON-LD
    NewsArticle articleBody — plain text — with the
    server-rendered <article> paragraphs as fallback; the
    headline, teaser, date and author come from the page's
    JSON-LD NewsArticle, the author @id resolved against the
    @graph Person nodes). url: a ksta.de article URL, e.g.
    from ksta_latest (/politik/<slug>-<id> — KStA article
    URLs carry NO .html suffix). Returns title, publish time,
    author ("" on agency pieces without a byline), section,
    body text and its word count. A paywalled (KSTA+) page
    returns paywalled=true with the teaser only (verified
    live on a real KSTA+ article: isAccessibleForFree=false,
    articleBody empty, "isPaywallVisible":true) — never
    fabricated text. Feed URLs, the home page and off-site
    links are refused. Nothing is ever fabricated."""
    try:
        if not (url or "").strip():
            return _ok({"error": "url must not be empty"})
        url = url.strip()
        article = _dom.parse_article(_http.fetch_article(url), url)
        note = ""
        if article["paywalled"]:
            note = (
                "This article is paywalled: only the "
                "teaser is available, the full text is not."
                if not article["body"]
                else "This article is paywalled: the body "
                "below is only the free sample."
            )
        out = {
            "url": url,
            "title": article["title"],
            "author": article["author"],
            "published": article["published"],
            "section": article["section"],
            "kind": article["kind"],
            "teaser_only": article["teaser_only"],
            "paywalled": article["paywalled"],
            "word_count": article["word_count"],
            "body": article["body"],
            "description": article["description"],
            "note": note,
        }
    except (_http.KstaError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def ksta_health() -> str:
    """Check whether the ksta.de RSS feed is reachable right now.

    Returns status ok (HTTP 200), blocked (HTTP 403/429 — bot wall
    or rate limit) or error, plus the HTTP status and the probed
    URL. One polite request; it does not fetch any listings."""
    return _ok(_http.health_check())


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    sys.exit(main())
