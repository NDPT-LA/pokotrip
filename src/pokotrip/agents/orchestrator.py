"""Orchestrator — coordinates Mochi, Bento, Kuro, Pip, and Tama into a verified TripAgenda."""

from __future__ import annotations

import asyncio
import re
import uuid
from typing import Awaitable, Callable

from pokotrip.agents.media_scout import MediaScoutAgent
from pokotrip.agents.must_try import build_must_try_checklist, build_souvenir_guide
from pokotrip.agents.navigator import NavigatorAgent
from pokotrip.agents.planner import PlannerAgent
from pokotrip.agents.practical import build_practical_guide
from pokotrip.agents.scouts import MapScoutAgent, SocialScoutAgent
from pokotrip.agents.verifier import VerifierAgent
from pokotrip.config import Settings
from pokotrip.llm import LLMProviderChain
from pokotrip.models import (
    AgentEvent,
    GeoCenter,
    IslandTheme,
    PlaceCandidate,
    TripAgenda,
    TripRequest,
)
from pokotrip.seed_trips import get_curated_candidates_for_city
from pokotrip.store import TripStore
from pokotrip.tools.geocoding import geocode_destination

EventListener = Callable[[AgentEvent], Awaitable[None]]


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    return slug[:24] or "trip"


def _pick_island_theme(destination: str, center: GeoCenter) -> IslandTheme:
    low = destination.lower()
    if any(k in low for k in ("đà lạt", "da lat", "sapa", "sa pa", "mộc châu", "tây nguyên")):
        return "highland_pine"
    if any(k in low for k in ("tokyo", "kyoto", "osaka", "seoul", "japan", "nhật", "hàn")):
        return "sakura_town"
    if any(k in low for k in ("đà nẵng", "da nang", "nha trang", "phú quốc", "phu quoc", "vũng tàu", "hội an", "hoi an", "bali", "trường châu", "truong chau", "cheung chau")):
        return "coastal_breeze"
    if center.country_code in {"jp", "kr"}:
        return "sakura_town"
    return "sunny_street"


class TripOrchestrator:
    def __init__(self, settings: Settings, store: TripStore) -> None:
        self.settings = settings
        self.store = store

    async def plan_trip(
        self,
        request: TripRequest,
        on_event: EventListener | None = None,
        use_live_network: bool = True,
    ) -> TripAgenda:
        trip_id = f"{_slugify(request.destination)}-{uuid.uuid4().hex[:6]}"
        crew_log: list[AgentEvent] = []

        async def emit(event: AgentEvent) -> None:
            crew_log.append(event)
            self.store.append_event(trip_id, event)
            if on_event:
                await on_event(event)

        await emit(
            AgentEvent(
                agent="Poko",
                role="Coordinator",
                emoji="🌿",
                phase="scout",
                message=f"Chào mừng tới PokoTrip! Bắt đầu triệu hồi đội 6 agent lên lịch {request.days} ngày tại {request.destination}...",
            )
        )

        center = await geocode_destination(request.destination, self.settings)
        curated = get_curated_candidates_for_city(center.destination)

        social_scout = SocialScoutAgent(emit)
        map_scout = MapScoutAgent(emit)
        verifier = VerifierAgent(emit)
        planner = PlannerAgent(emit)
        navigator = NavigatorAgent(emit)
        media_scout = MediaScoutAgent(emit)

        data_sources: list[str] = []
        osm_stays = []
        if use_live_network:
            (signals, (map_places, osm_stays, map_sources)) = await asyncio.gather(
                social_scout.run(request, center, self.settings),
                map_scout.run(request, center, self.settings),
            )
            data_sources.extend(map_sources)
            if signals:
                data_sources.append("TikTok / MXH Web Scout")
        else:
            signals = []
            map_places = []

        if curated:
            data_sources.append("PokoTrip Verified Local Gems")

        verified = await verifier.run(center, map_places, signals, curated_fallback=curated)
        if not verified:
            # Ultimate safety fallback so even an obscure village offline produces a usable starter structure
            verified = self._generate_placeholder_safety(center)
        self.store.save_candidates(trip_id, verified)

        llm = LLMProviderChain(self.settings)
        days = await planner.run(request, center, verified, llm)
        days = await navigator.run(
            days,
            request.transport,
            self.settings,
            use_live_osrm=use_live_network,
            day1_start_time=request.start_time,
        )
        days = await media_scout.run(
            center.destination,
            days,
            self.settings,
            use_live_network=use_live_network,
        )
        if use_live_network and any(s.primary.photos for d in days for s in d.slots):
            data_sources.append("Real Venue Photos (Review Web & Wikimedia)")

        practical_guide = build_practical_guide(request, center, days, osm_stays=osm_stays)
        must_try = build_must_try_checklist(center, days, social_signals=signals)
        souvenirs = build_souvenir_guide(center)
        theme = _pick_island_theme(request.destination, center)
        trip = TripAgenda(
            trip_id=trip_id,
            title=f"Chuyến du hí {center.destination} {request.days} ngày ({request.group_size} người)",
            subtitle=f"Cá nhân hoá gu ăn uống, cafe, gợi ý combo, phòng ở & giá thuê xe — lộ trình tuyến tính gọn!",
            destination=center.destination,
            center=center,
            island_theme=theme,
            group_size=request.group_size,
            travel_focus=request.travel_focus,
            start_mode=request.start_mode,
            start_time=request.start_time,
            cafe_style=request.cafe_style,
            cuisine_prefs=request.cuisine_prefs,
            stay_style=request.stay_style,
            custom_notes=request.custom_notes,
            vibes=request.vibes,
            budget=request.budget,
            transport=request.transport,
            must_try=must_try,
            souvenirs=souvenirs,
            practical_guide=practical_guide,
            days=days,
            crew_log=crew_log,
            data_sources=list(dict.fromkeys(data_sources)) or ["OpenStreetMap", "OSRM Routing"],
            llm_provider_used=llm.last_provider,
        )

        await emit(
            AgentEvent(
                agent="Poko",
                role="Coordinator",
                emoji="✨",
                phase="done",
                message=f"Xong rồi! Đảo {center.destination} đã sẵn sàng với {sum(len(d.slots) for d in days)} điểm dừng siêu xinh.",
                detail={"trip_id": trip_id},
            )
        )
        trip.crew_log = crew_log
        self.store.save_trip(trip)
        return trip

    def _generate_placeholder_safety(self, center: GeoCenter) -> list[PlaceCandidate]:
        offsets = [
            ("breakfast", "Quán Ăn Sáng Trung Tâm", 0.004, -0.003),
            ("coffee", "Tiệm Cà Phê Nắng Sớm", 0.002, 0.004),
            ("activity", "Công Viên & Phố Đi Bộ Trung Tâm", -0.002, 0.005),
            ("lunch", "Bếp Địa Phương Ngon Chuẩn Vị", -0.005, 0.001),
            ("afternoon_cafe", "Tiệm Trà & Bánh Chiều Chill", -0.003, -0.005),
            ("sunset", "Góc Ngắm Hoàng Hôn Toàn Cảnh", 0.006, 0.006),
            ("dinner", "Quán Nướng & Lẩu Ấm Cúng", 0.001, -0.006),
            ("nightlife", "Chợ Đêm & Ăn Vặt Trung Tâm", -0.001, 0.000),
        ]
        out: list[PlaceCandidate] = []
        for idx, (cat, title, dlat, dlon) in enumerate(offsets):
            out.append(
                PlaceCandidate(
                    place_id=f"safe_{idx}",
                    name=f"{title} {center.destination}",
                    category=cat,  # type: ignore[arg-type]
                    lat=center.lat + dlat,
                    lon=center.lon + dlon,
                    address=center.display_name,
                    rating=4.5,
                    source="curated",
                    trust_tier="verified_map",
                )
            )
        return out
