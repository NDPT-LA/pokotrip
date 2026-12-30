"""Zero-key Real Place Photo, Menu, Check-in Spot & Review Scout.

Fetches real venue photos (space/view, food/drinks, menu, check-in corners) and real visitor
review snippets without requiring paid API keys:
1. DuckDuckGo HTML review search -> extracts review highlights & parses top organic review articles
   (VinWonders, RestaurantGuru, travel blogs, tourism boards) for captioned photos & photo-spot tips.
2. Wikimedia Commons geosearch + Wikipedia pageimages -> clean CC photos for landmarks & viewpoints.
3. Smart photo-kind classification (`space`, `food`, `menu`, `checkin`) + venue relevance filtering.
"""

from __future__ import annotations

import asyncio
import html
import re
import unicodedata
from urllib.parse import parse_qs, unquote, urljoin, urlparse

from pokotrip.config import Settings
from pokotrip.models import PhotoKind, PhotoSpot, PlaceCandidate, PlacePhoto, ReviewHighlight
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

BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7",
}

SKIP_ARTICLE_DOMAINS = (
    "facebook.com",
    "m.facebook.com",
    "instagram.com",
    "tiktok.com",
    "youtube.com",
    "youtu.be",
    "pinterest.com",
    "twitter.com",
    "x.com",
    "threads.net",
    "linkedin.com",
    "shopee.vn",
    "lazada.vn",
    "tiki.vn",
    "tripadvisor.com",
    "tripadvisor.com.vn",
    "yelp.com",
    "vietnammm.com",
    "grab.com",
    "duckduckgo.com",
    "bing.com",
    "google.com",
    "yahoo.com",
    "r.search.yahoo.com",
    "wikipedia.org",
)

PREFERRED_REVIEW_DOMAINS = (
    "vinwonders.com",
    "restaurantguru.com",
    "discoverhongkong.com",
    "mia.vn",
    "hoadalattravel.vn",
    "travel.com.vn",
    "tinhte.vn",
    "vietnhan.org",
    "dulich",
    "review",
    "foody.vn",
    "riviu",
    "klook.com",
    "traveloka.com",
    "vnexpress.net",
    "kenh14.vn",
    "cafef.vn",
    "timeout.com",
    "japan-guide.com",
    "matcha-jp.com",
    "savorjapan.com",
    "shibuya-scramble-square.com",
    "wanderlog.com",
    "guide.michelin.com",
)

BAD_IMAGE_SUBSTRINGS = (
    "logo",
    "icon",
    "avatar",
    "banner",
    "ads",
    "advert",
    "sprite",
    ".svg",
    ".gif",
    "1x1",
    "placeholder",
    "loading",
    "flag",
    "star",
    "arrow",
    "style/images",
    "fi-rr",
    "btn",
    "button",
    "badge",
    "footer",
    "header",
    "qrcode",
    "qr-",
    "app-store",
    "google-play",
    "bo-cong-thuong",
    "dmca",
    "booking-static",
    "vinpearl.com/tours",
    "gravatar",
    "emoji",
    "thumb-up",
    "social-share",
    "share-",
    "default-avatar",
    "no-image",
    "img-holder",
    "/holder/",
    "blank.",
    "pixel.",
    "tracking",
    "themes/",
    "announce_",
    "og-card",
    "w=210",
    "150x150",
    "100x100",
    "80x80",
    "64x64",
    "32x32",
)

MENU_KEYWORDS = (
    "menu",
    "thực đơn",
    "thuc don",
    "bảng giá",
    "bang gia",
    "price",
    "giá cả",
    "giá nước",
    "giá món",
)

CHECKIN_KEYWORDS = (
    "check-in",
    "checkin",
    "check in",
    "sống ảo",
    "song ao",
    "góc chụp",
    "goc chup",
    "chụp ảnh",
    "chup anh",
    "photo spot",
    "photospot",
    "instagram",
    "cầu thang",
    "cau thang",
    "nhà kính",
    "nha kinh",
    "toa tàu",
    "toa tau",
    "ban công",
    "ban cong",
    "săn mây",
    "san may",
    "hoàng hôn",
    "hoang hon",
    "sunset",
    "sunrise",
    "bình minh",
    "binh minh",
    "sky edge",
    "escalator",
    "lookout",
    "vườn cúc",
    "vuon cuc",
)

FOOD_KEYWORDS = (
    "food",
    "meal",
    "dish",
    "drink",
    "beverage",
    "cuisine",
    "món ăn",
    "mon an",
    "đồ ăn",
    "do an",
    "đồ uống",
    "do uong",
    "nước uống",
    "nuoc uong",
    "thức uống",
    "cà phê",
    "ca phe",
    "coffee",
    "latte",
    "espresso",
    "cold brew",
    "matcha",
    "trà",
    "tea",
    "bánh",
    "banh",
    "phở",
    "pho",
    "bún",
    "bun",
    "mì",
    "ramen",
    "sushi",
    "gyukatsu",
    "mochi",
    "malo",
    "mango",
    "lẩu",
    "lau",
    "hotpot",
    "nướng",
    "nuong",
    "bbq",
    "nem",
    "hải sản",
    "hai san",
    "seafood",
    "dessert",
    "kem",
    "cocktail",
    "mocktail",
    "xíu mại",
    "xiu mai",
    "cơm",
    "com tam",
    "pancake",
    "hotcake",
    "fishball",
    "cá viên",
    "sữa đậu nành",
    "bánh tráng",
)

GENERIC_STOPWORDS = {
    "tiem", "quan", "nha", "hang", "cafe", "caffe", "coffee", "the", "and",
    "pho", "duong", "phuong", "da", "lat", "sai", "gon", "tokyo", "truong",
    "chau", "cheung", "ho", "chi", "minh", "viet", "nam", "tai", "o", "va",
    "cho", "dem", "ngay", "buoi", "sang", "toi", "chieu", "trua", "co",
    "view", "dep", "ngon", "noi", "tieng", "cua", "review",
    "observation", "deck", "street", "park", "beach", "hotel", "bakery",
    "shop", "cake", "dessert", "seafood", "pier", "ramen", "sushi", "bar",
    "restaurant", "cocktail", "specialty", "riverside", "pavilion", "forest",
    "walk", "north", "south", "little", "new", "old", "big", "cong", "vien",
    "banh", "bun", "com", "lau", "nuong", "xeo", "can", "cuon", "mi", "tra",
    "hoang", "hon", "canh", "nang", "som", "chill", "am", "cung", "trung",
    "tam", "bep", "dia", "chuan", "goc", "ngam", "toan", "quoc", "gia",
}


def strip_accents(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text)
    stripped = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    return stripped.replace("đ", "d").replace("Đ", "D")


CITY_SEARCH_ALIASES: dict[str, str] = {
    "trường châu": "Cheung Chau Hong Kong",
    "truong chau": "Cheung Chau Hong Kong",
    "hồng kông": "Hong Kong",
    "sài gòn": "Ho Chi Minh City Saigon",
}


def _search_city_term(destination: str) -> str:
    low = destination.strip().lower()
    for k, alias in CITY_SEARCH_ALIASES.items():
        if k in low:
            return alias
    return destination.strip()


def clean_place_search_name(name: str) -> str:
    """Turn a display title like 'Đồi Thiên Phúc Đức (Săn mây 04:30)' into a crisp search name."""
    # Prefer the more distinctive half when a showcase name lists two options with '/'
    primary = name.split("/")[0].strip()
    primary = primary.split("—")[0].strip()
    primary = re.sub(r"\([^)]*\)", "", primary).strip()
    return re.sub(r"\s+", " ", primary) or name.strip()


def _extract_tokens(text: str) -> set[str]:
    norm = strip_accents(text.lower())
    words = re.findall(r"[a-z0-9]{2,}", norm)
    return {w for w in words if w not in GENERIC_STOPWORDS}


def _has_keyword(haystack_raw: str, haystack_ascii: str, keywords: tuple[str, ...]) -> bool:
    for kw in keywords:
        kw_ascii = strip_accents(kw.lower())
        if len(kw_ascii) <= 4 and " " not in kw_ascii:
            if re.search(rf"(?<![a-z0-9]){re.escape(kw_ascii)}(?![a-z0-9])", haystack_ascii):
                return True
        else:
            if kw in haystack_raw or kw_ascii in haystack_ascii:
                return True
    return False


def classify_photo_kind(caption: str, url: str = "", place_category: str = "") -> PhotoKind:
    """Classify a venue photo into `menu`, `checkin`, `food`, or `space` based on caption + URL."""
    # Remove venue-type prefixes ("Tiệm Cà Phê", "Quán Cà Phê") so a cafe's name alone doesn't force `food`
    cap_clean = re.sub(r"\b(tiệm|quán)\s+(cà\s*phê|cafe|coffee|ăn)\b", " ", caption, flags=re.IGNORECASE)
    haystack = f"{cap_clean} {unquote(url)}".lower()
    haystack_ascii = strip_accents(haystack)

    if _has_keyword(haystack, haystack_ascii, MENU_KEYWORDS):
        return "menu"

    if any(k in haystack or k in haystack_ascii for k in ("-interior", "-exterior", "-facade", "-design", "khong-gian", "không gian", "khong gian", "mat tien", "mặt tiền")):
        if _has_keyword(haystack, haystack_ascii, ("check-in", "checkin", "sống ảo", "góc chụp")):
            return "checkin"
        return "space"

    if _has_keyword(haystack, haystack_ascii, CHECKIN_KEYWORDS):
        return "checkin"

    if _has_keyword(haystack, haystack_ascii, FOOD_KEYWORDS):
        return "food"

    if place_category in {"sunset", "cloud_hunting"}:
        return "checkin"
    return "space"


def _trim_sentence(text: str, max_len: int = 195) -> str:
    clean = " ".join(text.split()).strip()
    if len(clean) <= max_len:
        return clean
    cut = clean[:max_len]
    # Prefer ending at a sentence boundary or complete word
    for sep in (". ", "! ", "? "):
        idx = cut.rfind(sep)
        if idx >= max_len // 2:
            return cut[: idx + 1]
    sp = cut.rfind(" ")
    return (cut[:sp] if sp > 40 else cut).rstrip(",;:- ") + "…"


def _clean_html(raw: str) -> str:
    return " ".join(html.unescape(TAG_STRIP_RE.sub(" ", raw)).split()).strip()


def _unwrap_ddg_url(href: str) -> str:
    if "uddg=" in href:
        parsed = urlparse(href)
        qs = parse_qs(parsed.query)
        if "uddg" in qs and qs["uddg"]:
            return unquote(qs["uddg"][0])
    return href


def _friendly_source_name(url: str) -> str:
    host = (urlparse(url).hostname or "").lower().removeprefix("www.")
    mapping = {
        "vinwonders.com": "VinWonders",
        "restaurantguru.com": "RestaurantGuru",
        "discoverhongkong.com": "Discover Hong Kong",
        "mia.vn": "MIA.vn",
        "hoadalattravel.vn": "HoaDaLatTravel",
        "travel.com.vn": "Vietravel",
        "tinhte.vn": "Tinhte Review",
        "vnexpress.net": "VnExpress",
        "kenh14.vn": "Kenh14",
        "klook.com": "Klook",
        "traveloka.com": "Traveloka",
        "guide.michelin.com": "Michelin Guide",
        "commons.wikimedia.org": "Wikimedia Commons",
        "en.wikipedia.org": "Wikipedia",
        "vi.wikipedia.org": "Wikipedia",
        "japan-guide.com": "Japan Guide",
        "timeout.com": "Time Out",
    }
    for dom, label in mapping.items():
        if dom in host:
            return label
    parts = host.split(".")
    return parts[0].capitalize() if parts else "Review Web"


def _is_good_image_url(url: str) -> bool:
    if not url.startswith("https://") and not url.startswith("http://"):
        return False
    low = url.lower()
    if any(bad in low for bad in BAD_IMAGE_SUBSTRINGS):
        return False
    path = urlparse(low).path
    if not re.search(r"\.(jpe?g|webp|png)$", path) and "wikimedia.org" not in low:
        return False
    return True


def _extract_article_photos(
    page_html: str,
    base_url: str,
    place: PlaceCandidate,
    destination: str,
) -> list[PlacePhoto]:
    """Parse real content images from a review article, filtering out sidebar promos and icons."""
    # Narrow to main/article body when possible to avoid header/footer/sidebar related-post promos
    article_html = page_html
    for tag in ("article", "main"):
        m = re.search(rf"<{tag}\b[^>]*>(.*?)</{tag}>", page_html, re.IGNORECASE | re.DOTALL)
        if m and len(m.group(1)) > 1200:
            article_html = m.group(1)
            break

    # Strip aside/nav/footer blocks inside article
    article_html = re.sub(r"<(aside|nav|footer|script|style)\b[^>]*>.*?</\1>", " ", article_html, flags=re.IGNORECASE | re.DOTALL)

    clean_name = clean_place_search_name(place.name)
    place_tokens = _extract_tokens(clean_name)
    dest_tokens = _extract_tokens(destination)
    source_name = _friendly_source_name(base_url)

    # Does the article URL/title specifically belong to this place?
    url_tokens = _extract_tokens(unquote(base_url))
    title_m = re.search(r"<title[^>]*>(.*?)</title>", page_html, re.IGNORECASE | re.DOTALL)
    page_title = _clean_html(title_m.group(1)) if title_m else ""
    title_tokens = _extract_tokens(page_title)
    article_matches_place = bool(place_tokens & (url_tokens | title_tokens))

    # Avoid cross-city promo images (e.g. "Times City Hà Nội" on a Đà Lạt VinWonders article)
    other_city_markers = {
        "hà nội", "ha noi", "times city", "nha trang", "phú quốc", "phu quoc",
        "hạ long", "ha long", "sapa", "đà nẵng", "da nang", "hội an", "hoi an",
        "sài gòn", "sai gon", "tp.hcm", "hcm", "đà lạt", "da lat", "tokyo", "kyoto", "osaka",
    }
    dest_norm = strip_accents(destination.lower())
    blocked_cities = {
        c for c in other_city_markers if strip_accents(c) not in dest_norm and dest_norm not in strip_accents(c)
    }

    candidates: list[tuple[float, PlacePhoto]] = []
    seen_urls: set[str] = set()

    # Check <img> tags in article body
    for m in re.finditer(r"<img\b([^>]+)>", article_html, re.IGNORECASE):
        attrs = m.group(1)
        src_m = re.search(
            r'(?:data-lazy-src|data-src|data-original|data-actualsrc|src)=["\']([^"\']+)["\']',
            attrs,
            re.IGNORECASE,
        )
        if not src_m:
            continue
        raw_src = html.unescape(src_m.group(1)).strip()
        if raw_src.startswith("//"):
            raw_src = "https:" + raw_src
        src = urljoin(base_url, raw_src)
        if src in seen_urls or not _is_good_image_url(src):
            continue

        # Skip explicitly tiny images
        w_m = re.search(r'\bwidth=["\']?(\d+)', attrs, re.IGNORECASE)
        h_m = re.search(r'\bheight=["\']?(\d+)', attrs, re.IGNORECASE)
        if w_m and int(w_m.group(1)) < 220:
            continue
        if h_m and int(h_m.group(1)) < 150:
            continue

        alt_m = re.search(r'\balt=["\']([^"\']*)["\']', attrs, re.IGNORECASE)
        alt = _clean_html(alt_m.group(1)) if alt_m else ""

        # Look slightly ahead for <figcaption> or WP caption
        tail = article_html[m.end() : m.end() + 360]
        cap_m = re.search(r"<figcaption[^>]*>(.*?)</figcaption>", tail, re.IGNORECASE | re.DOTALL)
        caption = _clean_html(cap_m.group(1)) if cap_m else alt

        # Skip promo/unrelated-city images
        cap_low = strip_accents(f"{caption} {src}".lower())
        if any(bc in cap_low for bc in blocked_cities if len(bc) >= 5):
            continue
        if any(promo in cap_low for promo in ("vinke", "vinwonders ticket", "ve vao cua", "voucher", "khuyen mai", "dat phong")):
            continue

        # Relevance score
        img_tokens = _extract_tokens(f"{caption} {unquote(src)}")
        overlap_place = len(place_tokens & img_tokens)
        overlap_dest = len(dest_tokens & img_tokens)
        score = 0.0
        if article_matches_place:
            score += 1.5
        if overlap_place > 0:
            score += 2.2 * min(overlap_place, 3)
        if overlap_dest > 0:
            score += 0.6
        if caption and len(caption) >= 10:
            score += 0.7
        if src.startswith("https://"):
            score += 0.4
        if "restaurantguru.com" in src or "vinwonders.com" in src or "discoverhongkong.com" in src:
            score += 0.8

        # Strictly require at least 1 distinctive venue-name token in image caption OR filename
        # (prevents sidebar "related articles" / "nearby attractions" from sneaking in!)
        if overlap_place == 0:
            continue

        seen_urls.add(src)
        kind = classify_photo_kind(caption, src, place.category)
        # Polish English RestaurantGuru captions into friendly Vietnamese
        pretty_cap = _prettify_caption(caption, clean_name, kind)
        candidates.append(
            (
                score,
                PlacePhoto(
                    url=src,
                    kind=kind,
                    caption=pretty_cap[:110],
                    source_name=source_name,
                    source_url=base_url,
                ),
            )
        )

    # Also consider og:image if the article strongly matches the venue and few body images were found
    if article_matches_place and len(candidates) < 2:
        og_m = re.search(
            r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
            page_html,
            re.IGNORECASE,
        )
        if og_m:
            og_url = urljoin(base_url, html.unescape(og_m.group(1)).strip())
            if og_url not in seen_urls and _is_good_image_url(og_url):
                kind = classify_photo_kind(page_title, og_url, place.category)
                candidates.append(
                    (
                        2.0,
                        PlacePhoto(
                            url=og_url,
                            kind=kind,
                            caption=f"Ảnh thực tế tại {clean_name}",
                            source_name=source_name,
                            source_url=base_url,
                        ),
                    )
                )

    candidates.sort(key=lambda item: item[0], reverse=True)
    return [photo for _, photo in candidates[:12]]


def _prettify_caption(raw: str, place_name: str, kind: PhotoKind) -> str:
    low = raw.lower().strip()
    if not raw or len(raw) < 4:
        defaults = {
            "space": f"Không gian thực tế tại {place_name}",
            "food": f"Món ăn & đồ uống tại {place_name}",
            "menu": f"Menu & bảng giá tại {place_name}",
            "checkin": f"Góc check-in nổi bật tại {place_name}",
        }
        return defaults[kind]
    if low.startswith("the interior of") or low.startswith("check out how") and "inside" in low:
        return f"Không gian bên trong {place_name}"
    if low.startswith("the exterior of") or low.startswith("check out how") and "outside" in low:
        return f"Mặt tiền & không gian bên ngoài {place_name}"
    if low.startswith("take a seat at"):
        return f"Góc ngồi thực tế tại {place_name}"
    if low.startswith("food at") or low.startswith("meals at"):
        return f"Đồ ăn thực tế tại {place_name}"
    if "exterior and beverage" in low:
        return f"Không gian & đồ uống tại {place_name}"
    if low.startswith("menu"):
        return f"Menu thực tế tại {place_name}"
    return raw


def _select_diverse_photos(photos: list[PlacePhoto], max_photos: int = 6) -> list[PlacePhoto]:
    """Keep a balanced mix across space, food, menu, and checkin without duplicate URLs."""
    deduped: list[PlacePhoto] = []
    seen: set[str] = set()
    for p in photos:
        if p.url not in seen:
            seen.add(p.url)
            deduped.append(p)

    by_kind: dict[PhotoKind, list[PlacePhoto]] = {"space": [], "food": [], "menu": [], "checkin": []}
    for p in deduped:
        by_kind[p.kind].append(p)

    chosen: list[PlacePhoto] = []
    # First take up to 1 from each available kind in priority order so every facet shows up!
    for kind in ("space", "food", "checkin", "menu"):
        if by_kind[kind] and len(chosen) < max_photos:
            chosen.append(by_kind[kind].pop(0))

    # Fill remaining slots round-robin
    while len(chosen) < max_photos:
        added = False
        for kind in ("checkin", "food", "space", "menu"):
            if by_kind[kind] and len(chosen) < max_photos:
                chosen.append(by_kind[kind].pop(0))
                added = True
        if not added:
            break
    return chosen


def _extract_photo_spots_from_text(text: str, place: PlaceCandidate) -> list[PhotoSpot]:
    """Extract photo-angle hints mentioned in review articles/snippets."""
    spots: list[PhotoSpot] = []
    sentences = re.split(r"[.!?\n]+", text)
    seen_titles: set[str] = set()
    patterns = [
        (r"nhà kính", "Góc nhà kính đón nắng", "Đứng chéo góc lấy khung kính và mảng xanh phía sau, chụp sáng sớm hoặc chiều dịu."),
        (r"vườn cúc|vườn hoa|cúc họa mi", "Góc vườn hoa ngoài trời", "Chụp góc hơi thấp từ lối đi vườn hoa để lấy trọn nền hoa và bầu trời."),
        (r"cầu thang|xoắn", "Góc cầu thang đặc trưng", "Chụp từ bậc dưới hướng lên hoặc từ chiếu nghỉ trên nhìn xuống để tạo chiều sâu."),
        (r"ban công|sân thượng|rooftop", "Góc ban công / sân thượng view thoáng", "Canh ánh sáng xiên cuối chiều, đứng chếch 45° hướng về khung cảnh phía sau."),
        (r"toa tàu|đường ray", "Góc toa tàu & kiến trúc cổ", "Chụp dọc theo thân toa tàu hoặc bên cửa sổ gỗ với tone màu ấm vintage."),
        (r"biển mây|săn mây|đồi thông", "Góc săn mây & rừng thông bình minh", "Chụp chếch hướng mặt trời mọc lúc 05:25–05:55 để bắt tia nắng xuyên qua lớp mây."),
        (r"hoàng hôn|sunset", "Góc săn hoàng hôn giờ vàng", "Đến trước mặt trời lặn 25 phút, khóa sáng nhẹ (-0.3 EV) để giữ màu trời cam tím."),
        (r"cửa sổ|khung kính", "Góc khung cửa kính ánh sáng tự nhiên", "Ngồi sát cửa kính hứng sáng xiên 45° và chụp chân dung 2x xóa phông nhẹ."),
    ]
    low = text.lower()
    for pat, title, tip in patterns:
        if re.search(pat, low) and title not in seen_titles:
            seen_titles.add(title)
            spots.append(
                PhotoSpot(
                    title=title,
                    angle_tip=tip,
                    best_light="07:30–09:30 sáng hoặc 16:00–17:30 nắng dịu",
                )
            )
            if len(spots) >= 2:
                break

    # Also mine any explicit "góc chụp" sentence if we still need spots
    if len(spots) < 2:
        for sent in sentences:
            s_clean = sent.strip()
            if 22 <= len(s_clean) <= 130 and any(k in s_clean.lower() for k in ("góc chụp", "góc sống ảo", "check-in")):
                title = f"Góc check-in tại {clean_place_search_name(place.name)}"
                if title not in seen_titles:
                    seen_titles.add(title)
                    spots.append(PhotoSpot(title=title, angle_tip=s_clean, best_light="Ánh sáng tự nhiên ban ngày"))
                    break
    return spots


def build_fallback_photo_spots(place: PlaceCandidate) -> list[PhotoSpot]:
    """Guarantee helpful, venue-tailored photo-spot guidance even when review blogs have minimal photo prose."""
    name = clean_place_search_name(place.name)
    vibe_text = " ".join(place.vibe_tags).lower()
    sig = place.signature_items[0] if place.signature_items else "món đặc trưng"

    if place.category == "cloud_hunting":
        return [
            PhotoSpot(
                title="Góc toàn cảnh biển mây & đường chân trời",
                angle_tip=f"Dùng góc rộng 0.5x–1x đứng chếch rìa đồi tại {name} để lấy trọn thung lũng mây bên dưới và bầu trời hồng.",
                best_light="05:15–06:00 bình minh vừa ló",
            ),
            PhotoSpot(
                title="Góc chụp ngược sáng bóng người đón nắng sớm",
                angle_tip="Quay lưng nhẹ về hướng mặt trời, hạ sáng (-0.5 EV) để nổi viền tóc và lớp sương mù mờ ảo.",
                best_light="05:45–06:25 khi tia nắng đầu tiên chiếu xiên",
            ),
        ]
    if place.category in {"coffee", "afternoon_cafe"}:
        first_spot = (
            PhotoSpot(
                title="Góc view ngoài trời / mặt tiền quán",
                angle_tip=f"Chọn bàn sát lan can hoặc khung cửa lớn tại {name}, chụp góc 1x để lấy cả ly nước và phông cảnh phía sau.",
                best_light="08:00–09:30 sáng hoặc 15:45–17:15 nắng xiên",
            )
            if not place.indoor or "view" in vibe_text
            else PhotoSpot(
                title="Góc quầy bar & ánh sáng cửa sổ",
                angle_tip=f"Ngồi gần cửa sổ hoặc quầy pha chế tại {name}, chụp chân dung 2x với nền gỗ/decor ấm áp.",
                best_light="08:30–10:30 hoặc 14:30–16:30",
            )
        )
        return [
            first_spot,
            PhotoSpot(
                title=f"Flatlay bàn đồ uống ({sig})",
                angle_tip="Đặt ly nước, bánh và một góc menu/kính mát chéo nhau trên bàn gỗ, chụp góc 45° hướng ánh sáng tự nhiên.",
                best_light="Ngay khi đồ uống vừa bưng ra (bọt kem/đá còn đẹp)",
            ),
        ]
    if place.category in {"breakfast", "lunch", "dinner"}:
        return [
            PhotoSpot(
                title=f"Cận cảnh bàn đồ ăn nóng hổi ({sig})",
                angle_tip=f"Chụp góc 45° hoặc từ trên xuống (top-down) ngay khi bưng món tại {name}, zoom nhẹ 2x cho đồ ăn nổi khối.",
                best_light="Ánh sáng tự nhiên gần cửa / đèn vàng ấm buổi tối",
            ),
            PhotoSpot(
                title="Góc bảng hiệu & không khí quán địa phương",
                angle_tip="Chụp nhanh khoảnh khắc bếp đang chế biến hoặc bảng hiệu quán làm ảnh mở đầu story food-tour.",
                best_light="Lúc mới tới quán (trước giờ cao điểm đông khách)",
            ),
        ]
    if place.category == "sunset":
        return [
            PhotoSpot(
                title="Góc toàn cảnh đường chân trời hoàng hôn",
                angle_tip=f"Chọn điểm thoáng cao tại {name}, đặt đường chân trời ở 1/3 dưới khung hình để bầu trời cam tím chiếm ưu thế.",
                best_light="17:00–17:50 (giờ vàng trước khi mặt trời lặn)",
            ),
            PhotoSpot(
                title="Góc bóng dáng silhouette & đèn thành phố lên",
                angle_tip="Ở thêm 15 phút sang 'blue hour' khi đèn phố vừa bật lên — nền trời xanh thẫm cực điện ảnh.",
                best_light="17:55–18:20 (blue hour)",
            ),
        ]
    return [
        PhotoSpot(
            title=f"Góc biểu tượng toàn cảnh {name}",
            angle_tip="Lùi xa 3–5 bước lấy trọn kiến trúc/khung cảnh đặc trưng, tránh cắt ngang đỉnh công trình.",
            best_light="08:00–10:00 hoặc 15:30–17:15 nắng xiên mềm",
        ),
        PhotoSpot(
            title="Góc candid bước đi tự nhiên",
            angle_tip="Đặt máy thấp nhẹ ngang eo, người mẫu bước đi tự nhiên dọc lối đi để khung hình có chiều sâu sống động.",
            best_light="Tránh nắng gắt 11:30–13:30",
        ),
    ]


async def _fetch_wikimedia_photos(
    place: PlaceCandidate,
    destination: str,
    settings: Settings,
) -> list[PlacePhoto]:
    """Fetch clean Creative Commons photos via Wikimedia Commons geosearch + Wikipedia pageimages."""
    photos: list[PlacePhoto] = []
    seen: set[str] = set()
    clean_name = clean_place_search_name(place.name)
    place_tokens = _extract_tokens(clean_name)
    headers = {"User-Agent": settings.pokotrip_user_agent}

    async with make_async_client(timeout=min(settings.http_timeout_seconds, 8.0), headers=headers) as client:
        # 1. Wikipedia (vi + en) pageimages for landmarks & well-known spots
        for lang in ("vi", "en"):
            try:
                resp = await client.get(
                    f"https://{lang}.wikipedia.org/w/api.php",
                    params={
                        "action": "query",
                        "format": "json",
                        "generator": "search",
                        "gsrsearch": f"{clean_name} {destination}",
                        "gsrlimit": 2,
                        "prop": "pageimages",
                        "piprop": "thumbnail",
                        "pithumbsize": 900,
                    },
                )
                if resp.status_code != 200:
                    continue
                pages = (resp.json().get("query") or {}).get("pages", {})
                for p in pages.values():
                    title = str(p.get("title") or "")
                    thumb = (p.get("thumbnail") or {}).get("source", "")
                    if not thumb or thumb in seen or not _is_good_image_url(thumb):
                        continue
                    # Must meaningfully match place name (avoid generic city skyline when searching a specific cafe)
                    title_tokens = _extract_tokens(title)
                    if not (place_tokens & title_tokens):
                        continue
                    seen.add(thumb)
                    photos.append(
                        PlacePhoto(
                            url=thumb,
                            kind=classify_photo_kind(title, thumb, place.category),
                            caption=f"Ảnh thực tế {title}",
                            source_name="Wikipedia",
                            source_url=f"https://{lang}.wikipedia.org/wiki/{title.replace(' ', '_')}",
                        )
                    )
            except Exception:
                continue

        # 2. Wikimedia Commons coordinate geosearch (strictly for outdoor landmarks/attractions/viewpoints)
        if place.category in {"activity", "sunset", "cloud_hunting", "nightlife"} and len(photos) < 3:
            try:
                resp = await client.get(
                    "https://commons.wikimedia.org/w/api.php",
                    params={
                        "action": "query",
                        "format": "json",
                        "generator": "geosearch",
                        "ggscoord": f"{place.lat}|{place.lon}",
                        "ggsradius": 350,
                        "ggsnamespace": 6,
                        "ggslimit": 6,
                        "prop": "imageinfo",
                        "iiprop": "url|size|mime",
                        "iiurlwidth": 900,
                    },
                )
                if resp.status_code == 200:
                    pages = (resp.json().get("query") or {}).get("pages", {})
                    for p in pages.values():
                        title = str(p.get("title") or "").removeprefix("File:")
                        ii = (p.get("imageinfo") or [{}])[0]
                        mime = str(ii.get("mime") or "")
                        thumb = str(ii.get("thumburl") or ii.get("url") or "")
                        if not thumb or thumb in seen or not mime.startswith("image/"):
                            continue
                        if any(skip in title.lower() for skip in ("map", "logo", "flag", "seal", "plan", ".svg", "coat of arms")):
                            continue
                        # Check relevance or very close outdoor landmark
                        title_tokens = _extract_tokens(title)
                        if place_tokens and not (place_tokens & title_tokens) and len(photos) >= 1:
                            continue
                        seen.add(thumb)
                        clean_cap = re.sub(r"\.[a-zA-Z0-9]+$", "", title).replace("_", " ")
                        photos.append(
                            PlacePhoto(
                                url=thumb,
                                kind=classify_photo_kind(clean_cap, thumb, place.category),
                                caption=clean_cap[:95],
                                source_name="Wikimedia Commons",
                                source_url=f"https://commons.wikimedia.org/wiki/File:{title.replace(' ', '_')}",
                            )
                        )
            except Exception:
                pass

    return photos


async def _search_organic_review_links(
    client,
    query: str,
    rating: float | None,
) -> tuple[list[str], list[ReviewHighlight], list[str]]:
    """Search organic review articles via Yahoo Search first, falling back to DuckDuckGo HTML."""
    ranked_articles: list[tuple[int, str]] = []
    reviews: list[ReviewHighlight] = []
    text_chunks: list[str] = []
    seen_urls: set[str] = set()

    def _register(url: str, title: str, snippet: str) -> None:
        if not url or not url.startswith("http") or url in seen_urls:
            return
        low_url = url.lower()
        if "ad_domain=" in low_url or "/y.js" in low_url or "bing.com/aclick" in low_url:
            return
        seen_urls.add(url)
        if snippet and len(snippet) >= 35 and len(reviews) < 2:
            reviews.append(
                ReviewHighlight(
                    author=_friendly_source_name(url),
                    source="review_web",
                    rating=rating,
                    text=_trim_sentence(snippet, 195),
                    url=url,
                )
            )
            text_chunks.append(f"{title}. {snippet}")
        if any(skip in low_url for skip in SKIP_ARTICLE_DOMAINS):
            return
        priority = 0 if any(pref in low_url for pref in PREFERRED_REVIEW_DOMAINS) else 1
        ranked_articles.append((priority, url))

    # Provider 1: Yahoo organic search (very reliable, clean redirect RU= links + snippets)
    try:
        r = await client.get("https://search.yahoo.com/search", params={"p": query})
        if r.status_code == 200 and len(r.text) > 10000:
            body = r.text
            # Match each organic result block (`div class="dd algo ..."`)
            blocks = re.split(r'<div[^>]+class="[^"]*\bdd\s+algo\b[^"]*"', body, flags=re.IGNORECASE)[1:]
            for blk in blocks[:10]:
                ru_m = re.search(r'RU=(https?%3a%2f%2f[^/"]+)', blk, re.IGNORECASE)
                if not ru_m:
                    href_m = re.search(r'<a[^>]+href="(https?://[^"]+)"', blk, re.IGNORECASE)
                    url = html.unescape(href_m.group(1)) if href_m else ""
                else:
                    url = unquote(ru_m.group(1))
                title_m = re.search(r"<h3[^>]*>(.*?)</h3>", blk, re.IGNORECASE | re.DOTALL)
                title = _clean_html(title_m.group(1)) if title_m else ""
                snip_m = re.search(r'<div[^>]+class="[^"]*compText[^"]*"[^>]*>(.*?)</div>', blk, re.IGNORECASE | re.DOTALL)
                snippet = _clean_html(snip_m.group(1)) if snip_m else ""
                _register(url, title, snippet)
    except Exception:
        pass

    # Provider 2: DuckDuckGo HTML fallback when Yahoo returns few articles
    if len(ranked_articles) < 2:
        try:
            resp = await client.post("https://html.duckduckgo.com/html/", data={"q": query})
            if resp.status_code == 200:
                body = resp.text
                links = list(LINK_RE.finditer(body))
                snippets = list(SNIPPET_RE.finditer(body))
                for idx, match in enumerate(links[:10]):
                    url = _unwrap_ddg_url(match.group("href"))
                    title = _clean_html(match.group("title"))
                    snippet = ""
                    if idx < len(snippets):
                        snippet = _clean_html(
                            snippets[idx].group("snippet") or snippets[idx].group("snippet2") or ""
                        )
                    _register(url, title, snippet)
        except Exception:
            pass

    ranked_articles.sort(key=lambda item: item[0])
    return [u for _, u in ranked_articles[:3]], reviews, text_chunks


async def scout_place_media(
    place: PlaceCandidate,
    destination: str,
    settings: Settings,
    max_photos: int = 6,
) -> tuple[list[PlacePhoto], list[PhotoSpot], list[ReviewHighlight]]:
    """Zero-key media & review scout for a single verified venue."""
    clean_name = clean_place_search_name(place.name)
    search_city = _search_city_term(destination)
    is_food_or_cafe = place.category in {"breakfast", "coffee", "lunch", "afternoon_cafe", "dinner", "nightlife"}
    if any(ord(ch) > 127 for ch in destination) and search_city == destination.strip():
        query = (
            f"{clean_name} {search_city} review menu"
            if is_food_or_cafe
            else f"{clean_name} {search_city} review góc chụp ảnh"
        )
    else:
        query = (
            f"{clean_name} {search_city} review menu photos"
            if is_food_or_cafe
            else f"{clean_name} {search_city} photo spot review"
        )

    photos: list[PlacePhoto] = []
    reviews: list[ReviewHighlight] = []
    collected_text_chunks: list[str] = []

    async with make_async_client(timeout=min(settings.http_timeout_seconds, 9.0), headers=BROWSER_HEADERS) as client:
        # Step 1: Organic review & menu search (Yahoo + DDG HTML fallback)
        article_urls, reviews, text_chunks = await _search_organic_review_links(client, query, place.rating)
        collected_text_chunks.extend(text_chunks)

        # Step 2: Fetch top organic review articles concurrently for real venue/food/menu/check-in photos
        async def _fetch_one(article_url: str) -> list[PlacePhoto]:
            try:
                r = await client.get(article_url, timeout=6.5)
                if r.status_code != 200 or "text/html" not in (r.headers.get("content-type") or "").lower():
                    return []
                html_text = r.text
                collected_text_chunks.append(html_text[:8000])
                return _extract_article_photos(html_text, str(r.url), place, destination)
            except Exception:
                return []

        if article_urls:
            article_results = await asyncio.gather(*(_fetch_one(u) for u in article_urls))
            for batch in article_results:
                photos.extend(batch)

        # Also check the venue's own website (often present on OSM places) for og:image / gallery photos
        if place.website and place.website.startswith(("http://", "https://")) and len(photos) < 4:
            photos.extend(await _fetch_one(place.website))

    # Step 3: Complement with Wikimedia Commons / Wikipedia photos (especially great for landmarks or when blog photos are sparse)
    if len(photos) < 3 or place.category in {"activity", "sunset", "cloud_hunting"}:
        wiki_photos = await _fetch_wikimedia_photos(place, destination, settings)
        # Prefer Wikimedia first for classic landmarks/stations/viewpoints if blog had noisy matches
        if place.category in {"activity", "sunset", "cloud_hunting"} and wiki_photos:
            photos = wiki_photos + photos
        else:
            photos.extend(wiki_photos)

    final_photos = _select_diverse_photos(photos, max_photos=max_photos)
    extracted_spots = _extract_photo_spots_from_text(" ".join(collected_text_chunks), place)
    final_spots = extracted_spots if len(extracted_spots) >= 2 else (extracted_spots + build_fallback_photo_spots(place))[:3]

    return final_photos, final_spots, reviews
