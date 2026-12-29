"""Tama (Navigator) — enforces linear non-backtracking route flow, computes OSRM legs & 3D island coords."""

from __future__ import annotations

import asyncio
import math

from pokotrip.agents.base import BaseCrewAgent
from pokotrip.config import Settings
from pokotrip.models import AgendaSlot, DayPlan, TravelMode
from pokotrip.tools.routing import compute_route_leg, haversine_km

# Adjacent category pairs whose chronological order can safely swap to remove a geographic U-turn
SWAPPABLE_ADJACENT_PAIRS: set[frozenset[str]] = {
    frozenset({"coffee", "activity"}),
    frozenset({"afternoon_cafe", "activity"}),
    frozenset({"afternoon_cafe", "sunset"}),
    frozenset({"dinner", "nightlife"}),
}


def _path_cost_and_backtracks(slots: list[AgendaSlot]) -> tuple[float, int, int]:
    """Measure total straight-line distance, acute backtrack turns (>115 deg), and linearity score (0-100)."""
    if len(slots) <= 1:
        return 0.0, 0, 100

    total_km = 0.0
    backtracks = 0
    angle_penalties = 0.0

    for i in range(len(slots) - 1):
        a, b = slots[i].primary, slots[i + 1].primary
        total_km += haversine_km(a.lat, a.lon, b.lat, b.lon)

    for i in range(1, len(slots) - 1):
        p0, p1, p2 = slots[i - 1].primary, slots[i].primary, slots[i + 1].primary
        v1x, v1y = p1.lon - p0.lon, p1.lat - p0.lat
        v2x, v2y = p2.lon - p1.lon, p2.lat - p1.lat
        m1 = math.hypot(v1x, v1y)
        m2 = math.hypot(v2x, v2y)
        if m1 > 1e-4 and m2 > 1e-4:
            cos_t = max(-1.0, min(1.0, (v1x * v2x + v1y * v2y) / (m1 * m2)))
            if cos_t < -0.42:  # >115 degrees sharp reversal
                backtracks += 1
                angle_penalties += (abs(cos_t) - 0.3) * 18.0
            elif cos_t < 0.0:
                angle_penalties += abs(cos_t) * 6.0

    direct_span = haversine_km(
        slots[0].primary.lat,
        slots[0].primary.lon,
        slots[-1].primary.lat,
        slots[-1].primary.lon,
    )
    # Compact neighborhood loop (small total km) is also great even if start & end are close
    detour_penalty = 0.0
    if total_km > 3.0 and direct_span > 0.3:
        ratio = total_km / max(direct_span, 0.5)
        if ratio > 1.8:
            detour_penalty = min(22.0, (ratio - 1.8) * 6.5)

    score = int(round(max(45.0, min(100.0, 100.0 - angle_penalties - detour_penalty))))
    return total_km, backtracks, score


def _cardinal_flow_label(slots: list[AgendaSlot]) -> str:
    if len(slots) < 2:
        return "Cụm đi bộ siêu gọn"
    dlat = slots[-1].primary.lat - slots[0].primary.lat
    dlon = slots[-1].primary.lon - slots[0].primary.lon
    if math.hypot(dlat, dlon) < 0.005:
        return "Vòng cung gọn trong khu trung tâm"
    ns = "Bắc → Nam" if dlat < -0.003 else "Nam → Bắc" if dlat > 0.003 else ""
    ew = "Tây → Đông" if dlon > 0.003 else "Đông → Tây" if dlon < -0.003 else ""
    if ns and ew:
        return f"Tuyến chéo {ns}, {ew}"
    return f"Tuyến thẳng {ns or ew}"


def optimize_day_linear_flow(day: DayPlan) -> int:
    """Eliminate unnecessary zigzags by reordering compatible adjacent slots (e.g. coffee <-> activity)
    while keeping time windows and meal order natural. Returns number of swaps applied."""
    swaps = 0
    slots = day.slots
    if len(slots) < 3:
        return 0

    for _ in range(3):
        improved = False
        base_km, base_bt, _ = _path_cost_and_backtracks(slots)
        base_obj = base_km + base_bt * 1.4

        for i in range(len(slots) - 1):
            pair = frozenset({slots[i].category, slots[i + 1].category})
            if pair not in SWAPPABLE_ADJACENT_PAIRS:
                continue

            # Test swapping the venues/details between slot i and i+1 while keeping clock schedule clean
            trial = list(slots)
            trial[i], trial[i + 1] = trial[i + 1], trial[i]
            new_km, new_bt, _ = _path_cost_and_backtracks(trial)
            new_obj = new_km + new_bt * 1.4

            if new_obj + 0.15 < base_obj:
                # Preserve chronological start_time / end_time / time_of_day / order on the swapped slots
                t_a = (slots[i].start_time, slots[i].end_time, slots[i].time_of_day, slots[i].order)
                t_b = (slots[i + 1].start_time, slots[i + 1].end_time, slots[i + 1].time_of_day, slots[i + 1].order)
                slots[i], slots[i + 1] = slots[i + 1], slots[i]
                slots[i].start_time, slots[i].end_time, slots[i].time_of_day, slots[i].order = t_a
                slots[i + 1].start_time, slots[i + 1].end_time, slots[i + 1].time_of_day, slots[i + 1].order = t_b
                swaps += 1
                improved = True
                break
        if not improved:
            break

    return swaps


def evaluate_day_linearity(day: DayPlan) -> None:
    _, backtracks, score = _path_cost_and_backtracks(day.slots)
    day.linearity_score = score
    direction = _cardinal_flow_label(day.slots)
    if backtracks == 0:
        day.route_flow_summary = f"{direction} · {score}% tuyến tính · Không vòng ngược"
    else:
        day.route_flow_summary = f"{direction} · {score}% tuyến tính · Gọn theo cụm khu vực"


def project_slots_to_island(days: list[DayPlan]) -> None:
    """Normalize real lat/lon of all stops into [-0.78, 0.78] island coordinates (keeping real geography!)."""
    all_slots = [slot for day in days for slot in day.slots]
    if not all_slots:
        return

    lats = [s.primary.lat for s in all_slots]
    lons = [s.primary.lon for s in all_slots]
    min_lat, max_lat = min(lats), max(lats)
    min_lon, max_lon = min(lons), max(lons)

    span_lat = max(max_lat - min_lat, 0.008)
    span_lon = max(max_lon - min_lon, 0.008)
    mid_lat = (min_lat + max_lat) / 2.0
    mid_lon = (min_lon + max_lon) / 2.0

    for slot in all_slots:
        nx = ((slot.primary.lon - mid_lon) / (span_lon / 2.0)) * 0.72
        nz = -((slot.primary.lat - mid_lat) / (span_lat / 2.0)) * 0.72
        slot.island_x = round(max(-0.82, min(0.82, nx)), 4)
        slot.island_z = round(max(-0.82, min(0.82, nz)), 4)

    # Gentle repulsion pass so buildings never overlap visually on the 3D island
    for _ in range(12):
        for i in range(len(all_slots)):
            for j in range(i + 1, len(all_slots)):
                a, b = all_slots[i], all_slots[j]
                dx = b.island_x - a.island_x
                dz = b.island_z - a.island_z
                dist_sq = dx * dx + dz * dz
                min_dist = 0.24
                if dist_sq < min_dist * min_dist:
                    dist = max(dist_sq**0.5, 0.001)
                    push = (min_dist - dist) * 0.52
                    ux, uz = (dx / dist, dz / dist) if dist > 0.002 else (0.7, 0.7)
                    a.island_x = round(max(-0.84, min(0.84, a.island_x - ux * push)), 4)
                    a.island_z = round(max(-0.84, min(0.84, a.island_z - uz * push)), 4)
                    b.island_x = round(max(-0.84, min(0.84, b.island_x + ux * push)), 4)
                    b.island_z = round(max(-0.84, min(0.84, b.island_z + uz * push)), 4)


def _parse_hhmm(hhmm: str, fallback: int = 450) -> int:
    try:
        h, m = hhmm.strip().split(":")
        return int(h) * 60 + int(m)
    except Exception:
        return fallback


def _fmt_hhmm(total_min: int) -> str:
    total_min = total_min % (24 * 60)
    return f"{total_min // 60:02d}:{total_min % 60:02d}"


def _time_of_day_for_minute(m: int, category: str) -> str:
    if category == "cloud_hunting" or m < 6 * 60 + 25:
        return "dawn"
    if m < 10 * 60 + 30:
        return "morning"
    if m < 14 * 60:
        return "midday"
    if m < 16 * 60 + 20:
        return "afternoon"
    if m < 18 * 60 + 20:
        return "sunset"
    return "night"


def sync_day_clock_schedule(day: DayPlan, day_depart_hhmm: str | None = None) -> None:
    """Synchronize every slot's exact departure time, arrival/end time, and 'what next' transition note
    using the real travel durations between consecutive stops so clock times never collide."""
    if not day.slots:
        return

    first = day.slots[0]
    if day_depart_hhmm:
        depart_min = _parse_hhmm(day_depart_hhmm, _parse_hhmm(first.start_time, 450))
        lead_min = 25 if first.category == "cloud_hunting" else 10
        cur_start = depart_min + lead_min
        first.leave_prev_at = _fmt_hhmm(depart_min)
    else:
        cur_start = _parse_hhmm(first.start_time, 450)
        lead_min = 25 if first.category == "cloud_hunting" else 10
        first.leave_prev_at = _fmt_hhmm(max(0, cur_start - lead_min))

    min_window_by_cat = {
        "lunch": 11 * 60 + 30,
        "afternoon_cafe": 14 * 60 + 15,
        "sunset": 16 * 60 + 30,
        "dinner": 18 * 60 + 15,
        "nightlife": 20 * 60 + 30,
    }

    for idx, slot in enumerate(day.slots):
        stay = max(45, slot.stay_duration_min or 70)
        if idx > 0:
            prev = day.slots[idx - 1]
            prev_end = _parse_hhmm(prev.end_time)
            travel_min = prev.route_to_next.duration_min if prev.route_to_next else 10
            earliest_arrive = prev_end + travel_min + 5  # +5 min parking/prep buffer
            natural_floor = min_window_by_cat.get(slot.category, 0)
            cur_start = max(earliest_arrive, natural_floor)
            # Round cleanly to nearest 5 minutes for human-readable itineraries
            cur_start = ((cur_start + 4) // 5) * 5
            leave_min = max(prev_end, cur_start - travel_min - 5)
            slot.leave_prev_at = _fmt_hhmm(leave_min)

        cur_end = cur_start + stay
        slot.start_time = _fmt_hhmm(cur_start)
        slot.end_time = _fmt_hhmm(cur_end)
        slot.time_of_day = _time_of_day_for_minute(cur_start, slot.category)  # type: ignore[assignment]

    # Populate actionable "Xong chặng này làm gì tiếp?" notes
    for idx, slot in enumerate(day.slots):
        if idx < len(day.slots) - 1:
            nxt = day.slots[idx + 1]
            leg = slot.route_to_next
            gap_min = _parse_hhmm(nxt.start_time) - _parse_hhmm(slot.end_time)
            move_str = (
                f"{leg.duration_min} phút ({leg.distance_km} km)"
                if leg
                else "khoảng 10 phút"
            )
            if gap_min >= 50:
                slot.what_next_note = (
                    f"Xong lúc {slot.end_time}: có ~{gap_min}p trống để về phòng nghỉ/thay đồ nhẹ, "
                    f"rồi {nxt.leave_prev_at} xuất phát ({move_str}) sang {nxt.primary.name}!"
                )
            else:
                slot.what_next_note = (
                    f"Xong lúc {slot.end_time}: đi thẳng {move_str} sang {nxt.primary.name} "
                    f"(tới lúc {nxt.start_time} cho chặng {nxt.label.lower()})."
                )
        else:
            slot.what_next_note = (
                f"Kết thúc ngày lúc {slot.end_time}: thong thả về phòng nghỉ ngơi nạp pin cho hành trình kế tiếp!"
            )


class NavigatorAgent(BaseCrewAgent):
    name = "Tama"
    role = "Route Navigator"
    emoji = "🧭"

    async def run(
        self,
        days: list[DayPlan],
        transport: TravelMode,
        settings: Settings,
        use_live_osrm: bool = True,
        day1_start_time: str | None = None,
    ) -> list[DayPlan]:
        await self.say(
            "route",
            "Đang nắn lộ trình tuyến tính, tính OSRM và đồng bộ mốc giờ xuất phát từng chặng...",
        )

        osrm_hits = 0
        total_legs = 0
        total_swaps = 0

        for idx_day, day in enumerate(days):
            total_swaps += optimize_day_linear_flow(day)
            evaluate_day_linearity(day)

            coros = []
            for idx in range(len(day.slots) - 1):
                coros.append(
                    compute_route_leg(
                        day.slots[idx].primary,
                        day.slots[idx + 1].primary,
                        transport,
                        settings,
                        use_live_osrm=use_live_osrm,
                    )
                )
            legs = await asyncio.gather(*coros) if coros else []
            total_km = 0.0
            for idx, leg in enumerate(legs):
                day.slots[idx].route_to_next = leg
                total_km += leg.distance_km
                total_legs += 1
                if leg.source == "osrm":
                    osrm_hits += 1
            if day.slots:
                day.slots[-1].route_to_next = None
            day.total_distance_km = round(total_km, 2)
            sync_day_clock_schedule(day, day_depart_hhmm=day1_start_time if idx_day == 0 else None)

        project_slots_to_island(days)

        avg_lin = int(round(sum(d.linearity_score for d in days) / max(len(days), 1)))
        await self.say(
            "route",
            f"Lộ trình đạt {avg_lin}% độ tuyến tính (nắn {total_swaps} điểm tránh vòng ngược), nối xong {total_legs} chặng ({osrm_hits} OSRM thực tế)!",
            {"total_legs": total_legs, "osrm_legs": osrm_hits, "avg_linearity": avg_lin},
        )
        return days
