"""Free routing via OSRM public router with Haversine fallback and Google Maps links."""

from __future__ import annotations

import math
from urllib.parse import urlencode

from pokotrip.config import Settings
from pokotrip.models import PlaceCandidate, RouteLeg, TravelMode
from pokotrip.tools.http_utils import make_async_client


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    )
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def build_google_maps_directions_url(
    origin: PlaceCandidate,
    dest: PlaceCandidate,
    mode: TravelMode,
) -> str:
    gmode = (
        "walking"
        if mode == "walk"
        else "transit"
        if mode == "transit"
        else "two-wheeler"
        if mode == "scooter"
        else "driving"
    )
    params = urlencode(
        {
            "api": "1",
            "origin": f"{origin.lat:.6f},{origin.lon:.6f}",
            "destination": f"{dest.lat:.6f},{dest.lon:.6f}",
            "travelmode": gmode,
        }
    )
    return f"https://www.google.com/maps/dir/?{params}"


def _recommend_mode(distance_km: float, preferred: TravelMode) -> TravelMode:
    if distance_km <= 0.75:
        return "walk"
    if preferred == "auto":
        return "scooter"
    return preferred


def _make_route_tip(distance_km: float, duration_min: int, mode: TravelMode) -> str:
    if mode == "walk":
        return f"Đi bộ thư thả tầm {duration_min} phút ({distance_km:.1f} km), tiện ghé chụp ảnh dọc đường."
    if mode == "transit":
        return f"Đi tàu điện/bus tầm {duration_min} phút ({distance_km:.1f} km), vừa nhanh vừa đỡ kẹt xe."
    if mode == "car":
        return f"Lái ô tô tầm {duration_min} phút ({distance_km:.1f} km), nhớ kiểm tra chỗ đậu gần quán."
    if mode == "scooter":
        if distance_km > 4.0:
            return f"Chạy xe máy khoảng {duration_min} phút ({distance_km:.1f} km), nhớ mang áo khoác nhẹ."
        return f"Lượn xe máy {duration_min} phút ({distance_km:.1f} km), dễ tìm chỗ gửi xe gần quán."
    return f"Đặt Grab/Taxi tầm {duration_min} phút ({distance_km:.1f} km) cho đỡ nắng và tiết kiệm sức."


async def compute_route_leg(
    origin: PlaceCandidate,
    dest: PlaceCandidate,
    preferred_mode: TravelMode,
    settings: Settings,
    use_live_osrm: bool = True,
) -> RouteLeg:
    """Compute real distance, duration, and polyline via OSRM with instant Haversine fallback."""
    straight_km = haversine_km(origin.lat, origin.lon, dest.lat, dest.lon)
    mode = _recommend_mode(straight_km, preferred_mode)
    directions_url = build_google_maps_directions_url(origin, dest, mode)

    if use_live_osrm and straight_km > 0.05:
        profile = "foot" if mode == "walk" else "driving"
        url = (
            f"https://router.project-osrm.org/route/v1/{profile}/"
            f"{origin.lon:.6f},{origin.lat:.6f};{dest.lon:.6f},{dest.lat:.6f}"
            "?overview=simplified&geometries=geojson"
        )
        try:
            async with make_async_client(
                timeout=min(settings.http_timeout_seconds, 6.0),
                headers={"User-Agent": settings.pokotrip_user_agent},
            ) as client:
                resp = await client.get(url)
                resp.raise_for_status()
                data = resp.json()
                routes = data.get("routes") or []
                if routes:
                    route = routes[0]
                    dist_km = round(float(route["distance"]) / 1000.0, 2)
                    # OSRM driving speeds in SE Asia city traffic are slightly optimistic; adjust gently
                    raw_min = float(route["duration"]) / 60.0
                    adj_min = max(2, int(round(raw_min * (1.15 if mode != "walk" else 1.0))))
                    coords = route.get("geometry", {}).get("coordinates", [])
                    polyline = [[round(c[1], 6), round(c[0], 6)] for c in coords[:40]]
                    final_mode = _recommend_mode(dist_km, preferred_mode)
                    return RouteLeg(
                        from_place_id=origin.place_id,
                        to_place_id=dest.place_id,
                        from_name=origin.name,
                        to_name=dest.name,
                        distance_km=dist_km,
                        duration_min=adj_min,
                        mode=final_mode,
                        tip=_make_route_tip(dist_km, adj_min, final_mode),
                        directions_url=build_google_maps_directions_url(origin, dest, final_mode),
                        polyline=polyline,
                        source="osrm",
                    )
        except Exception:
            pass

    # Haversine realistic city-road multiplier (~1.32x)
    road_km = round(max(0.15, straight_km * 1.32), 2)
    speed_kmh = 4.5 if mode == "walk" else 22.0 if mode == "scooter" else 25.0
    duration_min = max(2, int(round((road_km / speed_kmh) * 60)))
    return RouteLeg(
        from_place_id=origin.place_id,
        to_place_id=dest.place_id,
        from_name=origin.name,
        to_name=dest.name,
        distance_km=road_km,
        duration_min=duration_min,
        mode=mode,
        tip=_make_route_tip(road_km, duration_min, mode),
        directions_url=directions_url,
        polyline=[[origin.lat, origin.lon], [dest.lat, dest.lon]],
        source="haversine",
    )
