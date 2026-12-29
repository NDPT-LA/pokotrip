"""Standalone MCP server exposing PokoTrip's travel discovery & routing tools.

Run via: `uv run pokotrip mcp` or `uv run python -m pokotrip.mcp_server`
"""

from __future__ import annotations

import json
from mcp.server.fastmcp import FastMCP

from pokotrip.config import get_settings
from pokotrip.models import PlaceCandidate, TravelMode
from pokotrip.tools.geocoding import geocode_destination
from pokotrip.tools.osm_places import fetch_google_places_optional, fetch_osm_places
from pokotrip.tools.routing import compute_route_leg
from pokotrip.tools.social_trends import scout_social_trends

mcp = FastMCP("pokotrip-tools")


@mcp.tool()
async def geocode_city(destination: str) -> str:
    """Resolve a travel destination name into verified lat/lon coordinates and bounding box."""
    center = await geocode_destination(destination, get_settings())
    return center.model_dump_json(indent=2)


@mcp.tool()
async def fetch_map_places(destination: str, radius_m: int = 3500, limit: int = 50) -> str:
    """Fetch real cafes, restaurants, bakeries, viewpoints, and attractions from OSM (+ Google Places if key is set)."""
    settings = get_settings()
    center = await geocode_destination(destination, settings)
    osm = await fetch_osm_places(center, settings, radius_m=radius_m, limit=limit)
    gmap = await fetch_google_places_optional(center, settings)
    combined = gmap + osm
    return json.dumps([p.model_dump() for p in combined], ensure_ascii=False, indent=2)


@mcp.tool()
async def scout_tiktok_and_social_trends(destination: str, vibes: list[str] | None = None) -> str:
    """Scout public TikTok, Threads, Instagram, and Google Maps buzz signals for a destination."""
    signals = await scout_social_trends(destination, vibes or ["hot_tiktok", "cozy_cafe"], get_settings())
    return json.dumps([s.model_dump() for s in signals], ensure_ascii=False, indent=2)


@mcp.tool()
async def calculate_route_between_places(
    origin_name: str,
    origin_lat: float,
    origin_lon: float,
    dest_name: str,
    dest_lat: float,
    dest_lon: float,
    mode: TravelMode = "scooter",
) -> str:
    """Calculate real distance, travel duration, transport tip, and Google Maps directions URL via OSRM."""
    origin = PlaceCandidate(
        place_id="origin",
        name=origin_name,
        category="activity",
        lat=origin_lat,
        lon=origin_lon,
    )
    dest = PlaceCandidate(
        place_id="dest",
        name=dest_name,
        category="activity",
        lat=dest_lat,
        lon=dest_lon,
    )
    leg = await compute_route_leg(origin, dest, mode, get_settings())
    return leg.model_dump_json(indent=2)


if __name__ == "__main__":
    mcp.run()
