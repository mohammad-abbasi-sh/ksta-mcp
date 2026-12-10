# ksta-mcp 📰

mcp-name: io.github.mohammad-abbasi-sh/ksta-mcp

Inoffizieller **schreibgeschützter** MCP-Server für **[ksta.de](https://www.ksta.de)** (Kölner Stadt-Anzeiger) — die Tageszeitung mit der größten Auflage in der Köln-Bonner Metropolregion — über die offiziellen RSS-Feeds (kein Schlüssel, kein Login) und Artikelseiten, deren Volltext aus dem JSON-LD-NewsArticle-articleBody der Seite stammt. Neueste Meldungen, Nachrichten nach Rubrik, Stichwortsuche, Nachrichten nach Autor, das Rubrikenverzeichnis und Artikeltexte. Kein Schlüssel, kein Login.

> Gebaut von Mohammad Abbasi im Rahmen der „Germany MCP factory". Nicht mit ksta.de verbunden.

## Für KI-Agenten

In die MCP-Client-Konfiguration eintragen (stdio):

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

Oder lokal starten: `python -m ksta_mcp.server` (benötigt `mcp<2`, `httpx`).

## Tools

| Tool | Beschreibung |
|------|-------------|
| `ksta_latest` | Neueste ksta.de-Meldungen (der offizielle Haupt-RSS-Feed, 1.612 Einträge, ~12 Tage), neueste zuerst — `limit` 1..40. Jeder Eintrag hat Titel, Link zum Artikel, Teaser, Rubrik (aus dem Linkpfad), Autor (dc:creator — bei etwa der Hälfte der Einträge leer), Bild-URL (media:content / enclosure, image.ds.dumont.de) und Veröffentlichungszeit, plus ein Paywall-Kennzeichen (die content-restriction-Kategorie: „paid" bei 15 der 1.612 Haupt-Feed-Einträge) |
| `ksta_by_section` | Neueste ksta.de-Meldungen aus einer Rubrik (der offizielle Rubriken-RSS-Feed) — `section`: `politik`, `wirtschaft`, `sport`, `kultur-medien`, `panorama`, `koeln`, `region`, `1-fc-koeln`, `fussball`, `rhein-sieg-bonn`, `leverkusen`, `rhein-berg`, `rhein-erft`, `oberberg`, `euskirchen-eifel` oder `gesundheit`; `limit` 1..40. Die neun winzigen Kölner Stadtteil-Feeds (Chorweiler, Ehrenfeld, Kalk, …) sowie bayer-04-leverkusen, verbraucher und familie sind KEINE Rubriken (5–23 Einträge; die Aggregate koeln und region decken sie ab) |
| `ksta_search_news` | ksta.de-Meldungen nach Stichwort suchen (Titel + Teaser + Rubrik + Autor) im offiziellen Haupt-RSS-Feed (1.612 Einträge, ~12 Tage) — `query` (z. B. „Köln" oder „1. FC Köln"), `limit` 1..40. Neueste zuerst, nach Link dedupliziert |
| `ksta_by_author` | Neueste ksta.de-Meldungen eines Autors (das dc:creator-Feld der Feeds) im Haupt-Feed — `author` (z. B. „Carolin Vogel", Teilstring, Groß-/Kleinschreibung egal), `limit` 1..40. Etwa die Hälfte der Feed-Einträge hat keinen Autor und trifft nie |
| `ksta_sections` | Die ksta.de-Rubriken mit ihren offiziellen RSS-Feed-URLs — politik, wirtschaft, sport, kultur-medien, panorama, koeln, region, 1-fc-koeln, fussball, rhein-sieg-bonn, leverkusen, rhein-berg, rhein-erft, oberberg, euskirchen-eifel, gesundheit |
| `ksta_get_article` | Volltext einer ksta.de-Artikelseite (der JSON-LD-NewsArticle-articleBody der Seite, mit den serverseitig gerenderten `<article>`-Absätzen als Fallback) — `url`: eine ksta.de-Artikel-URL (/politik/<slug>-<id> — KStA-Artikel-URLs haben KEIN .html-Suffix). Liefert Titel, Veröffentlichungszeit, Autor ("" bei Agenturmeldungen ohne Byline), Rubrik, Text und Wortzahl. Eine Paywall-Seite (KSTA+) liefert `paywalled: true` mit nur dem Teaser (live an einem echten KSTA+-Artikel verifiziert). Feed-URLs, Startseite und externe Links werden abgelehnt |
| `ksta_health` | Erreichbarkeitsprüfung (ok / blocked / error) — eine höfliche Anfrage |

Beispielausgabe (`ksta_latest`, `limit` 1):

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

Hinweise:
- Der Server liest die offiziellen **RSS-Feeds** — Haupt-Feed `https://feed.ksta.de/feed/rss/index.rss` (1.612 Einträge, ~12 Tage, Kanal-Titel „Kölner Stadt-Anzeiger", live verifiziert am 2026-12-10) und die sechzehn Rubriken-Feeds `https://feed.ksta.de/feed/rss/<rubrik>/index.rss` (politik 167, wirtschaft 76, sport 122, kultur-medien 84, panorama 418, koeln 284, region 472, 1-fc-koeln 59, fussball 62, rhein-sieg-bonn 73, leverkusen 110, rhein-berg 85, rhein-erft 62, oberberg 70, euskirchen-eifel 71, gesundheit 22 — alle live verifiziert am 2026-12-10).
- **Der Haupt-Feed enthält bereits fast alle Rubriken-Einträge** (Überschneidung 100 % bei politik 167/167, wirtschaft 76/76, sport 122/122, koeln 284/284; region 471/472, panorama 415/418) — die Rubriken-Feeds sind Filter über dieselben ~12 Tage, keine eigenen Inhalte. Suche und Autorensuche laufen daher nur über den Haupt-Feed, der fast alles abdeckt.
- **Feed-Einträge haben Autor, Bild und Paywall-Kennzeichen, aber keine Themenkategorien** — die Rubrik stammt aus dem Linkpfad (/politik/, /koeln/, /region/, /sport/, …). Etwa die Hälfte der Haupt-Feed-Einträge hat einen `dc:creator`-Autor; alle haben ein `media:content`- / `enclosure`-Bild (image.ds.dumont.de). Das Paywall-Kennzeichen ist der `<category domain="https://www.dumont.de/content-restriction">`-Wert: „paid" bei 15 von 1.612 Einträgen, „free" bei 1.597. Alle 1.612 untersuchten Feed-Links zeigen auf ksta.de — keine externen Links, die Prüfung bleibt trotzdem. KStA-Artikel-URLs haben **kein .html-Suffix** (sie enden auf `-<Ziffern>`); der Artikel-Abruf erzwingt das.
- **Artikeltext, ehrlich:** ksta.de-Seiten haben **einen JSON-LD-Block — einen @graph mit einem NewsArticle** (headline, description, datePublished, articleBody als Klartext, isAccessibleForFree) plus Person-Knoten, gegen die die Autor-@id aufgelöst wird. Stichproben: ein Politik-Artikel 1.344 Zeichen / 194 Wörter, ein Shoppingwelt-Artikel 2.818 Zeichen / 382 Wörter. Der Text ist der JSON-LD-articleBody; die serverseitig gerenderten `<article>`-Absätze sind der Fallback (der „Kommentare…"-Share-Widget-Blob, die „Copyright:"-Bildunterschrift, der Affiliate-Hinweis und die PLUS-Werbung werden herausgefiltert). Der JSON-LD-Autor ist eine Person bei namentlichen Stücken („Carolin Vogel"), aber eine Organization bei Agenturmeldungen — der Organisationsname wird ignoriert, Agenturmeldungen melden Autor „". Das Datum stammt aus dem JSON-LD-datePublished („2026-12-10T10:28:51+01:00"), als Fallback aus dem `<time datetime="…">`-Tag und der Kopfzeile „TT.MM.JJJJ · HH:MM Uhr".
- **Paywall (live an einem echten KSTA+-Artikel verifiziert, nicht synthetisch):** Der untersuchte KSTA+-Artikel hat isAccessibleForFree=false, einen leeren articleBody (0 Zeichen) und das eingebettete JSON-Kennzeichen `"isPaywallVisible":true` — `ksta_get_article` liefert `paywalled: true` mit nur dem Teaser, nie erfundenen Text. Der `<article>`-Block der Paywall-Seite enthält nur Teaser-Fragmente (7 Wörter), daher liefert eine markierte Seite mit leerem JSON-LD-Body nur den Teaser, auch wenn SSR-Absätze existieren; eine markierte Seite, deren JSON-LD-articleBody Text trägt, liefert diesen Text als kostenlose Leseprobe (mit synthetischem Fixture als Unit-Test abgedeckt).
- **Keine Videoseiten:** Im 1.612-Einträge-Haupt-Feed wurden keine „/video/"-Links gefunden — es gibt keinen Video-Zweig.
- **Namenshinweis:** `ksta-mcp` ist auf PyPI und npm frei (beide 404), und die offizielle MCP-Registry listet keinen ksta.de-Server — eine völlig freie Spur.
- Daten: die öffentlichen RSS-Feeds und Artikelseiten von ksta.de — kein Schlüssel, kein Login, nur lesend.

## Entwicklung

```bash
python3 -m venv .venv && .venv/bin/pip install "mcp<2" httpx pytest
.venv/bin/pip install -e .
.venv/bin/python -m pytest tests/ -q
```

- `tests/test_domain.py` — offline, parst die echten aufgezeichneten Feeds (Haupt-Feed 5 Einträge inkl. eines bezahlten, Politik 5) plus drei echte Artikelseiten (Politik frei, KSTA+ hinter Paywall, Shoppingwelt) und synthetische Paywall-Fixtures
- `tests/test_live.py` — vorsichtige Live-Anfragen an ksta.de

Tests: 23/23 grün (14 offline + 9 live, 2026-12-10).

## Lizenz

[PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/) — kostenlos für den persönlichen und nicht-kommerziellen Gebrauch; kommerzielle Nutzung braucht eine separate Lizenz (siehe LICENSE).

---

Gebaut von [Mohammad Abbasi](https://github.com/mohammad-abbasi-sh) — [Almanibama](https://almanibama.ir) · [mabbasi.ir](https://mabbasi.ir)
