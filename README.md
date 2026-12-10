# ksta-mcp 📰

mcp-name: io.github.mohammad-abbasi-sh/ksta-mcp

Unofficial **read-only** MCP server for **[ksta.de](https://www.ksta.de)** (Kölner Stadt-Anzeiger) — the daily newspaper with the largest circulation in the Cologne–Bonn Metropolitan Region — via its official RSS feeds (no key, no login) and article pages, whose full text comes from the page's JSON-LD NewsArticle articleBody. Latest news, news by section, keyword search, news by author, the sections directory, and full article text. No key, no login.

> Built by Mohammad Abbasi as part of the "Germany MCP factory". Not affiliated with ksta.de.

## For AI agents

Add to your MCP client config (stdio):

```json
{
  "mcpServers": {
    "ksta": {
      "command": "uvx",
      "args": ["ksta-mcp==0.1.0"]
    }
  }
}
```

Or run locally: `python -m ksta_mcp.server` (needs `mcp<2`, `httpx`).

## Tools

| Tool | Description |
|------|-------------|
| `ksta_latest` | Latest ksta.de news (the official main RSS feed, 1,612 items, ~12 days), newest first — `limit` 1..40. Every item carries a title, a per-article link, a teaser, the section (from the link path), the author (dc:creator — empty on about half of the items), an image URL (media:content / enclosure, image.ds.dumont.de) and publish time, plus a paywalled flag (the content-restriction category: "paid" on 15 of the 1,612 main-feed items) |
| `ksta_by_section` | Latest ksta.de news from one section (the official section RSS feed) — `section`: `politik`, `wirtschaft`, `sport`, `kultur-medien`, `panorama`, `koeln`, `region`, `1-fc-koeln`, `fussball`, `rhein-sieg-bonn`, `leverkusen`, `rhein-berg`, `rhein-erft`, `oberberg`, `euskirchen-eifel` or `gesundheit`; `limit` 1..40. The nine tiny Köln-district feeds (chorweiler, ehrenfeld, kalk, ...) and bayer-04-leverkusen, verbraucher and familie are NOT sections (5-23 items each; the koeln and region aggregates cover them) |
| `ksta_search_news` | Search ksta.de news by keyword (title + teaser + section + author) across the official main RSS feed (1,612 items, ~12 days) — `query` (e.g. "Köln" or "1. FC Köln"), `limit` 1..40. Newest first, de-duplicated by link |
| `ksta_by_author` | Latest ksta.de news by one author (the feeds' dc:creator field) across the main feed — `author` (e.g. "Carolin Vogel", substring match, case-insensitive), `limit` 1..40. About half of the feed items carry no author, so those never match |
| `ksta_sections` | The ksta.de sections with their official RSS feed URLs — politik, wirtschaft, sport, kultur-medien, panorama, koeln, region, 1-fc-koeln, fussball, rhein-sieg-bonn, leverkusen, rhein-berg, rhein-erft, oberberg, euskirchen-eifel, gesundheit |
| `ksta_get_article` | Full text of one ksta.de article page (the page's JSON-LD NewsArticle articleBody, with the server-rendered `<article>` paragraphs as fallback) — `url`: a ksta.de article URL (/politik/<slug>-<id> — KStA article URLs carry NO .html suffix). Returns title, publish time, author ("" on agency pieces without a byline), section, body text and word count. A paywalled (KSTA+) page returns `paywalled: true` with the teaser only (verified live on a real KSTA+ article). Feed URLs, the home page and off-site links are refused |
| `ksta_health` | Reachability probe (ok / blocked / error) — one polite request |

Example output (`ksta_latest`, `limit` 1):

```json
{"feed_title": "Kölner Stadt-Anzeiger", "total_results": 1612, "count": 1,
 "items": [
  {"title": "E-Bike jetzt zinsfrei finanzieren: Rebike 0%-Finanzierung nur im Dezember: Refurbished E-Bikes bis 67% günstiger im Sale",
   "link": "https://www.ksta.de/shoppingwelt/0-prozent-finanzierung-bei-rebike-e-bike-fahrrad-sale-ohne-zinsen-zinsfrei-15-1276298",
   "description": "Rebike Sale mit zinsloser Finanzierung: Sichern Sie sich Ihr Premium-E-Bike und zahlen Sie über Alma in bis zu 12 Monatsraten ab. Hochwertige refurbished Modelle, sofort verfügbar. Nur für kurze Zeit.",
   "published": "2026-12-10T09:28:54+00:00",
   "section": "shoppingwelt", "author": "Carolin Vogel",
   "image_url": "https://image.ds.dumont.de/2026/12/02/0ff65b4a-de9b-49e6-84ef-bd934f9cd80f.jpg?w=1200&auto=format&q=75&format=auto&s=3e6a58b96d1222f8a9c66050e92d5b5c",
   "paywalled": false},
  ...]}
```

Notes:
- The server reads the official **RSS feeds** — main feed `https://feed.ksta.de/feed/rss/index.rss` (1,612 items, ~12 days, channel title "Kölner Stadt-Anzeiger", verified live 2026-12-10) and the sixteen section feeds `https://feed.ksta.de/feed/rss/<section>/index.rss` (politik 167, wirtschaft 76, sport 122, kultur-medien 84, panorama 418, koeln 284, region 472, 1-fc-koeln 59, fussball 62, rhein-sieg-bonn 73, leverkusen 110, rhein-berg 85, rhein-erft 62, oberberg 70, euskirchen-eifel 71, gesundheit 22 — all verified live 2026-12-10).
- **The main feed already contains nearly every section item** (overlap 100% for politik 167/167, wirtschaft 76/76, sport 122/122, koeln 284/284; region 471/472, panorama 415/418) — the section feeds are filters over the same ~12 days, not distinct content. Search and by-author therefore run over the main feed only, which covers ~everything.
- **Feed items carry an author, an image and a paywall flag, but no topic categories** — the section is derived from the link path (/politik/, /koeln/, /region/, /sport/, ...). About half of the main-feed items carry a `dc:creator` author; all carry a `media:content` / `enclosure` image (image.ds.dumont.de). The paywall flag is the `<category domain="https://www.dumont.de/content-restriction">` value: "paid" on 15 of 1,612 items, "free" on 1,597. All 1,612 sampled feed links are on ksta.de — no off-site links were seen, but the guard stays. KStA article URLs carry **no .html suffix** (they end in `-<digits>`); the article fetcher enforces that.
- **Article text, honestly:** ksta.de pages carry **one JSON-LD block — an @graph with a NewsArticle** (headline, description, datePublished, articleBody in plain text, isAccessibleForFree) plus Person nodes the author @id resolves against. Sampled: a Politik article 1,344 chars / 194 words, a Shoppingwelt article 2,818 chars / 382 words. The body is the JSON-LD articleBody; the server-rendered `<article>` paragraphs are the fallback (the "Kommentare..." share-widget blob, the "Copyright:" image credit, the affiliate disclosure and the PLUS promo are filtered out). The JSON-LD author is a Person on bylined pieces ("Carolin Vogel") but an Organization on agency pieces — the Organization name is ignored, so agency pieces report author "". The date comes from the JSON-LD datePublished ("2026-12-10T10:28:51+01:00"), falling back to the `<time datetime="…">` tag and the "DD.MM.YYYY · HH:MM Uhr" header line.
- **Paywall (verified live on a real KSTA+ article, not synthetic):** the sampled KSTA+ article has isAccessibleForFree=false, an empty articleBody (0 chars) and the embedded JSON flag `"isPaywallVisible":true` — `ksta_get_article` returns `paywalled: true` with the teaser only, never fabricated text. The paywalled page's `<article>` holds only teaser fragments (7 words), so a flagged page with an empty JSON-LD body returns the teaser only even though SSR paragraphs exist; a flagged page whose JSON-LD articleBody does carry text returns that text as the free sample (unit-tested with a synthetic fixture).
- **No video pages:** no "/video/" links were found in the 1,612-item main feed — there is no video branch.
- **Name note:** `ksta-mcp` is free on PyPI and npm (both 404) and the official MCP registry lists no ksta.de server — a totally free lane.
- Data: ksta.de's public RSS feeds and article pages — no key, no login, read-only.

## Development

```bash
python3 -m venv .venv && .venv/bin/pip install "mcp<2" httpx pytest
.venv/bin/pip install -e .
.venv/bin/python -m pytest tests/ -q
```

- `tests/test_domain.py` — offline, parses the real captured feeds (main 5 items incl. one paid, Politik 5) plus three real article pages (Politik free, KSTA+ paywalled, Shoppingwelt) and synthetic paywall fixtures
- `tests/test_live.py` — cautious live requests against ksta.de

Tests: 23/23 green (14 offline + 9 live, 2026-12-10).

## License

[PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/) — free for personal and non-commercial use; commercial use needs a separate license (see LICENSE).

---

Built by [Mohammad Abbasi](https://github.com/mohammad-abbasi-sh) — [Almanibama](https://almanibama.ir) · [mabbasi.ir](https://mabbasi.ir)
