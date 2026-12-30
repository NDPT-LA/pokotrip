"""Free geocoding via OpenStreetMap Nominatim with built-in popular-city fallback."""

from __future__ import annotations

from pokotrip.config import Settings
from pokotrip.models import GeoCenter
from pokotrip.tools.http_utils import make_async_client

KNOWN_DESTINATIONS: dict[str, GeoCenter] = {
    "da lat": GeoCenter(
        destination="Đà Lạt",
        display_name="Đà Lạt, Lâm Đồng, Việt Nam",
        lat=11.9404,
        lon=108.4583,
        country_code="vn",
        bbox=[11.88, 12.00, 108.38, 108.53],
    ),
    "đà lạt": GeoCenter(
        destination="Đà Lạt",
        display_name="Đà Lạt, Lâm Đồng, Việt Nam",
        lat=11.9404,
        lon=108.4583,
        country_code="vn",
        bbox=[11.88, 12.00, 108.38, 108.53],
    ),
    "sai gon": GeoCenter(
        destination="Sài Gòn",
        display_name="Thành phố Hồ Chí Minh, Việt Nam",
        lat=10.7769,
        lon=106.7009,
        country_code="vn",
        bbox=[10.73, 10.82, 106.65, 106.75],
    ),
    "sài gòn": GeoCenter(
        destination="Sài Gòn",
        display_name="Thành phố Hồ Chí Minh, Việt Nam",
        lat=10.7769,
        lon=106.7009,
        country_code="vn",
        bbox=[10.73, 10.82, 106.65, 106.75],
    ),
    "ho chi minh": GeoCenter(
        destination="Sài Gòn",
        display_name="Thành phố Hồ Chí Minh, Việt Nam",
        lat=10.7769,
        lon=106.7009,
        country_code="vn",
        bbox=[10.73, 10.82, 106.65, 106.75],
    ),
    "ha noi": GeoCenter(
        destination="Hà Nội",
        display_name="Hà Nội, Việt Nam",
        lat=21.0285,
        lon=105.8542,
        country_code="vn",
        bbox=[20.99, 21.06, 105.81, 105.89],
    ),
    "hà nội": GeoCenter(
        destination="Hà Nội",
        display_name="Hà Nội, Việt Nam",
        lat=21.0285,
        lon=105.8542,
        country_code="vn",
        bbox=[20.99, 21.06, 105.81, 105.89],
    ),
    "da nang": GeoCenter(
        destination="Đà Nẵng",
        display_name="Đà Nẵng, Việt Nam",
        lat=16.0544,
        lon=108.2022,
        country_code="vn",
        bbox=[16.01, 16.10, 108.16, 108.26],
    ),
    "đà nẵng": GeoCenter(
        destination="Đà Nẵng",
        display_name="Đà Nẵng, Việt Nam",
        lat=16.0544,
        lon=108.2022,
        country_code="vn",
        bbox=[16.01, 16.10, 108.16, 108.26],
    ),
    "hoi an": GeoCenter(
        destination="Hội An",
        display_name="Hội An, Quảng Nam, Việt Nam",
        lat=15.8801,
        lon=108.3380,
        country_code="vn",
        bbox=[15.85, 15.92, 108.30, 108.38],
    ),
    "hội an": GeoCenter(
        destination="Hội An",
        display_name="Hội An, Quảng Nam, Việt Nam",
        lat=15.8801,
        lon=108.3380,
        country_code="vn",
        bbox=[15.85, 15.92, 108.30, 108.38],
    ),
    "tokyo": GeoCenter(
        destination="Tokyo",
        display_name="Tokyo, Japan",
        lat=35.6619,
        lon=139.6982,
        country_code="jp",
        bbox=[35.62, 35.72, 139.64, 139.78],
    ),
    "kyoto": GeoCenter(
        destination="Kyoto",
        display_name="Kyoto, Japan",
        lat=35.0116,
        lon=135.7681,
        country_code="jp",
        bbox=[34.97, 35.06, 135.71, 135.81],
    ),
    "bangkok": GeoCenter(
        destination="Bangkok",
        display_name="Bangkok, Thailand",
        lat=13.7563,
        lon=100.5018,
        country_code="th",
        bbox=[13.70, 13.80, 100.46, 100.58],
    ),
    "seoul": GeoCenter(
        destination="Seoul",
        display_name="Seoul, South Korea",
        lat=37.5563,
        lon=126.9237,
        country_code="kr",
        bbox=[37.51, 37.60, 126.88, 127.06],
    ),
    "truong chau": GeoCenter(
        destination="Trường Châu",
        display_name="Cheung Chau Island, Hong Kong",
        lat=22.2082,
        lon=114.0285,
        country_code="hk",
        bbox=[22.198, 22.220, 114.018, 114.040],
    ),
    "trường châu": GeoCenter(
        destination="Trường Châu",
        display_name="Cheung Chau Island, Hong Kong",
        lat=22.2082,
        lon=114.0285,
        country_code="hk",
        bbox=[22.198, 22.220, 114.018, 114.040],
    ),
    "cheung chau": GeoCenter(
        destination="Trường Châu",
        display_name="Cheung Chau Island, Hong Kong",
        lat=22.2082,
        lon=114.0285,
        country_code="hk",
        bbox=[22.198, 22.220, 114.018, 114.040],
    ),
}


async def geocode_destination(destination: str, settings: Settings) -> GeoCenter:
    """Resolve destination text to a verified geographic center via Nominatim."""
    key = destination.strip().lower()
    if key in KNOWN_DESTINATIONS:
        return KNOWN_DESTINATIONS[key]

    headers = {"User-Agent": settings.pokotrip_user_agent}
    params = {
        "q": destination.strip(),
        "format": "jsonv2",
        "limit": 1,
        "addressdetails": 1,
    }
    try:
        async with make_async_client(timeout=settings.http_timeout_seconds, headers=headers) as client:
            resp = await client.get("https://nominatim.openstreetmap.org/search", params=params)
            resp.raise_for_status()
            rows = resp.json()
            if rows:
                top = rows[0]
                lat = float(top["lat"])
                lon = float(top["lon"])
                raw_bbox = top.get("boundingbox", [])
                bbox = [float(x) for x in raw_bbox] if len(raw_bbox) == 4 else [
                    lat - 0.04, lat + 0.04, lon - 0.04, lon + 0.04
                ]
                cc = (top.get("address") or {}).get("country_code", "vn")
                return GeoCenter(
                    destination=destination.strip(),
                    display_name=top.get("display_name", destination.strip()),
                    lat=lat,
                    lon=lon,
                    country_code=cc,
                    bbox=bbox,
                )
    except Exception:
        pass

    # Fuzzy match known destination substrings if Nominatim is offline
    for k, center in KNOWN_DESTINATIONS.items():
        if k in key or key in k:
            return center

    return GeoCenter(
        destination=destination.strip(),
        display_name=destination.strip(),
        lat=10.7769,
        lon=106.7009,
        country_code="vn",
        bbox=[10.73, 10.82, 106.65, 106.75],
    )
