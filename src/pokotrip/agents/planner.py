"""Pip (Itinerary Planner) — crafts multi-day agenda with breakfast, coffee, food, play & backup options.

Enforces provenance-by-construction: Pip may ONLY select `place_id` values that exist in
the verified candidate store. If an LLM provider key is configured, Pip asks the LLM to curate
by `place_id` and write cute Vietnamese commentary; otherwise Pip runs a smart deterministic planner.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from pokotrip.agents.base import BaseCrewAgent
from pokotrip.agents.practical import build_menu_combo
from pokotrip.llm import LLMProviderChain
from pokotrip.models import (
    AgendaSlot,
    BackupOption,
    DayPlan,
    GeoCenter,
    PlaceCandidate,
    SlotCategory,
    TimeOfDay,
    TripRequest,
)
from pokotrip.tools.routing import haversine_km


@dataclass(frozen=True)
class SlotTemplate:
    category: SlotCategory
    fallback_categories: tuple[SlotCategory, ...]
    start_time: str
    end_time: str
    label: str
    time_of_day: TimeOfDay
    stay_duration_min: int = 75


PACE_TEMPLATES: dict[str, list[SlotTemplate]] = {
    "chill": [
        SlotTemplate("breakfast", ("coffee", "lunch"), "08:00", "09:10", "Ăn sáng thư thả", "morning", 65),
        SlotTemplate("coffee", ("afternoon_cafe",), "09:30", "11:00", "Cà phê sáng chill", "morning", 80),
        SlotTemplate("lunch", ("breakfast", "dinner"), "12:00", "13:30", "Ăn trưa đặc sản", "midday", 80),
        SlotTemplate("afternoon_cafe", ("coffee", "activity"), "15:00", "16:30", "Trà chiều / Sống ảo", "afternoon", 80),
        SlotTemplate("sunset", ("activity", "afternoon_cafe"), "17:00", "18:20", "Ngắm hoàng hôn & đi dạo", "sunset", 75),
        SlotTemplate("dinner", ("lunch", "nightlife"), "19:00", "20:45", "Ăn tối ấm cúng", "night", 95),
    ],
    "balanced": [
        SlotTemplate("breakfast", ("coffee", "lunch"), "07:30", "08:35", "Ăn sáng nạp năng lượng", "morning", 60),
        SlotTemplate("coffee", ("afternoon_cafe",), "08:50", "10:05", "Cà phê sáng bắt trend", "morning", 70),
        SlotTemplate("activity", ("sunset", "afternoon_cafe"), "10:20", "11:40", "Dạo chơi & Check-in", "midday", 75),
        SlotTemplate("lunch", ("dinner", "breakfast"), "12:00", "13:20", "Ăn trưa quán ruột", "midday", 75),
        SlotTemplate("afternoon_cafe", ("coffee", "activity"), "14:30", "15:50", "Cà phê chiều / Đổi gió", "afternoon", 75),
        SlotTemplate("sunset", ("activity", "nightlife"), "16:30", "18:00", "Săn hoàng hôn cực phẩm", "sunset", 80),
        SlotTemplate("dinner", ("lunch", "nightlife"), "18:30", "20:15", "Ăn tối no nê", "night", 95),
        SlotTemplate("nightlife", ("afternoon_cafe", "dinner"), "20:45", "22:00", "Dạo đêm / Chill nhẹ", "night", 75),
    ],
    "packed": [
        SlotTemplate("breakfast", ("coffee", "lunch"), "07:00", "07:55", "Ăn sáng sớm", "morning", 55),
        SlotTemplate("coffee", ("afternoon_cafe",), "08:10", "09:20", "Cà phê sáng sống ảo", "morning", 65),
        SlotTemplate("activity", ("sunset",), "09:35", "11:10", "Tham quan điểm hot", "midday", 90),
        SlotTemplate("lunch", ("dinner", "breakfast"), "11:30", "12:50", "Ăn trưa đặc sản", "midday", 75),
        SlotTemplate("afternoon_cafe", ("coffee",), "13:30", "15:00", "Cafe / Dessert hot TikTok", "afternoon", 80),
        SlotTemplate("sunset", ("activity",), "16:00", "17:45", "Check-in giờ vàng", "sunset", 90),
        SlotTemplate("dinner", ("lunch",), "18:15", "20:00", "Bữa tối xịn sò", "night", 95),
        SlotTemplate("nightlife", ("dinner", "afternoon_cafe"), "20:30", "22:15", "Chợ đêm / Quán chill tối", "night", 90),
    ],
}


def build_day_templates(request: TripRequest, day_idx: int) -> list[SlotTemplate]:
    """Select time-aware daily slots tailored to BOTH start_mode AND travel_focus (photo / foodie / explore / balanced)."""
    if request.start_mode == "evening_tour":
        return [
            SlotTemplate("afternoon_cafe", ("coffee",), "16:30", "17:40", "Cà phê mở màn chiều mát", "afternoon", 65),
            SlotTemplate("sunset", ("activity",), "17:45", "18:45", "Ngắm hoàng hôn / Lên đèn", "sunset", 60),
            SlotTemplate("dinner", ("lunch",), "19:00", "20:30", "Ăn tối món tủ", "night", 85),
            SlotTemplate("nightlife", ("dinner", "afternoon_cafe"), "20:45", "22:15", "Food tour đêm / Chill quán bar", "night", 85),
        ]

    if day_idx == 1 and request.start_mode == "cloud_hunting":
        return [
            SlotTemplate("cloud_hunting", ("sunset", "activity"), "04:55", "06:30", "Săn mây sáng sớm", "dawn", 95),
            SlotTemplate("coffee", ("afternoon_cafe",), "06:45", "07:55", "Cà phê nóng sưởi ấm sau săn mây", "morning", 70),
            SlotTemplate("breakfast", ("lunch",), "08:10", "09:10", "Ăn sáng ấm bụng", "morning", 60),
            SlotTemplate("activity", ("afternoon_cafe",), "09:45", "11:15", "Check-in nhẹ / Ghé điểm gần trục", "midday", 80),
            SlotTemplate("lunch", ("dinner", "breakfast"), "11:45", "13:15", "Ăn trưa đặc sản", "midday", 80),
            SlotTemplate("afternoon_cafe", ("coffee",), "14:45", "16:10", "Trà chiều chill sau giấc nghỉ trưa", "afternoon", 80),
            SlotTemplate("sunset", ("activity",), "16:40", "18:05", "Ngắm hoàng hôn giờ vàng", "sunset", 80),
            SlotTemplate("dinner", ("lunch",), "18:35", "20:15", "Ăn tối ấm nóng", "night", 95),
            SlotTemplate("nightlife", ("afternoon_cafe",), "20:45", "22:00", "Dạo đêm / Chill nhẹ", "night", 70),
        ]
    if day_idx == 1 and request.start_mode == "sunrise":
        return [
            SlotTemplate("cloud_hunting", ("sunset", "activity"), "05:15", "06:30", "Đón bình minh sáng sớm", "dawn", 75),
            SlotTemplate("breakfast", ("lunch",), "06:45", "07:45", "Ăn sáng sớm cực ngon", "morning", 60),
            SlotTemplate("coffee", ("afternoon_cafe",), "08:05", "09:25", "Cà phê sáng ngắm nắng lên", "morning", 75),
            SlotTemplate("activity", ("afternoon_cafe",), "09:45", "11:15", "Dạo chơi & Check-in", "midday", 80),
            SlotTemplate("lunch", ("dinner",), "11:45", "13:15", "Ăn trưa quán ruột", "midday", 80),
            SlotTemplate("afternoon_cafe", ("coffee",), "14:45", "16:15", "Cà phê chiều / Đổi gió", "afternoon", 80),
            SlotTemplate("sunset", ("activity",), "16:45", "18:10", "Ngắm hoàng hôn cực phẩm", "sunset", 80),
            SlotTemplate("dinner", ("lunch",), "18:45", "20:30", "Ăn tối no nê", "night", 95),
        ]

    # Tailor daily slot mix to user's main travel focus!
    if request.travel_focus == "photo":
        return [
            SlotTemplate("coffee", ("breakfast", "afternoon_cafe"), "07:30", "08:50", "Cà phê sáng bắt nắng sớm", "morning", 75),
            SlotTemplate("activity", ("sunset",), "09:10", "10:45", "Điểm check-in kiến trúc / cảnh đẹp", "morning", 85),
            SlotTemplate("lunch", ("breakfast", "dinner"), "11:30", "12:50", "Ăn trưa quán xinh gọn gàng", "midday", 70),
            SlotTemplate("afternoon_cafe", ("coffee",), "14:15", "15:45", "Cafe sống ảo góc ánh sáng chiều", "afternoon", 85),
            SlotTemplate("sunset", ("activity",), "16:20", "17:55", "Săn ảnh giờ vàng & Hoàng hôn", "sunset", 85),
            SlotTemplate("dinner", ("lunch", "nightlife"), "18:30", "20:05", "Ăn tối quán có không gian ấm đẹp", "night", 85),
        ]

    if request.travel_focus == "foodie":
        return [
            SlotTemplate("breakfast", ("lunch",), "07:30", "08:30", "Ăn sáng món tủ địa phương", "morning", 55),
            SlotTemplate("coffee", ("afternoon_cafe",), "08:45", "09:45", "Cà phê ngon / Đặc sản uống sáng", "morning", 55),
            SlotTemplate("breakfast", ("lunch", "afternoon_cafe"), "10:15", "11:10", "Ăn vặt / Món phải thử giữa sáng", "midday", 50),
            SlotTemplate("lunch", ("dinner",), "12:00", "13:20", "Ăn trưa quán ruột đánh giá cao", "midday", 75),
            SlotTemplate("afternoon_cafe", ("coffee",), "14:30", "15:50", "Trà chiều / Bánh ngọt & Dessert hot", "afternoon", 70),
            SlotTemplate("dinner", ("lunch",), "18:00", "19:45", "Bữa tối đặc sản no căng", "night", 95),
            SlotTemplate("nightlife", ("dinner", "afternoon_cafe"), "20:15", "21:45", "Chợ đêm & Ăn vặt chốt ngày", "night", 80),
        ]

    if request.travel_focus == "explore":
        return [
            SlotTemplate("breakfast", ("coffee",), "07:30", "08:25", "Ăn sáng nhanh nạp năng lượng", "morning", 50),
            SlotTemplate("activity", ("sunset",), "08:45", "10:30", "Khám phá điểm biểu tượng 1", "morning", 95),
            SlotTemplate("activity", ("afternoon_cafe", "coffee"), "10:50", "12:10", "Dạo phố / Trải nghiệm địa phương 2", "midday", 75),
            SlotTemplate("lunch", ("dinner",), "12:30", "13:45", "Ăn trưa tiếp sức", "midday", 70),
            SlotTemplate("afternoon_cafe", ("activity", "coffee"), "14:30", "15:55", "Nghỉ chân cafe / Tham quan nhẹ", "afternoon", 75),
            SlotTemplate("sunset", ("activity",), "16:30", "18:00", "Đón hoàng hôn & ngắm cảnh", "sunset", 80),
            SlotTemplate("dinner", ("lunch",), "18:30", "20:10", "Ăn tối tụ tập", "night", 90),
            SlotTemplate("nightlife", ("afternoon_cafe",), "20:40", "22:00", "Dạo phố đêm", "night", 75),
        ]

    if request.start_mode == "late_chill":
        return [
            SlotTemplate("breakfast", ("coffee", "lunch"), "09:30", "10:40", "Brunch / Ăn sáng muộn", "morning", 70),
            SlotTemplate("coffee", ("afternoon_cafe",), "11:00", "12:20", "Cà phê chill sống ảo", "midday", 75),
            SlotTemplate("lunch", ("dinner",), "12:45", "14:05", "Ăn trưa ngon lành", "midday", 75),
            SlotTemplate("afternoon_cafe", ("activity", "coffee"), "14:45", "16:15", "Trà chiều / Check-in", "afternoon", 80),
            SlotTemplate("sunset", ("activity",), "16:45", "18:15", "Ngắm hoàng hôn", "sunset", 80),
            SlotTemplate("dinner", ("lunch",), "18:45", "20:30", "Ăn tối chill", "night", 95),
            SlotTemplate("nightlife", ("afternoon_cafe",), "21:00", "22:30", "Chill tối / Dạo đêm", "night", 80),
        ]
    return list(PACE_TEMPLATES.get(request.pace, PACE_TEMPLATES["balanced"]))


def _backup_reason(primary: PlaceCandidate, alt: PlaceCandidate, idx: int) -> str:
    if not primary.indoor and alt.indoor:
        return "Phương án trú mưa siêu chill (có không gian trong nhà)"
    if alt.price_level == "$" and primary.price_level != "$":
        return "Lựa chọn ngon-bổ-rẻ hơn ngay gần đó"
    if alt.social_buzz_score >= 0.7:
        return "Quán hot không kém nếu quán chính quá đông"
    if idx == 0:
        return "Dự phòng siêu gần nếu quán chính hết bàn hoặc nghỉ đột xuất"
    return "Đổi vibe nhẹ nhàng hơn nhưng vẫn đúng tuyến đường"


def _make_why_picked(place: PlaceCandidate, tmpl: SlotTemplate) -> str:
    parts: list[str] = []
    if place.social_reason:
        parts.append(place.social_reason)
    elif place.trust_tier == "verified_map_and_social":
        parts.append("Vừa có toạ độ chuẩn trên bản đồ vừa được dân mạng khen nức nở")
    else:
        parts.append(f"Điểm dừng {tmpl.label.lower()} được đánh giá cao ở khu vực trung tâm")

    if place.rating:
        rev = f" ({place.review_count}+ review)" if place.review_count else ""
        parts.append(f"Đánh giá {place.rating:.1f}★{rev}")
    if place.signature_items:
        parts.append(f"Nên thử: {', '.join(place.signature_items[:2])}")
    return ". ".join(parts) + "."


def _make_insider_tip(place: PlaceCandidate, tmpl: SlotTemplate) -> str:
    if tmpl.category == "cloud_hunting":
        return "Xuất phát đúng 04:30 để tới đồi trước lúc mặt trời ló dạng (05:15–05:45 mây dày và đẹp nhất). Mang áo ấm, găng tay và sạc dự phòng!"
    if tmpl.category in {"coffee", "afternoon_cafe"}:
        return "Nên đi sớm hơn giờ cao điểm 15 phút để chọn góc ánh sáng đẹp nhất."
    if tmpl.category == "breakfast":
        return "Các quán ăn sáng nổi tiếng thường hết món signature sớm, đi trước 9h là đẹp nhất!"
    if tmpl.category == "sunset":
        return "Canh tới trước hoàng hôn 25–30 phút để chọn view thoáng và bắt trọn giờ vàng."
    if tmpl.category in {"lunch", "dinner"}:
        return "Nếu đi nhóm đông từ 3–4 người, nên xem trước menu hoặc gọi giữ bàn."
    return "Lưu sẵn pin Google Maps để bấm chỉ đường một chạm khi tới nơi."


class PlannerAgent(BaseCrewAgent):
    name = "Pip"
    role = "Itinerary Planner"
    emoji = "🗺️"

    async def run(
        self,
        request: TripRequest,
        center: GeoCenter,
        verified_places: list[PlaceCandidate],
        llm: LLMProviderChain,
    ) -> list[DayPlan]:
        await self.say(
            "plan",
            f"Đang sắp lịch {request.days} ngày ở {center.destination} (nhịp {request.pace}, ăn chơi đủ bữa + 2 option thay thế mỗi khung giờ)...",
        )

        templates = build_day_templates(request, 1)
        by_id = {p.place_id: p for p in verified_places}

        # Try LLM curation first if any provider key is configured
        llm_plan = await self._try_llm_plan(request, center, verified_places, templates, llm)
        if llm_plan:
            days = self._materialize_llm_plan(llm_plan, by_id, verified_places, templates, request)
            if days:
                await self.say(
                    "plan",
                    f"Hoàn tất lịch trình {len(days)} ngày cho nhóm {request.group_size} người bằng {llm.last_provider.upper()} với 100% địa điểm đã xác thực ID!",
                    {"provider": llm.last_provider},
                )
                return days

        days = self._build_deterministic_plan(request, center, verified_places, templates)
        await self.say(
            "plan",
            f"Đã xếp xong {len(days)} ngày chuẩn gu cho {request.group_size} người, kèm gợi ý gọi combo & quán thay thế từng khung giờ!",
            {"provider": "deterministic"},
        )
        return days

    async def _try_llm_plan(
        self,
        request: TripRequest,
        center: GeoCenter,
        candidates: list[PlaceCandidate],
        templates: list[SlotTemplate],
        llm: LLMProviderChain,
    ) -> dict | None:
        if not candidates or not llm.settings.active_llm_providers():
            return None

        compact_places = [
            {
                "id": p.place_id,
                "name": p.name,
                "cat": p.category,
                "rating": p.rating,
                "buzz": round(p.social_buzz_score, 2),
                "vibes": p.vibe_tags[:3],
                "cost": p.estimated_cost_vnd,
                "indoor": p.indoor,
            }
            for p in candidates[:45]
        ]
        slot_spec = [
            {"order": idx + 1, "category": t.category, "time": f"{t.start_time}-{t.end_time}", "label": t.label}
            for idx, t in enumerate(templates)
        ]

        system_prompt = (
            "You are Pip, a cozy Vietnamese travel planner agent (Animal Crossing / Pokopia tone). "
            "CRITICAL RULE: You MUST ONLY choose place IDs from the provided `candidates` list. "
            "Never invent place names or IDs. Reply ONLY with valid JSON."
        )
        user_prompt = json.dumps(
            {
                "destination": center.destination,
                "days": request.days,
                "group_size": request.group_size,
                "cafe_style": request.cafe_style,
                "cuisine_prefs": request.cuisine_prefs,
                "stay_style": request.stay_style,
                "vibes": request.vibes,
                "budget": request.budget,
                "custom_notes": request.custom_notes,
                "slots_per_day": slot_spec,
                "candidates": compact_places,
                "output_schema": {
                    "days": [
                        {
                            "day": 1,
                            "title": "Short cute Vietnamese day title",
                            "theme_summary": "1 sentence cozy Vietnamese summary",
                            "slots": [
                                {
                                    "order": 1,
                                    "primary_id": "exact_id_from_candidates",
                                    "why_picked": "Cute, specific Vietnamese reason (1-2 sentences)",
                                    "insider_tip": "Helpful practical Vietnamese tip",
                                    "backups": [
                                        {"place_id": "exact_id", "reason": "Why this backup is great"}
                                    ],
                                }
                            ],
                        }
                    ]
                },
            },
            ensure_ascii=False,
        )
        return await llm.complete_json(system_prompt, user_prompt)

    def _materialize_llm_plan(
        self,
        raw: dict,
        by_id: dict[str, PlaceCandidate],
        all_places: list[PlaceCandidate],
        templates: list[SlotTemplate],
        request: TripRequest,
    ) -> list[DayPlan]:
        raw_days = raw.get("days")
        if not isinstance(raw_days, list) or not raw_days:
            return []

        used_primary: set[str] = set()
        result_days: list[DayPlan] = []

        for day_idx in range(1, request.days + 1):
            rday = raw_days[day_idx - 1] if day_idx - 1 < len(raw_days) else {}
            rslots = rday.get("slots") if isinstance(rday, dict) else []
            slots: list[AgendaSlot] = []

            for order_idx, tmpl in enumerate(templates):
                rslot = rslots[order_idx] if isinstance(rslots, list) and order_idx < len(rslots) else {}
                pid = rslot.get("primary_id") if isinstance(rslot, dict) else None
                primary = by_id.get(pid) if isinstance(pid, str) else None
                if not primary or primary.place_id in used_primary:
                    primary = self._pick_best_candidate(all_places, tmpl, used_primary, request=request)
                if not primary:
                    continue
                used_primary.add(primary.place_id)

                backups: list[BackupOption] = []
                raw_backups = rslot.get("backups") if isinstance(rslot, dict) else []
                seen_b: set[str] = {primary.place_id}
                if isinstance(raw_backups, list):
                    for rb in raw_backups[:2]:
                        bpid = rb.get("place_id") if isinstance(rb, dict) else None
                        if isinstance(bpid, str) and bpid in by_id and bpid not in seen_b:
                            bplace = by_id[bpid]
                            seen_b.add(bpid)
                            dist = round(haversine_km(primary.lat, primary.lon, bplace.lat, bplace.lon), 2)
                            backups.append(
                                BackupOption(
                                    place=bplace,
                                    reason=str(rb.get("reason") or _backup_reason(primary, bplace, len(backups))),
                                    distance_from_primary_km=dist,
                                    extra_minutes=max(2, int(round(dist * 3.5))),
                                )
                            )
                if len(backups) < 2:
                    backups.extend(self._pick_backups(primary, all_places, tmpl, seen_b, needed=2 - len(backups)))

                slots.append(
                    AgendaSlot(
                        slot_id=f"d{day_idx}_s{order_idx + 1}",
                        day=day_idx,
                        order=order_idx + 1,
                        start_time=tmpl.start_time,
                        end_time=tmpl.end_time,
                        label=tmpl.label,
                        category=tmpl.category,
                        time_of_day=tmpl.time_of_day,
                        primary=primary,
                        why_picked=str(rslot.get("why_picked") or _make_why_picked(primary, tmpl)),
                        insider_tip=str(rslot.get("insider_tip") or _make_insider_tip(primary, tmpl)),
                        recommended_combo=build_menu_combo(primary, request.group_size, tmpl.category, request.budget),
                        backups=backups,
                    )
                )

            if slots:
                result_days.append(
                    DayPlan(
                        day=day_idx,
                        title=str(rday.get("title") or f"Ngày {day_idx}: Chill hết nấc"),
                        theme_summary=str(
                            rday.get("theme_summary")
                            or "Lịch trình cân bằng ăn ngon, cafe đẹp, check-in chuẩn gu và có sẵn quán thay thế."
                        ),
                        estimated_budget="450k – 850k / người",
                        slots=slots,
                    )
                )
        return result_days

    def _build_deterministic_plan(
        self,
        request: TripRequest,
        center: GeoCenter,
        verified_places: list[PlaceCandidate],
        templates: list[SlotTemplate],
    ) -> list[DayPlan]:
        used_primary: set[str] = set()
        day_titles = [
            f"Ngày 1: Khởi hành săn quán hot {center.destination}",
            f"Ngày 2: Cafe chill, góc hidden gem & ăn sập địa phương",
            f"Ngày 3: Lang thang thư thả & mua quà mang về",
            f"Ngày 4: Khám phá khu phố mới & ăn tối tụ tập",
            f"Ngày 5: Sáng cafe chậm rãi & kết thúc hành trình",
        ]
        day_summaries = [
            "Tập trung các điểm đang hot trên TikTok/Google Maps, lộ trình gọn không phải quay đầu nhiều.",
            "Nhịp đi thong thả hơn với quán cafe view xịn, món địa phương lâu năm và điểm ngắm hoàng hôn.",
            "Cân bằng giữa không gian xanh, điểm chụp ảnh đẹp và các quán ngon đánh giá cao.",
        ]

        days: list[DayPlan] = []
        for day_idx in range(1, request.days + 1):
            day_templates = build_day_templates(request, day_idx)
            slots: list[AgendaSlot] = []
            # Pick a corridor start & end anchor so the whole day sweeps smoothly in one direction
            day_start, day_end = self._pick_day_corridor(
                verified_places, center, used_primary, day_idx
            )
            anchor: PlaceCandidate | None = None
            prev_anchor: PlaceCandidate | None = None
            total_slots = max(len(day_templates) - 1, 1)

            for order_idx, tmpl in enumerate(day_templates):
                progress = order_idx / total_slots  # 0.0 (start of corridor) -> 1.0 (end of corridor)
                target_lat = day_start[0] + (day_end[0] - day_start[0]) * progress
                target_lon = day_start[1] + (day_end[1] - day_start[1]) * progress

                primary = self._pick_best_candidate(
                    verified_places,
                    tmpl,
                    used_primary,
                    anchor=anchor,
                    prev_anchor=prev_anchor,
                    corridor_target=(target_lat, target_lon),
                    request=request,
                )
                if not primary:
                    continue
                used_primary.add(primary.place_id)
                prev_anchor = anchor
                anchor = primary

                backups = self._pick_backups(
                    primary,
                    verified_places,
                    tmpl,
                    exclude={primary.place_id},
                    needed=2,
                    corridor_target=(target_lat, target_lon),
                )
                slots.append(
                    AgendaSlot(
                        slot_id=f"d{day_idx}_s{order_idx + 1}",
                        day=day_idx,
                        order=order_idx + 1,
                        start_time=tmpl.start_time,
                        end_time=tmpl.end_time,
                        stay_duration_min=tmpl.stay_duration_min,
                        label=tmpl.label,
                        category=tmpl.category,
                        time_of_day=tmpl.time_of_day,
                        primary=primary,
                        why_picked=_make_why_picked(primary, tmpl),
                        insider_tip=_make_insider_tip(primary, tmpl),
                        recommended_combo=build_menu_combo(primary, request.group_size, tmpl.category, request.budget),
                        backups=backups,
                    )
                )

            budget_label = (
                "300k – 500k / người"
                if request.budget == "budget"
                else "850k – 1.4tr / người"
                if request.budget == "treat"
                else "500k – 850k / người"
            )
            days.append(
                DayPlan(
                    day=day_idx,
                    title=day_titles[(day_idx - 1) % len(day_titles)],
                    theme_summary=day_summaries[(day_idx - 1) % len(day_summaries)],
                    estimated_budget=budget_label,
                    slots=slots,
                )
            )
        return days

    def _pick_day_corridor(
        self,
        pool: list[PlaceCandidate],
        center: GeoCenter,
        used: set[str],
        day_idx: int,
    ) -> tuple[tuple[float, float], tuple[float, float]]:
        """Choose a linear start->end corridor for the day so stops sweep smoothly without zigzagging."""
        avail = [p for p in pool if p.place_id not in used] or pool
        if len(avail) < 2:
            return (center.lat, center.lon), (center.lat, center.lon)

        # Pick breakfast/morning start & dinner/nightlife end with a clean directional span
        mornings = [p for p in avail if p.category in {"breakfast", "coffee"}] or avail
        evenings = [p for p in avail if p.category in {"dinner", "nightlife", "sunset"}] or avail

        # Alternate corridor orientation across multi-day trips (e.g. Day 1: North->South, Day 2: West->East)
        if day_idx % 2 == 1:
            start_p = max(mornings, key=lambda p: p.lat)
            end_p = min(evenings, key=lambda p: p.lat)
        else:
            start_p = min(mornings, key=lambda p: p.lon)
            end_p = max(evenings, key=lambda p: p.lon)

        if start_p.place_id == end_p.place_id:
            return (start_p.lat, start_p.lon), (center.lat, center.lon)
        return (start_p.lat, start_p.lon), (end_p.lat, end_p.lon)

    def _pick_best_candidate(
        self,
        pool: list[PlaceCandidate],
        tmpl: SlotTemplate,
        used: set[str],
        anchor: PlaceCandidate | None = None,
        prev_anchor: PlaceCandidate | None = None,
        corridor_target: tuple[float, float] | None = None,
        request: TripRequest | None = None,
    ) -> PlaceCandidate | None:
        categories = (tmpl.category,) + tmpl.fallback_categories

        def preference_bonus(p: PlaceCandidate) -> float:
            if request is None:
                return 0.0
            bonus = 0.0
            text = f"{p.name} {' '.join(p.vibe_tags)} {' '.join(p.signature_items)} {p.social_reason}".lower()

            # Cafe preference: scenic view vs specialty quality
            if p.category in {"coffee", "afternoon_cafe"}:
                if request.cafe_style == "view":
                    if (not p.indoor) or any(k in text for k in ("view", "đồi", "thung lũng", "vườn", "sống ảo", "ban công", "hoàng hôn", "ghibli")):
                        bonus += 0.95
                elif request.cafe_style == "quality":
                    if any(k in text for k in ("specialty", "rang", "pour over", "omakase", "matcha", "cold brew", "roastery", "4.7", "4.8")) or (p.rating or 0) >= 4.6:
                        bonus += 0.95

            # Cuisine preferences
            cuisine_keywords = {
                "noodle_soup": ("phở", "bún", "mì", "ramen", "udon", "hủ tiếu", "bánh canh", "lẩu"),
                "japanese": ("nhật", "ramen", "sushi", "gyukatsu", "izakaya", "matcha", "omakase", "udon", "yuzu"),
                "western": ("âu", "steak", "pasta", "pizza", "bistro", "brunch", "pancake", "hotcake", "sourdough", "burger", "bakery"),
                "bbq_seafood": ("nướng", "bbq", "lẩu", "hải sản", "ốc", "grill", "seafood"),
                "street_food": ("bánh tráng", "bánh căn", "bánh mì", "xíu mại", "chợ đêm", "ăn vặt", "bánh ướt"),
                "local": ("đặc sản", "local", "gia truyền", "nem nướng", "cơm", "bánh xèo", "truyền thống"),
            }
            for pref in request.cuisine_prefs:
                kws = cuisine_keywords.get(pref, ())
                if kws and any(k in text for k in kws):
                    bonus += 0.75

            # Boost places matching any user-pinned "Must-Try" dish/experience (e.g. "Malo", "Lẩu gà lá é")!
            for pinned in request.pinned_must_try:
                p_low = pinned.strip().lower()
                if p_low and any(tok in text for tok in p_low.split() if len(tok) >= 3):
                    bonus += 1.6

            # Travel focus weighting (photo vs foodie vs explore)
            if request.travel_focus == "photo":
                if (not p.indoor) or any(k in text for k in ("view", "sống ảo", "ghibli", "check-in", "hoàng hôn", "đồi", "hoa", "cầu thang", "biểu tượng")):
                    bonus += 0.85
            elif request.travel_focus == "foodie":
                if p.signature_items or (p.rating or 0) >= 4.5 or any(k in text for k in ("michelin", "đặc sản", "ngon", "hải sản", "mochi", "malo", "lẩu", "phở", "ramen")):
                    bonus += 0.85
            elif request.travel_focus == "explore":
                if p.category in {"activity", "sunset", "cloud_hunting"} or any(k in text for k in ("đạp xe", "waterbus", "biển", "đồi", "phố", "bảo tàng", "ga")):
                    bonus += 0.85

            # Budget preference
            if request.budget == "budget" and p.price_level == "$":
                bonus += 0.45
            elif request.budget == "treat" and p.price_level in {"$$", "$$$"}:
                bonus += 0.35
            return bonus

        def score(p: PlaceCandidate) -> float:
            s = p.social_buzz_score * 1.15 + ((p.rating or 4.3) / 5.0) * 1.1 + preference_bonus(p)
            if corridor_target is not None:
                corr_dist = haversine_km(corridor_target[0], corridor_target[1], p.lat, p.lon)
                s -= min(corr_dist, 12.0) * 0.22
            if anchor is not None:
                step_dist = haversine_km(anchor.lat, anchor.lon, p.lat, p.lon)
                s -= min(step_dist, 12.0) * 0.26
                # Penalize sharp U-turns / backtracking relative to previous movement vector
                if prev_anchor is not None:
                    v1x = anchor.lon - prev_anchor.lon
                    v1y = anchor.lat - prev_anchor.lat
                    v2x = p.lon - anchor.lon
                    v2y = p.lat - anchor.lat
                    mag1 = (v1x * v1x + v1y * v1y) ** 0.5
                    mag2 = (v2x * v2x + v2y * v2y) ** 0.5
                    if mag1 > 1e-4 and mag2 > 1e-4:
                        cos_angle = (v1x * v2x + v1y * v2y) / (mag1 * mag2)
                        if cos_angle < -0.25:  # Heading back the way we just came!
                            s -= (abs(cos_angle) * 1.2)
                        elif cos_angle > 0.35:  # Smooth forward progression bonus
                            s += 0.35
            return s

        for cat in categories:
            matching = [p for p in pool if p.category == cat and p.place_id not in used]
            if matching:
                matching.sort(key=score, reverse=True)
                return matching[0]

        remaining = [p for p in pool if p.place_id not in used]
        if remaining:
            remaining.sort(key=score, reverse=True)
            return remaining[0]
        return pool[0] if pool else None

    def _pick_backups(
        self,
        primary: PlaceCandidate,
        pool: list[PlaceCandidate],
        tmpl: SlotTemplate,
        exclude: set[str],
        needed: int = 2,
        corridor_target: tuple[float, float] | None = None,
    ) -> list[BackupOption]:
        if needed <= 0:
            return []
        allowed_cats = {tmpl.category} | set(tmpl.fallback_categories)
        candidates = [p for p in pool if p.place_id not in exclude and p.category in allowed_cats]
        if len(candidates) < needed:
            candidates.extend([p for p in pool if p.place_id not in exclude and p not in candidates])

        # Prefer nearby corridor-aligned alternatives so swapping a backup keeps the route linear!
        def backup_score(p: PlaceCandidate) -> float:
            s = (
                (0.6 if (not primary.indoor and p.indoor) else 0.0)
                + (0.5 if p.category == tmpl.category else 0.0)
                + p.social_buzz_score * 0.8
                + ((p.rating or 4.2) / 5.0)
                - haversine_km(primary.lat, primary.lon, p.lat, p.lon) * 0.35
            )
            if corridor_target is not None:
                s -= haversine_km(corridor_target[0], corridor_target[1], p.lat, p.lon) * 0.15
            return s

        candidates.sort(key=backup_score, reverse=True)

        backups: list[BackupOption] = []
        for idx, alt in enumerate(candidates[:needed]):
            dist = round(haversine_km(primary.lat, primary.lon, alt.lat, alt.lon), 2)
            backups.append(
                BackupOption(
                    place=alt,
                    reason=_backup_reason(primary, alt, idx),
                    distance_from_primary_km=dist,
                    extra_minutes=max(2, int(round(dist * 3.5))),
                )
            )
        return backups
