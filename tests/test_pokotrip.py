"""Tests for PokoTrip provenance store, linear route optimizer, multi-agent crew, and FastAPI endpoints."""

from __future__ import annotations

from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from pokotrip.agents.navigator import evaluate_day_linearity, optimize_day_linear_flow, project_slots_to_island
from pokotrip.agents.orchestrator import TripOrchestrator
from pokotrip.api import create_app
from pokotrip.config import Settings
from pokotrip.models import AgendaSlot, DayPlan, PlaceCandidate, TripRequest
from pokotrip.seed_trips import build_showcase_trips
from pokotrip.store import TripStore
from pokotrip.tools.http_utils import is_safe_public_http_url
from pokotrip.tools.media_scout import build_fallback_photo_spots, classify_photo_kind


def _mk_place(pid: str, cat: str, lat: float, lon: float) -> PlaceCandidate:
    return PlaceCandidate(
        place_id=pid,
        name=f"Place {pid}",
        category=cat,  # type: ignore[arg-type]
        lat=lat,
        lon=lon,
        rating=4.6,
    )


def test_linear_optimizer_fixes_backtracking_zigzag() -> None:
    """Swapping adjacent coffee <-> activity should remove a North->South->North->South zigzag."""
    # Intentionally zigzagged: North(11.96) -> South(11.92) -> Mid-North(11.95) -> Far-South(11.91)
    s1 = AgendaSlot(
        slot_id="s1", day=1, order=1, start_time="08:00", end_time="09:00",
        label="Ăn sáng", category="breakfast", time_of_day="morning",
        primary=_mk_place("p1", "breakfast", 11.960, 108.450), why_picked="ok",
    )
    s2 = AgendaSlot(
        slot_id="s2", day=1, order=2, start_time="09:15", end_time="10:15",
        label="Cà phê", category="coffee", time_of_day="morning",
        primary=_mk_place("p2", "coffee", 11.925, 108.450), why_picked="ok",
    )
    s3 = AgendaSlot(
        slot_id="s3", day=1, order=3, start_time="10:30", end_time="11:45",
        label="Tham quan", category="activity", time_of_day="midday",
        primary=_mk_place("p3", "activity", 11.950, 108.450), why_picked="ok",
    )
    s4 = AgendaSlot(
        slot_id="s4", day=1, order=4, start_time="12:00", end_time="13:30",
        label="Ăn trưa", category="lunch", time_of_day="midday",
        primary=_mk_place("p4", "lunch", 11.915, 108.450), why_picked="ok",
    )

    day = DayPlan(day=1, title="Test Day", theme_summary="Test", slots=[s1, s2, s3, s4])
    evaluate_day_linearity(day)
    before_score = day.linearity_score

    swaps = optimize_day_linear_flow(day)
    evaluate_day_linearity(day)

    assert swaps >= 1
    assert day.linearity_score > before_score
    # Now latitudes strictly sweep monotonically North -> South!
    lats = [s.primary.lat for s in day.slots]
    assert lats == sorted(lats, reverse=True)
    # Clock schedule order remains monotonic
    assert [s.start_time for s in day.slots] == ["08:00", "09:15", "10:30", "12:00"]


def test_showcase_trips_have_high_linearity_and_backups() -> None:
    trips = build_showcase_trips()
    assert len(trips) == 4
    by_id = {t.trip_id: t for t in trips}
    assert "truong-chau-malo-1d" in by_id
    # Cheung Chau must-try checklist includes Malo / Mango Mochi linked to an actual slot!
    cc_must = by_id["truong-chau-malo-1d"].must_try
    assert any("Malo" in m.name and m.matched_slot_id is not None for m in cc_must)
    for trip in trips:
        assert trip.days
        assert len(trip.must_try) >= 4
        assert len(trip.souvenirs) >= 3
        for day in trip.days:
            assert day.linearity_score >= 70, f"{trip.trip_id} day {day.day} too zigzaggy: {day.linearity_score}"
            assert day.total_distance_km > 0
            for slot in day.slots:
                assert -0.9 <= slot.island_x <= 0.9
                assert -0.9 <= slot.island_z <= 0.9
                assert len(slot.backups) >= 1
                assert len(slot.primary.photos) >= 1, f"{trip.trip_id} {slot.slot_id} missing real photos"
                assert len(slot.primary.photo_spots) >= 1, f"{trip.trip_id} {slot.slot_id} missing photo spots"


@pytest.mark.asyncio
async def test_orchestrator_offline_creates_verified_linear_trip(tmp_path: Path) -> None:
    settings = Settings(pokotrip_db_path=str(tmp_path / "test.sqlite3"))
    store = TripStore(settings.db_path)
    orch = TripOrchestrator(settings, store)

    events = []

    async def collect(ev):
        events.append(ev)

    req = TripRequest(
        destination="Đà Lạt",
        days=2,
        group_size=4,
        travel_focus="foodie",
        start_mode="cloud_hunting",
        start_time="04:30",
        pinned_must_try=["bánh căn", "lẩu gà lá é"],
        cafe_style="view",
        cuisine_prefs=["local", "bbq_seafood"],
        stay_style="homestay",
        pace="balanced",
        transport="scooter",
    )
    trip = await orch.plan_trip(req, on_event=collect, use_live_network=False)

    assert trip.destination == "Đà Lạt"
    assert trip.group_size == 4
    assert trip.days[0].slots[0].category == "cloud_hunting"
    assert trip.days[0].slots[0].leave_prev_at == "04:30"
    assert trip.days[0].slots[0].time_of_day == "dawn"
    assert trip.days[0].slots[0].what_next_note != ""
    # Ensure every slot's start time moves strictly forward without overlapping the previous slot
    for d in trip.days:
        for i in range(1, len(d.slots)):
            assert d.slots[i].start_time >= d.slots[i - 1].end_time
    assert trip.practical_guide is not None
    assert len(trip.practical_guide.stay_options) >= 2
    assert "2 xe máy" in trip.practical_guide.rental_guide.recommended_vehicle
    assert trip.practical_guide.cost_breakdown.group_size == 4
    assert len(trip.days) == 2
    assert len(events) >= 5
    assert store.get_trip(trip.trip_id) is not None
    # Every chosen primary ID must exist in provenance store, and food/cafe slots have combos for 4 people
    candidates = store.get_candidates(trip.trip_id)
    combos_found = 0
    for d in trip.days:
        for s in d.slots:
            assert s.primary.place_id in candidates
            if s.recommended_combo:
                assert "4 người" in s.recommended_combo.title
                combos_found += 1
    assert combos_found >= 4


def test_api_list_get_and_live_backup_swap(tmp_path: Path) -> None:
    settings = Settings(pokotrip_db_path=str(tmp_path / "api.sqlite3"))
    app = create_app(settings)
    client = TestClient(app)

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    trips_resp = client.get("/api/trips")
    assert trips_resp.status_code == 200
    trips = trips_resp.json()["trips"]
    assert len(trips) >= 3

    trip_id = "da-lat-cozy-2d"
    detail = client.get(f"/api/trips/{trip_id}").json()
    slot0 = detail["days"][0]["slots"][0]
    original_primary_id = slot0["primary"]["place_id"]
    backup_id = slot0["backups"][0]["place"]["place_id"]

    swap_resp = client.post(
        f"/api/trips/{trip_id}/swap",
        json={"day": 1, "slot_id": slot0["slot_id"], "backup_place_id": backup_id},
    )
    assert swap_resp.status_code == 200
    updated = swap_resp.json()
    updated_slot0 = updated["days"][0]["slots"][0]
    assert updated_slot0["primary"]["place_id"] == backup_id
    # Original primary becomes the new backup so user can always swap back!
    assert any(b["place"]["place_id"] == original_primary_id for b in updated_slot0["backups"])


def test_photo_kind_classification_and_ssrf_guard(tmp_path: Path) -> None:
    assert classify_photo_kind("Tiệm cà phê Túi Mơ To thực đơn bảng giá", "https://example.com/a.jpg") == "menu"
    assert classify_photo_kind("Khung cảnh Túi Mơ To check-in nhà kính", "https://example.com/b.jpg") == "checkin"
    assert classify_photo_kind("Food at Bánh căn Lệ", "https://example.com/food.jpg") == "food"
    assert classify_photo_kind("The interior of Okkio", "https://example.com/okkio-interior.jpg") == "space"

    # SSRF guard blocks loopback, private LAN, and non-HTTP schemes
    assert not is_safe_public_http_url("http://127.0.0.1:8000/secret")
    assert not is_safe_public_http_url("http://localhost/admin")
    assert not is_safe_public_http_url("http://169.254.169.254/latest/meta-data/")
    assert not is_safe_public_http_url("http://192.168.1.1/router")
    assert not is_safe_public_http_url("file:///etc/passwd")

    settings = Settings(pokotrip_db_path=str(tmp_path / "proxy.sqlite3"))
    app = create_app(settings)
    client = TestClient(app)
    bad_proxy = client.get("/api/image-proxy", params={"url": "http://127.0.0.1:8000/api/health"})
    assert bad_proxy.status_code == 400

    # Fallback photo spots always yield helpful venue-tailored tips
    cafe = _mk_place("c1", "coffee", 11.95, 108.45)
    spots = build_fallback_photo_spots(cafe)
    assert len(spots) >= 2
    assert all(sp.title and sp.angle_tip for sp in spots)
