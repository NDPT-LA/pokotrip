"""Mochi (Social Scout) & Bento (Map Scout) — parallel discovery agents."""

from __future__ import annotations

from pokotrip.agents.base import BaseCrewAgent
from pokotrip.config import Settings
from pokotrip.models import GeoCenter, PlaceCandidate, SocialSignal, TripRequest
from pokotrip.tools.osm_places import fetch_google_places_optional, fetch_osm_places
from pokotrip.tools.social_trends import scout_social_trends


class SocialScoutAgent(BaseCrewAgent):
    name = "Mochi"
    role = "Social Scout"
    emoji = "🍡"

    async def run(
        self,
        request: TripRequest,
        center: GeoCenter,
        settings: Settings,
    ) -> list[SocialSignal]:
        await self.say(
            "scout",
            f"Đang lùng sục trend TikTok, Threads và review hot ở {center.destination}...",
            {"vibes": request.vibes},
        )
        signals = await scout_social_trends(center.destination, request.vibes, settings)
        await self.say(
            "scout",
            f"Nhặt được {len(signals)} tín hiệu hot từ TikTok/MXH & review địa phương!",
            {"signal_count": len(signals)},
        )
        return signals


class MapScoutAgent(BaseCrewAgent):
    name = "Bento"
    role = "Map Scout"
    emoji = "🍱"

    async def run(
        self,
        request: TripRequest,
        center: GeoCenter,
        settings: Settings,
    ) -> tuple[list[PlaceCandidate], list[str]]:
        await self.say(
            "scout",
            f"Đang quét bản đồ OpenStreetMap quanh {center.destination} ({center.lat:.4f}, {center.lon:.4f})...",
        )
        sources: list[str] = []
        osm_places = await fetch_osm_places(center, settings, radius_m=4200, limit=95)
        if osm_places:
            sources.append("OpenStreetMap (Overpass)")

        gmap_places = await fetch_google_places_optional(center, settings)
        if gmap_places:
            sources.append("Google Places API")

        combined = gmap_places + osm_places
        await self.say(
            "scout",
            f"Thu thập được {len(combined)} địa điểm thực tế có toạ độ chuẩn ({len(gmap_places)} Google Places, {len(osm_places)} OSM).",
            {"osm_count": len(osm_places), "google_count": len(gmap_places)},
        )
        return combined, sources
