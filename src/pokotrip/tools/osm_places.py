"""Free real-place discovery via OpenStreetMap Overpass API + optional Google Places API."""

from __future__ import annotations

import hashlib
import httpx

from pokotrip.config import Settings
from pokotrip.models import GeoCenter, PlaceCandidate, SlotCategory, StayOption, StayStyle
from pokotrip.tools.http_utils import make_async_client

OVERPASS_ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]


def _make_id(prefix: str, raw: str) -> str:
    digest = hashlib.sha1(raw.encode("utf-8")).hexdigest()[:10]
    return f"{prefix}_{digest}"


def _classify_osm_tags(tags: dict[str, str]) -> SlotCategory:
    amenity = tags.get("amenity", "").lower()
    tourism = tags.get("tourism", "").lower()
    leisure = tags.get("leisure", "").lower()
    shop = tags.get("shop", "").lower()
    cuisine = tags.get("cuisine", "").lower()
    name_low = tags.get("name", "").lower()

    if amenity == "cafe" or shop == "coffee" or "coffee" in name_low or "cà phê" in name_low or "cafe" in name_low:
        if any(k in name_low for k in ("roastery", "bakery", "tea", "matcha", "trà", "chill", "garden")):
            return "afternoon_cafe"
        return "coffee"

    if shop in {"bakery", "pastry"} or any(
        k in name_low for k in ("phở", "pho", "bánh mì", "banh mi", "bánh căn", "bánh cuốn", "hủ tiếu", "bún", "bakery", "brunch", "xôi")
    ):
        return "breakfast"

    if amenity in {"bar", "pub", "nightclub", "biergarten"} or any(
        k in name_low for k in ("bar", "pub", "lounge", "night market", "chợ đêm", "izakaya", "rooftop")
    ):
        return "nightlife"

    if tourism in {"viewpoint"} or any(
        k in name_low for k in ("đồi", "hill", "sunset", "hoàng hôn", "lake", "hồ", "view", "tower", "bridge", "cầu")
    ):
        return "sunset"

    if tourism in {"attraction", "museum", "gallery", "artwork", "theme_park"} or leisure in {"park", "garden"}:
        return "activity"

    if amenity in {"restaurant", "fast_food", "food_court"}:
        if any(k in cuisine or k in name_low for k in ("bbq", "nướng", "lẩu", "hotpot", "grill", "ramen", "izakaya", "bistro", "steak")):
            return "dinner"
        return "lunch"

    return "activity"


def _infer_vibes(tags: dict[str, str], category: SlotCategory) -> list[str]:
    vibes: list[str] = []
    cuisine = tags.get("cuisine", "")
    if cuisine:
        vibes.extend([c.strip().replace("_", " ") for c in cuisine.split(";")[:2] if c.strip()])
    if tags.get("outdoor_seating") == "yes":
        vibes.append("ngồi ngoài trời")
    if tags.get("internet_access") in {"wlan", "yes"}:
        vibes.append("có wifi")
    defaults = {
        "breakfast": ["ăn sáng địa phương", "ấm bụng"],
        "coffee": ["cafe chill", "sống ảo"],
        "afternoon_cafe": ["trà chiều", "góc đẹp"],
        "activity": ["check-in", "khám phá"],
        "lunch": ["quán ngon", "đặc sản"],
        "sunset": ["ngắm hoàng hôn", "view thoáng"],
        "dinner": ["ăn tối ấm cúng", "tụ tập"],
        "nightlife": ["chill tối", "nhộn nhịp"],
    }
    for d in defaults.get(category, []):
        if d not in vibes:
            vibes.append(d)
    return vibes[:4]


def _format_address(tags: dict[str, str], fallback_city: str) -> str:
    parts = [
        tags.get("addr:housenumber", ""),
        tags.get("addr:street", ""),
        tags.get("addr:suburb", "") or tags.get("addr:quarter", ""),
        tags.get("addr:city", "") or fallback_city,
    ]
    cleaned = ", ".join([p.strip() for p in parts if p.strip()])
    return cleaned or fallback_city


async def fetch_osm_places(
    center: GeoCenter,
    settings: Settings,
    radius_m: int = 3800,
    limit: int = 80,
) -> list[PlaceCandidate]:
    """Query Overpass API for real cafes, restaurants, bakeries, viewpoints, and attractions."""
    query = f"""
    [out:json][timeout:14];
    (
      node["amenity"~"^(cafe|restaurant|fast_food|bar|pub)$"]["name"](around:{radius_m},{center.lat},{center.lon});
      node["shop"~"^(bakery|coffee|pastry)$"]["name"](around:{radius_m},{center.lat},{center.lon});
      node["tourism"~"^(attraction|museum|viewpoint|gallery)$"]["name"](around:{radius_m},{center.lat},{center.lon});
      node["leisure"~"^(park|garden)$"]["name"](around:{radius_m},{center.lat},{center.lon});
    );
    out center {limit};
    """
    headers = {"User-Agent": settings.pokotrip_user_agent}
    elements: list[dict] = []

    async with make_async_client(timeout=settings.http_timeout_seconds, headers=headers) as client:
        for endpoint in OVERPASS_ENDPOINTS:
            try:
                resp = await client.post(endpoint, data={"data": query})
                resp.raise_for_status()
                payload = resp.json()
                elements = payload.get("elements", [])
                if elements:
                    break
            except Exception:
                continue

    places: list[PlaceCandidate] = []
    seen_names: set[str] = set()

    for el in elements:
        tags: dict[str, str] = el.get("tags") or {}
        name = tags.get("name", "").strip()
        if not name or len(name) < 2:
            continue
        norm_name = name.lower()
        if norm_name in seen_names:
            continue
        seen_names.add(norm_name)

        lat = el.get("lat") or (el.get("center") or {}).get("lat")
        lon = el.get("lon") or (el.get("center") or {}).get("lon")
        if lat is None or lon is None:
            continue

        category = _classify_osm_tags(tags)
        osm_id = f"osm_{el.get('type', 'n')}_{el.get('id', '')}"
        indoor = tags.get("tourism") != "viewpoint" and tags.get("leisure") not in {"park", "garden"}
        maps_q = httpx.QueryParams({"api": "1", "query": f"{name} {center.destination}"})
        places.append(
            PlaceCandidate(
                place_id=_make_id("osm", osm_id),
                name=name,
                category=category,
                lat=float(lat),
                lon=float(lon),
                address=_format_address(tags, center.destination),
                opening_hours=tags.get("opening_hours", ""),
                website=tags.get("website", "") or tags.get("contact:website", ""),
                vibe_tags=_infer_vibes(tags, category),
                source="osm",
                trust_tier="verified_map",
                maps_url=f"https://www.google.com/maps/search/?{maps_q}",
                indoor=indoor,
                price_level="$" if category in {"breakfast", "activity", "sunset"} else "$$",
                estimated_cost_vnd=(
                    "0đ–50k"
                    if category in {"activity", "sunset"}
                    else "40k–90k"
                    if category in {"breakfast", "coffee", "afternoon_cafe"}
                    else "90k–220k"
                ),
            )
        )

    return places


async def fetch_google_places_optional(
    center: GeoCenter,
    settings: Settings,
    text_queries: list[str] | None = None,
) -> list[PlaceCandidate]:
    """Optional Google Places API (New) enrichment if GOOGLE_MAPS_API_KEY is configured."""
    api_key = settings.google_maps_api_key.strip()
    if not api_key:
        return []

    queries = text_queries or [
        f"quán ăn sáng ngon {center.destination}",
        f"quán cafe đẹp nổi tiếng {center.destination}",
        f"quán ăn ngon đánh giá cao {center.destination}",
        f"địa điểm check-in hot {center.destination}",
    ]
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": (
            "places.id,places.displayName,places.formattedAddress,places.location,"
            "places.rating,places.userRatingCount,places.googleMapsUri,places.primaryType"
        ),
    }

    results: list[PlaceCandidate] = []
    seen_ids: set[str] = set()

    async with make_async_client(timeout=settings.http_timeout_seconds) as client:
        for q in queries:
            try:
                body = {
                    "textQuery": q,
                    "locationBias": {
                        "circle": {
                            "center": {"latitude": center.lat, "longitude": center.lon},
                            "radius": 5000.0,
                        }
                    },
                    "maxResultCount": 8,
                }
                resp = await client.post(
                    "https://places.googleapis.com/v1/places:searchText",
                    headers=headers,
                    json=body,
                )
                resp.raise_for_status()
                for item in resp.json().get("places", []):
                    gid = item.get("id", "")
                    if not gid or gid in seen_ids:
                        continue
                    seen_ids.add(gid)
                    loc = item.get("location") or {}
                    name = (item.get("displayName") or {}).get("text", "")
                    if not name or "latitude" not in loc:
                        continue
                    ptype = item.get("primaryType", "")
                    cat: SlotCategory = (
                        "coffee"
                        if "cafe" in ptype or "coffee" in ptype
                        else "breakfast"
                        if "bakery" in ptype or "breakfast" in ptype
                        else "nightlife"
                        if "bar" in ptype or "night" in ptype
                        else "activity"
                        if any(t in ptype for t in ("park", "museum", "tourist"))
                        else "lunch"
                    )
                    results.append(
                        PlaceCandidate(
                            place_id=_make_id("gmap", gid),
                            name=name,
                            category=cat,
                            lat=float(loc["latitude"]),
                            lon=float(loc["longitude"]),
                            address=item.get("formattedAddress", center.destination),
                            rating=item.get("rating"),
                            review_count=item.get("userRatingCount"),
                            source="google_places",
                            trust_tier="verified_map",
                            maps_url=item.get("googleMapsUri", ""),
                            vibe_tags=["top Google Maps", ptype.replace("_", " ")] if ptype else ["top Google Maps"],
                        )
                    )
            except Exception:
                continue

    return results


async def fetch_osm_stays(
    center: GeoCenter,
    settings: Settings,
    preferred_style: StayStyle = "homestay",
    radius_m: int = 3200,
) -> list[StayOption]:
    """Fetch real hotels/homestays/hostels near the destination center from OpenStreetMap."""
    query = f"""
    [out:json][timeout:10];
    (
      node["tourism"~"^(hotel|guest_house|hostel|motel|chalet)$"]["name"](around:{radius_m},{center.lat},{center.lon});
    );
    out 12;
    """
    headers = {"User-Agent": settings.pokotrip_user_agent}
    elements: list[dict] = []
    async with make_async_client(timeout=min(settings.http_timeout_seconds, 8.0), headers=headers) as client:
        for endpoint in OVERPASS_ENDPOINTS:
            try:
                resp = await client.post(endpoint, data={"data": query})
                resp.raise_for_status()
                elements = resp.json().get("elements", [])
                if elements:
                    break
            except Exception:
                continue

    stays: list[StayOption] = []
    seen: set[str] = set()
    for el in elements:
        tags = el.get("tags") or {}
        name = tags.get("name", "").strip()
        if not name or name.lower() in seen:
            continue
        seen.add(name.lower())
        tourism = tags.get("tourism", "hotel")
        style: StayStyle = (
            "budget"
            if tourism == "hostel"
            else "homestay"
            if tourism in {"guest_house", "chalet"}
            else "hotel"
        )
        addr = _format_address(tags, center.destination)
        maps_q = httpx.QueryParams({"api": "1", "query": f"{name} {center.destination}"})
        stays.append(
            StayOption(
                name=name,
                area=addr,
                style=style,
                price_per_night_vnd="",
                why_fit=f"Chỗ ở thực tế ngay khu vực {addr}, thuận tiện di chuyển dọc tuyến lịch trình.",
                maps_url=f"https://www.google.com/maps/search/?{maps_q}",
            )
        )

    stays.sort(key=lambda s: 0 if s.style == preferred_style else 1)
    return stays[:4]
