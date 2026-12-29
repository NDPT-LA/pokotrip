"""Mochi (Social Scout) & Bento (Map Scout) — parallel discovery agents."""

from __future__ import annotations

from pokotrip.agents.base import BaseCrewAgent
from pokotrip.config import Settings
from pokotrip.models import GeoCenter, PlaceCandidate, SocialSignal, StayOption, TripRequest
from pokotrip.tools.osm_places import fetch_google_places_optional, fetch_osm_places, fetch_osm_stays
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
        cafe_desc = "cafe view đẹp" if request.cafe_style == "view" else "cafe ngon/specialty" if request.cafe_style == "quality" else "cafe đẹp & ngon"
        await self.say(
            "scout",
            f"Đang lùng trend TikTok/MXH ở {center.destination} theo gu {cafe_desc} & ẩm thực {', '.join(request.cuisine_prefs) or 'địa phương'}...",
            {"vibes": request.vibes, "cafe_style": request.cafe_style, "cuisine_prefs": request.cuisine_prefs},
        )
        signals = await scout_social_trends(
            center.destination,
            request.vibes,
            settings,
            cafe_style=request.cafe_style,
            cuisine_prefs=request.cuisine_prefs,
        )
        await self.say(
            "scout",
            f"Nhặt được {len(signals)} tín hiệu hot từ TikTok/MXH khớp gu của nhóm {request.group_size} người!",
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
    ) -> tuple[list[PlaceCandidate], list[StayOption], list[str]]:
        await self.say(
            "scout",
            f"Đang quét bản đồ OpenStreetMap quanh {center.destination} (quán ăn, cafe & chỗ ở kiểu {request.stay_style})...",
        )
        sources: list[str] = []
        osm_places = await fetch_osm_places(center, settings, radius_m=4200, limit=95)
        osm_stays = await fetch_osm_stays(center, settings, preferred_style=request.stay_style)
        if osm_places:
            sources.append("OpenStreetMap (Overpass)")

        gmap_places = await fetch_google_places_optional(center, settings)
        if gmap_places:
            sources.append("Google Places API")

        combined = gmap_places + osm_places
        await self.say(
            "scout",
            f"Thu thập được {len(combined)} địa điểm thực tế + {len(osm_stays)} chỗ ở quanh trung tâm ({len(gmap_places)} Google Places, {len(osm_places)} OSM).",
            {"osm_count": len(osm_places), "google_count": len(gmap_places), "stays_count": len(osm_stays)},
        )
        return combined, osm_stays, sources
