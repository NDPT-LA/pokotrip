"""Yuzu (Media & Photo Scout) — enriches scheduled stops with real venue photos, menu, check-in spots & reviews."""

from __future__ import annotations

import asyncio

from pokotrip.agents.base import BaseCrewAgent
from pokotrip.config import Settings
from pokotrip.models import DayPlan, PlaceCandidate
from pokotrip.tools.media_scout import build_fallback_photo_spots, scout_place_media


class MediaScoutAgent(BaseCrewAgent):
    name = "Yuzu"
    role = "Media & Photo Scout"
    emoji = "📸"

    async def run(
        self,
        destination: str,
        days: list[DayPlan],
        settings: Settings,
        use_live_network: bool = True,
    ) -> list[DayPlan]:
        # Deduplicate scheduled primary venues so we fetch each place at most once
        targets: list[PlaceCandidate] = []
        seen_ids: set[str] = set()
        for day in days:
            for slot in day.slots:
                p = slot.primary
                if p.place_id not in seen_ids:
                    seen_ids.add(p.place_id)
                    targets.append(p)

        if not targets:
            return days

        need_live = [p for p in targets if not p.photos]
        if not use_live_network or not need_live:
            for p in targets:
                if not p.photo_spots:
                    p.photo_spots = build_fallback_photo_spots(p)
            total_photos = sum(len(p.photos) for p in targets)
            await self.say(
                "media",
                f"Đã gắn sẵn {total_photos} ảnh thực tế (không gian, món ăn, menu, góc chụp) & mẹo check-in cho {len(targets)} điểm dừng!",
                {"photo_count": total_photos, "places_enriched": len(targets)},
            )
            return days

        await self.say(
            "media",
            f"Đang lùng ảnh thực tế (không gian, đồ ăn, menu, góc check-in) & review cho {len(need_live)} điểm trong lịch trình {destination}...",
            {"target_count": len(need_live)},
        )

        sem = asyncio.Semaphore(4)

        async def _enrich(place: PlaceCandidate) -> int:
            async with sem:
                photos, spots, reviews = await scout_place_media(place, destination, settings, max_photos=6)
                if photos:
                    place.photos = photos
                if not place.photo_spots:
                    place.photo_spots = spots
                if not place.review_highlights and reviews:
                    place.review_highlights = reviews
                return len(place.photos)

        counts = await asyncio.gather(*(_enrich(p) for p in need_live))

        # Ensure backups also at least have smart photo spots if swapped later
        for day in days:
            for slot in day.slots:
                for b in slot.backups:
                    if not b.place.photo_spots:
                        b.place.photo_spots = build_fallback_photo_spots(b.place)

        total_found = sum(counts) + sum(len(p.photos) for p in targets if p not in need_live)
        await self.say(
            "media",
            f"Sưu tầm được {total_found} ảnh thực tế (quán, món ăn, menu, góc check-in) & gợi ý góc chụp nổi bật cho hành trình!",
            {"photo_count": total_found, "places_enriched": len(targets)},
        )
        return days
