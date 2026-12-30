"""Free Social Trend Scout (TikTok / Threads / Instagram / Google Maps buzz via DuckDuckGo HTML).

No paid scraping API required: queries public search snippets for trending TikTok,
Threads, and top-rated Google Maps spots in the destination, extracting place mentions,
buzz signals, and viral hashtags that the Verifier cross-matches against real map places.
"""

from __future__ import annotations

import html
import re
from urllib.parse import parse_qs, unquote, urlparse

from pokotrip.config import Settings
from pokotrip.models import SocialSignal
from pokotrip.tools.http_utils import make_async_client

LINK_RE = re.compile(
    r'<a[^>]+class="result__a"[^>]+href="(?P<href>[^"]+)"[^>]*>(?P<title>.*?)</a>',
    re.IGNORECASE | re.DOTALL,
)
SNIPPET_RE = re.compile(
    r'<a[^>]+class="result__snippet"[^>]*>(?P<snippet>.*?)</a>|<div[^>]+class="result__snippet"[^>]*>(?P<snippet2>.*?)</div>',
    re.IGNORECASE | re.DOTALL,
)
TAG_STRIP_RE = re.compile(r"<[^>]+>")


def _clean_html(raw: str) -> str:
    return " ".join(html.unescape(TAG_STRIP_RE.sub(" ", raw)).split()).strip()


def _unwrap_ddg_url(href: str) -> str:
    if "uddg=" in href:
        parsed = urlparse(href)
        qs = parse_qs(parsed.query)
        if "uddg" in qs and qs["uddg"]:
            return unquote(qs["uddg"][0])
    return href


def _detect_platform(url: str, title: str) -> str:
    low = f"{url} {title}".lower()
    if "tiktok.com" in low or "tiktok" in low:
        return "tiktok"
    if "threads.net" in low or "threads" in low:
        return "threads"
    if "instagram.com" in low or "instagram" in low:
        return "instagram"
    if "google.com/maps" in low or "google maps" in low:
        return "google_maps"
    return "web"


def _extract_buzz_tags(text: str) -> list[str]:
    low = text.lower()
    tags: list[str] = []
    keyword_map = [
        ("tiktok", "Hot TikTok"),
        ("viral", "Đang viral"),
        ("triệu view", "Triệu view"),
        ("xếp hàng", "Quán đông khách"),
        ("view", "View sống ảo"),
        ("hoàng hôn", "Ngắm hoàng hôn"),
        ("sunset", "Ngắm hoàng hôn"),
        ("hidden", "Hidden gem"),
        ("local", "Quán local"),
        ("specialty", "Specialty coffee"),
        ("matcha", "Trend Matcha"),
        ("michelin", "Michelin / Top rated"),
        ("4.8", "Top Google Maps"),
        ("4.9", "Top Google Maps"),
        ("chợ đêm", "Ẩm thực đêm"),
    ]
    for needle, label in keyword_map:
        if needle in low and label not in tags:
            tags.append(label)
    return tags[:4] or ["Gợi ý MXH"]


async def scout_social_trends(
    destination: str,
    vibes: list[str],
    settings: Settings,
    max_signals: int = 16,
    cafe_style: str = "both",
    cuisine_prefs: list[str] | None = None,
) -> list[SocialSignal]:
    """Search public web/TikTok/Threads/Google Maps trend discussions tailored to user preferences."""
    cafe_kw = (
        "cafe view đẹp sống ảo"
        if cafe_style == "view"
        else "specialty coffee quán cà phê ngon"
        if cafe_style == "quality"
        else "quán cafe hot đẹp ngon"
    )
    cuisine_map = {
        "noodle_soup": "phở bún mì món nước ngon",
        "japanese": "quán nhật ramen sushi izakaya ngon",
        "western": "quán âu bistro steak pasta brunch ngon",
        "bbq_seafood": "quán nướng lẩu hải sản ngon",
        "street_food": "ăn vặt chợ đêm ngon",
        "local": "đặc sản địa phương ngon",
    }
    extra_cuisines = [cuisine_map[c] for c in (cuisine_prefs or []) if c in cuisine_map]
    food_kw = extra_cuisines[0] if extra_cuisines else "ăn gì quán ngon địa phương"

    queries = [
        f"tiktok {cafe_kw} {destination} review",
        f"tiktok {food_kw} ở {destination} review",
        f"top quán đánh giá cao google maps {destination}",
    ]
    if len(extra_cuisines) > 1:
        queries.append(f"review {extra_cuisines[1]} {destination}")
    elif "nightlife" in vibes or "hidden_gem" in vibes:
        queries.append(f"threads hidden gem chill tối {destination}")

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
        )
    }

    signals: list[SocialSignal] = []
    seen_urls: set[str] = set()

    async with make_async_client(
        timeout=min(settings.http_timeout_seconds, 10.0),
        headers=headers,
        follow_redirects=True,
    ) as client:
        for q in queries:
            try:
                resp = await client.post(
                    "https://html.duckduckgo.com/html/",
                    data={"q": q},
                )
                items: list[tuple[str, str, str]] = []
                if resp.status_code == 200:
                    body = resp.text
                    links = list(LINK_RE.finditer(body))
                    snippets = list(SNIPPET_RE.finditer(body))
                    for idx, match in enumerate(links[:6]):
                        u = _unwrap_ddg_url(match.group("href"))
                        t = _clean_html(match.group("title"))
                        sn = ""
                        if idx < len(snippets):
                            sn = _clean_html(
                                snippets[idx].group("snippet") or snippets[idx].group("snippet2") or ""
                            )
                        items.append((u, t, sn))

                # Yahoo organic fallback if DDG throttles with 202 / empty links
                if not items:
                    yr = await client.get("https://search.yahoo.com/search", params={"p": q})
                    if yr.status_code == 200:
                        for blk in re.split(r'<div[^>]+class="[^"]*\bdd\s+algo\b[^"]*"', yr.text, flags=re.I)[1:7]:
                            ru_m = re.search(r'RU=(https?%3a%2f%2f[^/"]+)', blk, re.I)
                            u = unquote(ru_m.group(1)) if ru_m else ""
                            tm = re.search(r"<h3[^>]*>(.*?)</h3>", blk, re.I | re.S)
                            t = _clean_html(tm.group(1)) if tm else ""
                            sm = re.search(r'<div[^>]+class="[^"]*compText[^"]*"[^>]*>(.*?)</div>', blk, re.I | re.S)
                            sn = _clean_html(sm.group(1)) if sm else ""
                            if u:
                                items.append((u, t, sn))

                for url, title, snippet in items:
                    if not url or url in seen_urls or "ad_domain=" in url.lower():
                        continue
                    seen_urls.add(url)
                    platform = _detect_platform(url, title)
                    combined = f"{title} {snippet}"
                    buzz_tags = _extract_buzz_tags(combined)
                    viral_score = 0.85 if platform == "tiktok" else 0.78 if platform in {"threads", "google_maps"} else 0.65
                    signals.append(
                        SocialSignal(
                            platform=platform,  # type: ignore[arg-type]
                            title=title[:140],
                            snippet=snippet[:240],
                            url=url,
                            buzz_tags=buzz_tags,
                            viral_score=viral_score,
                        )
                    )
                    if len(signals) >= max_signals:
                        return signals
            except Exception:
                continue

    return signals
