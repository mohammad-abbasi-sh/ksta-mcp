"""HTTP layer for ksta_mcp — plain httpx GETs against ksta.de.

Endpoints, all public, no key, no login:
- the official RSS feeds: https://feed.ksta.de/feed/rss/index.rss
  (main feed, 1,612 items, ~12 days) and the section feeds
  https://feed.ksta.de/feed/rss/<section>/index.rss (politik
  167, wirtschaft 76, sport 122, kultur-medien 84, panorama
  418, koeln 284, region 472, 1-fc-koeln 59, fussball 62,
  rhein-sieg-bonn 73, leverkusen 110, rhein-berg 85,
  rhein-erft 62, oberberg 70, euskirchen-eifel 71,
  gesundheit 22 — all verified live 2026-12-10).
- article pages: https://www.ksta.de/<section>/<slug>-<id>
  (e.g. /politik/sachsen-anhalt-umfrage-zur-wahl-von-
  ulrich-siegmund-1436987 — KStA article URLs carry NO
  .html suffix) — the full text is read from the page's
  JSON-LD NewsArticle articleBody (see domain.parse_article),
  with the server-rendered <article> paragraphs as fallback.
  Articles carry a named author (the JSON-LD Person node)
  on some sampled pages; agency pieces may not.

Only ksta.de / feed.ksta.de are ever fetched. Feed items
that link off-site (none seen as of 2026-12-10 — all 1,612
sampled links are ksta.de) are never fetched: fetch_article
only accepts www.ksta.de article URLs ending in -<digits>.
"""
from __future__ import annotations

import os
import re
import ssl
import time
from urllib.parse import urlparse

import httpx

from . import domain as _dom

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
TIMEOUT = 25.0
ALLOWED_HOSTS = ("www.ksta.de", "ksta.de")
FEED_HOSTS = ("feed.ksta.de",)
HEALTH_URL = "https://feed.ksta.de/feed/rss/index.rss"
_ARTICLE_RE = re.compile(r"-\d+$")


class KstaError(RuntimeError):
    pass


def _verify():
    """TLS trust store: the OS bundle when present, else httpx/certifi.

    The OS bundle matters behind MITM egress proxies (their CA is in the
    system store, not in certifi) and is the right default on Linux
    anyway; on systems without it we fall back to certifi.
    """
    for path in (
        "/etc/ssl/certs/ca-certificates.crt",
        ssl.get_default_verify_paths().openssl_cafile,
    ):
        if path and os.path.exists(path):
            return ssl.create_default_context(cafile=path)
    return True


def _client(accept: str) -> httpx.Client:
    # NOTE: we read the proxy URL from the environment but never log it.
    # trust_env=False because httpx fails to parse bracketed IPv6 entries
    # (e.g. [::1]) that some environments put in no_proxy.
    proxy = os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY")
    return httpx.Client(
        headers={"User-Agent": UA, "Accept": accept},
        timeout=TIMEOUT,
        proxy=proxy or None,
        trust_env=False,
        verify=_verify(),
        follow_redirects=True,
    )


def _check_host(url: str, hosts: tuple[str, ...]) -> None:
    host = (urlparse(url).netloc or "").lower()
    if host not in hosts:
        raise KstaError(
            f"only {', '.join(hosts)} pages are fetched "
            f"(got {host or url!r})"
        )


def _get(url: str, accept: str) -> str:
    """GET with one retry on 429/5xx and on transient network errors."""
    last_exc: Exception | None = None
    r: httpx.Response | None = None
    for attempt in range(2):
        try:
            with _client(accept) as c:
                r = c.get(url)
        except httpx.HTTPError as e:
            last_exc = e
            if attempt == 0:
                time.sleep(1.0)
                continue
            raise KstaError(f"network error fetching {url}: {e}") from e
        if r.status_code in (429, 500, 502, 503):
            if attempt == 0:
                time.sleep(1.0)
                continue
        break
    assert r is not None  # loop always assigns r or raises
    if r.status_code == 403:
        raise KstaError(
            f"ksta.de returned HTTP 403 for {url} (bot wall) — try again later"
        )
    if r.status_code == 429:
        raise KstaError(
            "ksta.de rate-limited the request (HTTP 429) — try again later"
        )
    if r.status_code != 200:
        raise KstaError(f"ksta.de returned HTTP {r.status_code} for {url}")
    return r.text


def fetch_feed(url: str) -> str:
    """GET one of the official ksta.de RSS feeds; returns the raw XML text."""
    parsed = urlparse(url)
    host = (parsed.netloc or "").lower()
    ok = host in FEED_HOSTS and parsed.path.endswith("/index.rss")
    if not ok:
        raise KstaError(
            f"only the ksta.de RSS feed URLs are fetched (got {url!r})"
        )
    return _get(url, "application/rss+xml, application/xml, text/xml, */*")


def fetch_article(url: str) -> str:
    """GET one ksta.de article page; returns the raw HTML.

    Article URLs end in -<digits> with NO .html suffix (e.g.
    /politik/sachsen-anhalt-umfrage-zur-wahl-von-ulrich-
    siegmund-1436987, /shoppingwelt/0-prozent-finanzierung-
    bei-rebike-...-1276298). Feed URLs (/feed/rss/...),
    the home page and any other host are refused.
    """
    parsed = urlparse(url)
    if parsed.fragment:
        raise KstaError(
            "URLs with a fragment are not articles (got {url!r})".format(url=url)
        )
    _check_host(url, ALLOWED_HOSTS)
    path = parsed.path
    if path.rstrip("/") in ("", "/index.html"):
        raise KstaError(
            "only ksta.de article URLs are fetched — the home page "
            f"and feed URLs are not articles (got {url!r})"
        )
    if path.endswith((".rss", ".rdf", ".xml", ".html")):
        raise KstaError(
            "only ksta.de article URLs are fetched — feed URLs are "
            f"not articles (got {url!r})"
        )
    if not _ARTICLE_RE.search(path.rstrip("/")):
        raise KstaError(
            "only ksta.de article URLs (ending in -<digits>) are fetched "
            f"(got {url!r})"
        )
    return _get(url, "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8")


def health_check() -> dict:
    """One polite probe of the source feed.

    Returns {"status": "ok"|"blocked"|"error", "http_status": int|None,
    "url": ..., "detail": ...}. Used by the `ksta_health` tool
    and the daily smoke CI.
    """
    url = HEALTH_URL
    try:
        fetch_feed(url)
    except KstaError as e:
        msg = str(e)
        if "403" in msg:
            return {"status": "blocked", "http_status": 403, "url": url, "detail": msg}
        if "429" in msg:
            return {"status": "blocked", "http_status": 429, "url": url, "detail": msg}
        return {"status": "error", "http_status": None, "url": url, "detail": msg}
    return {"status": "ok", "http_status": 200, "url": url}
