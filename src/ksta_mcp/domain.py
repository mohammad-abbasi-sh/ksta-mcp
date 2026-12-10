"""Domain logic: shape ksta.de's official RSS feeds and article pages
into compact dicts (stdlib only).

Data source: the official Kölner Stadt-Anzeiger (KStA) RSS feeds
(no key, no login) — main feed
https://feed.ksta.de/feed/rss/index.rss (1,612 items, newest
first, ~12 days of content, verified live 2026-12-10) and the
section feeds https://feed.ksta.de/feed/rss/<section>/index.rss
— plus article pages, whose full text comes from the page's
JSON-LD NewsArticle articleBody (verified live 2026-12-10:
a Politik article yields 1,344 chars, a Shoppingwelt article
2,818 chars), with the server-rendered <article> paragraphs
as fallback.

Honest limitations (verified live 2026-12-10):
- The main feed CONTAINS nearly every section item (overlap
  100% for politik 167/167, wirtschaft 76/76, sport 122/122,
  koeln 284/284, region 471/472, panorama 415/418) — the
  section feeds are filters over the same ~12 days, not
  distinct content. Search and by-author therefore run over
  the main feed only (1,612 items), which covers ~everything.
- The feeds carry NO topic categories — the section is
  derived from the link path (/politik/, /koeln/, /region/,
  /sport/, ...). Feed items DO carry an author (dc:creator)
  and an image (media:content / enclosure, image.ds.dumont.de)
  and a paywall flag: <category
  domain="https://www.dumont.de/content-restriction">paid</category>
  (15 of 1,612 main-feed items) vs "free" (1,597).
- Article pages carry ONE JSON-LD block — an @graph with a
  NewsArticle (headline, description, datePublished,
  articleBody, isAccessibleForFree) plus a Person node the
  author @id resolves against (e.g. "Carolin Vogel"); agency
  pieces resolve to an Organization, which is ignored ("").
  A top-level NewsArticle block and the WebPage/mainEntity
  form are accepted too, for robustness.
- Paywall (VERIFIED live on a real KSTA+ article, not
  synthetic): isAccessibleForFree=false + articleBody empty
  (0 chars) + the embedded JSON flag "isPaywallVisible":true
  — get_article returns paywalled=true with the teaser only,
  never fabricated text. The paywalled page's <article> holds
  only teaser fragments (7 words), so a flagged page with an
  empty JSON-LD body returns the teaser only even though SSR
  paragraphs exist. A flagged page whose JSON-LD articleBody
  DOES carry text returns that text as the free sample
  (teaser_only=true).
- The date comes from the JSON-LD datePublished (e.g.
  "2026-12-10T10:28:51+01:00"), falling back to the <time
  datetime="..."> tag and the "DD.MM.YYYY · HH:MM Uhr"
  header line.
- No video pages were found in any feed (0 "/video/" links
  in the 1,612-item main feed) — there is no video branch.
- Fixture hygiene: the recorded article pages were grepped
  for API keys (AIza... and similar) before commit — clean;
  no test depends on key strings.
"""
from __future__ import annotations

import html
import json
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

BASE = "https://www.ksta.de"
FEED_BASE = "https://feed.ksta.de/feed/rss"
MAIN_FEED = f"{FEED_BASE}/index.rss"
SECTION_FEEDS = {
    "politik": f"{FEED_BASE}/politik/index.rss",
    "wirtschaft": f"{FEED_BASE}/wirtschaft/index.rss",
    "sport": f"{FEED_BASE}/sport/index.rss",
    "kultur-medien": f"{FEED_BASE}/kultur-medien/index.rss",
    "panorama": f"{FEED_BASE}/panorama/index.rss",
    "koeln": f"{FEED_BASE}/koeln/index.rss",
    "region": f"{FEED_BASE}/region/index.rss",
    "1-fc-koeln": f"{FEED_BASE}/sport/1-fc-koeln/index.rss",
    "fussball": f"{FEED_BASE}/sport/fussball/index.rss",
    "rhein-sieg-bonn": f"{FEED_BASE}/region/rhein-sieg-bonn/index.rss",
    "leverkusen": f"{FEED_BASE}/region/leverkusen/index.rss",
    "rhein-berg": f"{FEED_BASE}/region/rhein-berg/index.rss",
    "rhein-erft": f"{FEED_BASE}/region/rhein-erft/index.rss",
    "oberberg": f"{FEED_BASE}/region/oberberg/index.rss",
    "euskirchen-eifel": f"{FEED_BASE}/region/euskirchen-eifel/index.rss",
    "gesundheit": f"{FEED_BASE}/ratgeber/gesundheit/index.rss",
}
SECTION_LABELS = {
    "politik": "Politik",
    "wirtschaft": "Wirtschaft",
    "sport": "Sport",
    "kultur-medien": "Kultur & Medien",
    "panorama": "Panorama",
    "koeln": "Köln",
    "region": "Region",
    "1-fc-koeln": "1. FC Köln",
    "fussball": "Fußball",
    "rhein-sieg-bonn": "Rhein-Sieg-Bonn",
    "leverkusen": "Leverkusen",
    "rhein-berg": "Rhein-Berg",
    "rhein-erft": "Rhein-Erft",
    "oberberg": "Oberberg",
    "euskirchen-eifel": "Euskirchen-Eifel",
    "gesundheit": "Gesundheit",
}
SECTIONS = tuple(SECTION_FEEDS)
# Feeds searched by ksta_search_news / ksta_by_author: the main
# feed only — it already contains ~every section item
# (overlap 100% for politik, wirtschaft, sport, koeln;
# region 471/472, panorama 415/418), so the section feeds
# would add ~3 items.
SEARCH_FEEDS = (MAIN_FEED,)
BERLIN_TZ = ZoneInfo("Europe/Berlin")


def validate_limit(limit: int) -> int:
    """Clamp/validate the page size (feeds carry up to 1,612 items)."""
    if not 1 <= limit <= 40:
        raise ValueError(f"limit out of range: {limit} (expected 1..40)")
    return limit


def validate_section(section: str) -> str:
    """Section slug, case-insensitively: politik, wirtschaft,
    sport, kultur-medien, panorama, koeln, region, 1-fc-koeln,
    fussball, rhein-sieg-bonn, leverkusen, rhein-berg,
    rhein-erft, oberberg, euskirchen-eifel or gesundheit.
    The nine tiny Köln-district feeds (chorweiler, ehrenfeld,
    kalk, ...) and bayer-04-leverkusen / verbraucher /
    familie are NOT exposed (5-23 items each; the koeln and
    region aggregates cover them)."""
    key = (section or "").strip().casefold()
    if key not in SECTION_FEEDS:
        raise ValueError(
            "unknown section: "
            f"{section!r} (expected one of {', '.join(SECTIONS)})"
        )
    return key


_TAG_RE = re.compile(r"<[^>]+>")


def _strip_tags(raw: str) -> str:
    text = _TAG_RE.sub("", raw)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def _rfc822(date_text: str) -> str | None:
    if not date_text:
        return None
    try:
        dt = parsedate_to_datetime(date_text.strip())
        if dt is None:
            return None
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat()
    except (ValueError, TypeError):
        return None


def _german_datetime(date_text: str) -> str | None:
    """'10.12.2026, 11:18 Uhr', '10.12.2026 · 10:28 Uhr' or
    '2026-12-10 11:18' (Europe/Berlin) or an ISO datetime such
    as '2026-12-10T10:28:51+01:00' (the JSON-LD datePublished
    form on ksta.de pages) or '2026-12-10T10:28:51' (the
    <time datetime> form) -> UTC ISO string."""
    if not date_text:
        return None
    text = date_text.strip()
    if "T" in text:
        try:
            dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            return None
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=BERLIN_TZ)
        return dt.astimezone(timezone.utc).isoformat()
    for fmt in ("%d.%m.%Y, %H:%M Uhr", "%d.%m.%Y · %H:%M Uhr", "%Y-%m-%d %H:%M"):
        try:
            dt = datetime.strptime(text, fmt)
        except ValueError:
            continue
        return dt.replace(tzinfo=BERLIN_TZ).astimezone(timezone.utc).isoformat()
    return None


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def canonical_link(link: str) -> str:
    """Strip tracking query params from a feed link."""
    parsed = urlparse(link)
    return f"{parsed.scheme}://{parsed.netloc}{parsed.path}"


def _section_from_link(link: str) -> str:
    """First path segment of a ksta.de article URL, e.g.
    'politik' for /politik/afd-in-nrw-...-1436275, 'koeln'
    for /koeln/koelner-innenstadt/..., 'shoppingwelt' for
    /shoppingwelt/... — '' when there is no segment (e.g.
    the channel's home-page link)."""
    parts = [p for p in urlparse(link).path.split("/") if p]
    if not parts:
        return ""
    return parts[0].casefold()


def compact_item(item: ET.Element) -> dict | None:
    """One RSS <item>: title, canonical link, teaser (the plain-
    text description), publish time, section (from the link
    path), author (dc:creator, "" when absent), image_url
    (media:content url, falling back to the enclosure url,
    "" when absent) and paywalled (the
    content-restriction category is "paid").

    Returns None for off-site links (none seen in the feeds
    as of 2026-12-10 — all 1,612 sampled links are
    ksta.de — but the guard stays) and for the channel's
    own home-page link.
    """
    link = ""
    for child in item:
        if _local(child.tag) == "link" and (child.text or "").strip():
            link = canonical_link(child.text.strip())
            break
    if not link.startswith("https://www.ksta.de/"):
        return None
    if urlparse(link).path.rstrip("/") in ("", "/index.html"):
        return None
    title = ""
    description = ""
    published = None
    author = ""
    image_url = ""
    paywalled = False
    for child in item:
        name = _local(child.tag)
        if name == "title":
            title = html.unescape((child.text or "").strip())
        elif name == "description":
            description = _strip_tags(child.text or "")
        elif name == "pubDate":
            published = _rfc822(child.text or "")
        elif name == "creator":
            author = html.unescape((child.text or "").strip())
        elif name == "content":
            # media:content — the image URL is in the url attr.
            if not image_url:
                image_url = html.unescape((child.get("url") or "").strip())
        elif name == "enclosure":
            if not image_url:
                image_url = html.unescape((child.get("url") or "").strip())
        elif name == "category":
            if (child.get("domain") or "") == (
                "https://www.dumont.de/content-restriction"
            ) and (child.text or "").strip().casefold() == "paid":
                paywalled = True
    if not title:
        title = description
    return {
        "title": title,
        "link": link,
        "description": description,
        "published": published,
        "section": _section_from_link(link),
        "author": author,
        "image_url": image_url,
        "paywalled": paywalled,
    }


def parse_rss(xml_text: str) -> dict:
    """Parse a ksta.de RSS feed into {feed_title, count,
    items}. Raises ValueError on malformed XML or a non-RSS
    document."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as e:
        raise ValueError(f"invalid RSS XML: {e}") from e
    if _local(root.tag) != "rss":
        raise ValueError("unexpected feed shape: no <rss> element")
    channel = root.find("channel")
    if channel is None:
        raise ValueError("unexpected feed shape: no <channel> element")
    title_elem = channel.find("title")
    feed_title = (
        html.unescape((title_elem.text or "").strip())
        if title_elem is not None
        else ""
    )
    items = []
    for item in channel.findall("item"):
        compacted = compact_item(item)
        if compacted is not None:
            items.append(compacted)
    return {
        "feed_title": feed_title,
        "count": len(items),
        "items": items,
    }


def sections_directory() -> list:
    """The sections with their official feed URLs — static (the
    feeds carry no topic categories to derive this from
    live)."""
    return [
        {
            "slug": slug,
            "label": SECTION_LABELS[slug],
            "feed": SECTION_FEEDS[slug],
        }
        for slug in SECTIONS
    ]


_H1_RE = re.compile(r"<h1[^>]*>(.*?)</h1>", re.S | re.I)
_TIME_RE = re.compile(r'<time[^>]*datetime="([^"]+)"', re.I)
_ARTICLE_OPEN_RE = re.compile(r"<article\b[^>]*>", re.S | re.I)
_META_DESC_RE = re.compile(
    r'<meta[^>]*name="description"[^>]*content="([^"]*)"',
    re.S | re.I,
)
_META_DESC_RE2 = re.compile(
    r'<meta[^>]*content="([^"]*)"[^>]*name="description"',
    re.S | re.I,
)
# ksta.de uses a quoted type attribute:
# <script type="application/ld+json"> — the regex tolerates
# quoted or unquoted values (the op-online sibling uses
# the unquoted form).
_LD_JSON_RE = re.compile(
    r'<script[^>]*type=["\']?application/ld\+json["\']?[^>]*>'
    r"(.*?)</script>",
    re.S | re.I,
)
# Paywall markers (VERIFIED live on a real KSTA+ article
# 2026-12-10: isAccessibleForFree=false + articleBody empty
# + "isPaywallVisible":true). The bare word "Paywall" is NOT
# a marker: it appears in key names even on free pages.
_PAYWALL_MARKERS = ('"isPaywallVisible":true',)
# The share-widget blob lives inside a <p> — it starts with
# this ("KommentareWeitere OptionenTeilenSchriftDrucken...").
_JS_BLOB_PREFIX = "Kommentare"
# Promo / chrome paragraphs that live inside <article> on
# some pages.
_PROMO_PREFIXES = (
    "Unbegrenzt alle PLUS-Artikel lesen",
    "Dieser Artikel enthält Produkt-Empfehlungen",
    "Copyright:",
)
# "10.12.2026 · 10:28 Uhr" header date line inside <article>.
_HEADER_DATE_RE = re.compile(
    r"(\d{2}\.\d{2}\.\d{4})\s*[·,]\s*(\d{2}:\d{2})\s*Uhr"
)


def _article_block(html_text: str) -> str:
    """The <article> block, found by depth-counting <article>
    tags. Returns "" when there is no such block."""
    m = _ARTICLE_OPEN_RE.search(html_text)
    if not m:
        return ""
    start = m.start()
    depth = 0
    for mm in re.finditer(r"</?article\b", html_text[start:]):
        if mm.group(0) == "<article":
            depth += 1
        else:
            depth -= 1
            if depth == 0:
                return html_text[start:start + mm.end()]
    return html_text[start:]


def _ssr_body(html_text: str, teaser: str = "") -> tuple[str, str, str | None]:
    """Body text from the page's <article> paragraphs, in
    document order, plus the byline author and the header
    date.

    Drops the chrome paragraphs: the "Kommentare..." share-
    widget blob, the "Copyright: ..." image credit, the
    affiliate disclosure ("Dieser Artikel enthält
    Produkt-Empfehlungen..."), the PLUS promo ("Unbegrenzt
    alle PLUS-Artikel lesen ...") and the standalone teaser
    paragraph (identical to the JSON-LD description —
    dropped so the body does not repeat the teaser).
    De-duplicates identical paragraphs. Returns (body,
    author, published).

    Raises ValueError when no usable body paragraphs are found.
    """
    block = _article_block(html_text)
    if not block:
        raise ValueError(
            "no article text found on this page (no <article> block)"
        )
    paras: list[str] = []
    seen: set[str] = set()
    author = ""
    published = None
    dm = _HEADER_DATE_RE.search(_strip_tags(block))
    if dm:
        published = _german_datetime(f"{dm.group(1)} · {dm.group(2)} Uhr")
    for pm in re.finditer(r"<p[^>]*>(.*?)</p>", block, re.S | re.I):
        text = _strip_tags(pm.group(1))
        if not text:
            continue
        if text.startswith(_JS_BLOB_PREFIX):
            continue  # share-widget blob, not article text
        if text.startswith("Von:"):
            if not author:
                author = text[len("Von:"):].strip().rstrip(".")
            continue
        if text.startswith("Von ") and len(text) < 60:
            if not author:
                author = text[len("Von "):].strip().rstrip(".")
            continue
        if teaser and text == teaser:
            continue  # the teaser paragraph repeats the description
        if any(text.startswith(p) for p in _PROMO_PREFIXES):
            continue  # promo / credit paragraph, not text
        if text in seen:
            continue  # repeated paragraph
        seen.add(text)
        paras.append(text)
    body = "\n\n".join(paras).strip()
    if not body:
        raise ValueError(
            "no article text found on this page (the <article> body is "
            "empty after filtering)"
        )
    return body, author, published


def _meta_description(html_text: str) -> str:
    for rx in (_META_DESC_RE, _META_DESC_RE2):
        m = rx.search(html_text)
        if m:
            return html.unescape(m.group(1)).strip()
    return ""


def _author_name(author, people: dict) -> str:
    """Normalise a JSON-LD author value to a plain person name.

    ksta.de's JSON-LD author is an @id reference
    ({"@id": "https://www.ksta.de/#/schema/person/1051931"})
    resolved against the Person nodes of the same @graph
    ("Carolin Vogel"), or an Organization reference on
    agency pieces — the Organization name is NOT a person
    author and is ignored (""). A plain string or a dict
    with a name is accepted too."""
    if isinstance(author, str):
        return author.strip()
    if isinstance(author, dict):
        ref = author.get("@id") or author.get("id") or ""
        if ref and ref in people:
            return people[ref]
        if author.get("@type") == "Organization":
            return ""
        return str(author.get("name") or "").strip()
    if isinstance(author, list):
        for entry in author:
            name = _author_name(entry, people)
            if name:
                return name
    return ""


def _json_ld_news(html_text: str) -> dict:
    """The NewsArticle data from the page's JSON-LD block.

    ksta.de carries ONE JSON-LD block — an @graph whose
    NewsArticle carries headline, description,
    datePublished, articleBody (plain text, real: 1,344
    chars on the Politik sample, 2,818 on the Shoppingwelt
    sample; 0 chars on the paywalled sample) and
    isAccessibleForFree, and whose Person nodes resolve
    the author @id. A top-level NewsArticle block and the
    WebPage/mainEntity form are accepted too, for
    robustness. Returns {} when no usable block is found."""
    for m in _LD_JSON_RE.finditer(html_text):
        try:
            data = json.loads(m.group(1))
        except (ValueError, TypeError):
            continue
        if not isinstance(data, dict):
            continue
        people: dict[str, str] = {}
        news = None
        if "@graph" in data and isinstance(data["@graph"], list):
            for node in data["@graph"]:
                if not isinstance(node, dict):
                    continue
                if node.get("@type") == "Person" and node.get("@id"):
                    people[node["@id"]] = str(node.get("name") or "").strip()
                if "NewsArticle" in str(node.get("@type")):
                    news = node
        elif data.get("@type") == "WebPage":
            main = data.get("mainEntity")
            if isinstance(main, dict):
                news = main
        elif "NewsArticle" in str(data.get("@type")):
            news = data
        if not news:
            continue
        return {
            "headline": str(news.get("headline") or "").strip(),
            "description": str(news.get("description") or "").strip(),
            "datePublished": str(news.get("datePublished") or "").strip(),
            "articleBody": str(news.get("articleBody") or "").strip(),
            "author": _author_name(news.get("author"), people),
            "isAccessibleForFree": news.get("isAccessibleForFree"),
        }
    return {}


def _has_paywall_marker(html_text: str) -> bool:
    return any(m in html_text for m in _PAYWALL_MARKERS)


def parse_article(html_text: str, url: str = "") -> dict:
    """Extract the article from a ksta.de page.

    The body comes from the JSON-LD NewsArticle articleBody
    (plain text) when present; the server-rendered <article>
    paragraphs are the fallback (the "Kommentare..." share-
    widget blob, the "Copyright:" credit, the affiliate
    disclosure, the PLUS promo and the standalone teaser
    paragraph are filtered out). The headline, teaser, date
    and author come from the JSON-LD NewsArticle (the author
    @id is resolved against the @graph Person nodes),
    falling back to the <h1>, the meta description, the
    <time datetime> tag and the header date line. Returns
    {title, description, body, author, published, section,
    word_count, teaser_only, kind, paywalled}. Raises
    ValueError when no usable text is found and the page
    shows no paywall signal. A paywalled page (marker or
    isAccessibleForFree=false + empty body) returns
    paywalled=true with the teaser only, never fabricated
    text — the sampled KSTA+ page's <article> holds only
    teaser fragments, so SSR paragraphs are not used as a
    "sample" on flagged pages; a flagged page whose JSON-LD
    articleBody DOES carry text returns that text as the
    free sample (teaser_only=true).
    """
    ld = _json_ld_news(html_text)
    free = ld.get("isAccessibleForFree")
    flagged = free is False or _has_paywall_marker(html_text)
    article_html = _article_block(html_text) or html_text
    h1 = _H1_RE.search(article_html)
    title = ld.get("headline") or (_strip_tags(h1.group(1)) if h1 else "")
    if not title:
        title_match = re.search(
            r"<title[^>]*>(.*?)</title>", html_text, re.S | re.I
        )
        if title_match:
            title = _strip_tags(title_match.group(1))
            title = re.sub(r"\s*\|\s*KStA\.de.*$", "", title)
    teaser = ld.get("description") or _meta_description(html_text)
    body = (ld.get("articleBody") or "").strip()
    author = ld.get("author") or ""
    published = None
    if ld.get("datePublished"):
        published = _german_datetime(ld["datePublished"])
    if body:
        # JSON-LD body is the primary source; the SSR body is
        # not needed. A flagged page keeps the body as the
        # free sample (teaser_only=true).
        if not published:
            time_m = _TIME_RE.search(article_html) or _TIME_RE.search(html_text)
            if time_m:
                published = _german_datetime(time_m.group(1)) or _rfc822(
                    time_m.group(1)
                )
        description = teaser or (body.split("\n\n", 1)[0] if body else "")
        return {
            "title": title,
            "description": description,
            "body": body,
            "author": author,
            "published": published,
            "section": _section_from_link(url),
            "word_count": len(body.split()),
            "teaser_only": flagged,
            "kind": "article",
            "paywalled": flagged,
        }
    try:
        body, ssr_author, ssr_published = _ssr_body(html_text, teaser=teaser)
    except ValueError:
        if flagged:
            return {
                "title": title,
                "description": teaser,
                "body": "",
                "author": author,
                "published": published,
                "section": _section_from_link(url),
                "word_count": 0,
                "teaser_only": True,
                "kind": "article",
                "paywalled": True,
            }
        raise
    if flagged:
        # The sampled KSTA+ page's <article> holds only teaser
        # fragments (7 words: "Am Ende waren es nur vier
        # Nikoläuse."), not a free sample — a flagged page
        # with an empty JSON-LD body returns the teaser only.
        # (A flagged page whose JSON-LD articleBody DOES carry
        # text is returned as the free sample above.)
        return {
            "title": title,
            "description": teaser,
            "body": "",
            "author": author,
            "published": published,
            "section": _section_from_link(url),
            "word_count": 0,
            "teaser_only": True,
            "kind": "article",
            "paywalled": True,
        }
    if not published:
        published = ssr_published
        if not published:
            time_m = _TIME_RE.search(article_html) or _TIME_RE.search(html_text)
            if time_m:
                published = _german_datetime(time_m.group(1)) or _rfc822(
                    time_m.group(1)
                )
    if not author:
        author = ssr_author
    description = (
        teaser
        or _meta_description(html_text)
        or (body.split("\n\n", 1)[0] if body else "")
    )
    paywalled = flagged
    return {
        "title": title,
        "description": description,
        "body": body,
        "author": author,
        "published": published,
        "section": _section_from_link(url),
        "word_count": len(body.split()),
        "teaser_only": paywalled,
        "kind": "article",
        "paywalled": paywalled,
    }


def search_items(items: list, query: str) -> list:
    """Case-insensitive substring match over title + description
    + section + author."""
    q = (query or "").strip().casefold()
    if not q:
        raise ValueError("query must not be empty")
    return [
        it for it in items
        if q in (it.get("title") or "").casefold()
        or q in (it.get("description") or "").casefold()
        or q in (it.get("section") or "").casefold()
        or q in (it.get("author") or "").casefold()
    ]


def filter_by_author(items: list, author: str) -> list:
    """Case-insensitive substring match over the dc:creator
    author field."""
    q = (author or "").strip().casefold()
    if not q:
        raise ValueError("author must not be empty")
    return [
        it for it in items
        if q in (it.get("author") or "").casefold()
    ]


def dedupe_sort(items: list) -> list:
    """De-duplicate by canonical link, newest first (empty publish
    time sorts last)."""
    seen: dict[str, dict] = {}
    order: list[dict] = []
    for it in items:
        if it["link"] not in seen:
            seen[it["link"]] = it
            order.append(it)
    order.sort(key=lambda it: it.get("published") or "", reverse=True)
    return order
