"""Strict Pydantic domain models for PokoTrip.

Design principle (provenance by construction):
Every real place fetched from OpenStreetMap, Google Places, or Social Search is stored
as a PlaceCandidate with a stable `place_id`, verified coordinates, and real URLs.
Agents reference candidates by `place_id` so LLMs cannot fabricate coordinates or links.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal
from pydantic import BaseModel, Field


SlotCategory = Literal[
    "cloud_hunting",
    "breakfast",
    "coffee",
    "activity",
    "lunch",
    "afternoon_cafe",
    "sunset",
    "dinner",
    "nightlife",
]

TimeOfDay = Literal["dawn", "morning", "midday", "afternoon", "sunset", "night"]

StartScheduleMode = Literal["cloud_hunting", "sunrise", "standard", "late_chill", "evening_tour"]

TravelFocus = Literal["balanced", "photo", "foodie", "explore"]

TrustTier = Literal["verified_map_and_social", "verified_map", "social_lead"]

TravelMode = Literal["auto", "walk", "scooter", "taxi", "car", "transit"]

IslandTheme = Literal["highland_pine", "sunny_street", "sakura_town", "coastal_breeze"]

CafeStyle = Literal["view", "quality", "both"]

StayStyle = Literal["any", "none", "homestay", "hotel", "resort", "budget"]

BudgetTier = Literal["flexible", "budget", "moderate", "treat", "custom"]

PhotoKind = Literal["space", "food", "menu", "checkin"]


class PlacePhoto(BaseModel):
    url: str
    kind: PhotoKind = "space"
    caption: str = ""
    source_name: str = ""
    source_url: str = ""


class PhotoSpot(BaseModel):
    title: str               # e.g. "Góc nhà kính giữa vườn cúc họa mi"
    angle_tip: str           # Where to stand & framing tip
    best_light: str = ""     # e.g. "07:30–09:00 nắng sớm hoặc 16:45 đèn vàng"


class ReviewHighlight(BaseModel):
    author: str = "Review thực tế"
    source: Literal["google_maps", "review_web", "tiktok", "curated"] = "review_web"
    rating: float | None = Field(default=None, ge=0.0, le=5.0)
    text: str
    url: str = ""


class MenuComboSuggestion(BaseModel):
    title: str               # e.g. "Combo chuẩn cho 2 người"
    items: list[str] = Field(default_factory=list)
    estimated_total_vnd: str = ""
    per_person_vnd: str = ""
    note: str = ""


class StayOption(BaseModel):
    name: str
    area: str                # e.g. "Phường 1 – gần Hồ Xuân Hương"
    style: StayStyle = "homestay"
    price_per_night_vnd: str
    why_fit: str
    maps_url: str = ""
    rating: float | None = None


class RentalGuide(BaseModel):
    recommended_vehicle: str
    price_per_day_vnd: str
    fuel_or_transit_note: str
    per_person_per_day_vnd: str
    tips: list[str] = Field(default_factory=list)


class CostBreakdown(BaseModel):
    group_size: int = 2
    nights: int = 1
    stay_per_person_vnd: str
    transport_per_person_vnd: str
    food_cafe_per_person_vnd: str
    tickets_misc_per_person_vnd: str
    total_per_person_vnd: str
    total_group_vnd: str


class MustTryItem(BaseModel):
    item_id: str
    emoji: str = "✨"
    name: str
    kind: Literal["food", "drink", "experience", "souvenir"] = "food"
    why_famous: str
    best_time: str = "Bất kỳ lúc nào"
    price_hint: str = ""
    matched_slot_id: str | None = None
    matched_place_name: str = ""
    maps_url: str = ""
    source: Literal["curated", "duckduckgo"] = "curated"


class SouvenirItem(BaseModel):
    item_id: str
    emoji: str = "🎁"
    name: str
    category: Literal["food_gift", "craft", "lifestyle"] = "food_gift"
    where_to_buy: str
    price_range_vnd: str
    packing_tip: str = ""
    maps_url: str = ""


class TripPracticalGuide(BaseModel):
    best_area_summary: str
    stay_options: list[StayOption] = Field(default_factory=list)
    rental_guide: RentalGuide
    cost_breakdown: CostBreakdown


class GeoCenter(BaseModel):
    destination: str
    display_name: str
    lat: float
    lon: float
    country_code: str = "vn"
    bbox: list[float] = Field(default_factory=list)  # [south, north, west, east]


class SocialSignal(BaseModel):
    platform: Literal["tiktok", "threads", "instagram", "google_maps", "web"] = "tiktok"
    title: str
    snippet: str = ""
    url: str = ""
    buzz_tags: list[str] = Field(default_factory=list)
    viral_score: float = Field(default=0.5, ge=0.0, le=1.0)


class PlaceCandidate(BaseModel):
    place_id: str
    name: str
    category: SlotCategory
    lat: float
    lon: float
    address: str = ""
    rating: float | None = Field(default=None, ge=0.0, le=5.0)
    review_count: int | None = Field(default=None, ge=0)
    price_level: str = "$$"  # $, $$, $$$
    estimated_cost_vnd: str = "60k–150k"
    opening_hours: str = ""
    signature_items: list[str] = Field(default_factory=list)
    vibe_tags: list[str] = Field(default_factory=list)
    source: Literal["osm", "google_places", "social_web", "curated"] = "osm"
    trust_tier: TrustTier = "verified_map"
    social_buzz_score: float = Field(default=0.0, ge=0.0, le=1.0)
    social_reason: str = ""
    social_signals: list[SocialSignal] = Field(default_factory=list)
    photos: list[PlacePhoto] = Field(default_factory=list)
    photo_spots: list[PhotoSpot] = Field(default_factory=list)
    review_highlights: list[ReviewHighlight] = Field(default_factory=list)
    maps_url: str = ""
    website: str = ""
    indoor: bool = True

    def model_post_init(self, __context: object) -> None:
        if not self.maps_url:
            q = f"{self.lat:.6f},{self.lon:.6f}"
            self.maps_url = f"https://www.google.com/maps/search/?api=1&query={q}"


class BackupOption(BaseModel):
    place: PlaceCandidate
    reason: str  # e.g., "Trời mưa vẫn chill", "Quán chính đông thì ghé đây", "Tiết kiệm hơn"
    distance_from_primary_km: float = 0.0
    extra_minutes: int = 0


class RouteLeg(BaseModel):
    from_place_id: str
    to_place_id: str
    from_name: str
    to_name: str
    distance_km: float
    duration_min: int
    mode: TravelMode = "scooter"
    tip: str = ""
    directions_url: str = ""
    polyline: list[list[float]] = Field(default_factory=list)  # [[lat, lon], ...]
    source: Literal["osrm", "haversine"] = "haversine"


class AgendaSlot(BaseModel):
    slot_id: str
    day: int
    order: int
    start_time: str  # "04:55"
    end_time: str    # "06:30"
    leave_prev_at: str = ""   # e.g. "04:30" (exact time to depart from hotel / previous stop)
    stay_duration_min: int = 75
    label: str       # "Săn mây sớm"
    category: SlotCategory
    time_of_day: TimeOfDay
    primary: PlaceCandidate
    why_picked: str
    insider_tip: str = ""
    what_next_note: str = ""  # e.g. "Xong lúc 06:30: chạy thẳng 12 phút xuống Túi Mơ To uống cà phê nóng!"
    recommended_combo: MenuComboSuggestion | None = None
    backups: list[BackupOption] = Field(default_factory=list)
    route_to_next: RouteLeg | None = None
    # Normalized 2D island coordinates in [-1, 1] computed from real lat/lon!
    island_x: float = 0.0
    island_z: float = 0.0


class DayPlan(BaseModel):
    day: int
    title: str
    theme_summary: str
    total_distance_km: float = 0.0
    linearity_score: int = 90  # 0-100: how smooth & non-backtracking the route is
    route_flow_summary: str = "Lộ trình tuyến tính gọn gàng, không vòng ngược"
    estimated_budget: str = ""
    slots: list[AgendaSlot] = Field(default_factory=list)


class AgentEvent(BaseModel):
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    agent: str        # "Mochi", "Bento", "Kuro", "Pip", "Tama"
    role: str         # "Social Scout", "Map Scout", "Verifier", "Planner", "Navigator"
    emoji: str = "🐾"
    phase: str        # "scout", "verify", "plan", "route", "done"
    message: str
    detail: dict[str, object] = Field(default_factory=dict)


class TripRequest(BaseModel):
    destination: str = Field(..., min_length=2, max_length=120)
    days: int = Field(default=2, ge=1, le=14)
    group_size: int = Field(default=2, ge=1, le=30)
    travel_focus: TravelFocus = "balanced"
    start_mode: StartScheduleMode = "standard"
    start_time: str = "07:30"  # HH:MM e.g. "04:30", "05:00", "07:30", "09:30"
    pinned_must_try: list[str] = Field(default_factory=list)
    vibes: list[str] = Field(
        default_factory=lambda: ["hot_tiktok", "cozy_cafe", "local_food"]
    )
    cafe_style: CafeStyle = "both"
    cuisine_prefs: list[str] = Field(
        default_factory=lambda: ["local", "noodle_soup"]
    )
    stay_style: StayStyle = "any"
    budget: BudgetTier = "flexible"
    custom_budget_vnd: str = Field(default="", max_length=60)
    pace: Literal["chill", "balanced", "packed"] = "balanced"
    transport: TravelMode = "auto"
    custom_notes: str = Field(default="", max_length=300)


class TripAgenda(BaseModel):
    trip_id: str
    title: str
    subtitle: str
    destination: str
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    center: GeoCenter
    island_theme: IslandTheme = "sunny_street"
    group_size: int = 2
    travel_focus: TravelFocus = "balanced"
    start_mode: StartScheduleMode = "standard"
    start_time: str = "07:30"
    cafe_style: CafeStyle = "both"
    cuisine_prefs: list[str] = Field(default_factory=list)
    stay_style: StayStyle = "homestay"
    custom_notes: str = ""
    vibes: list[str] = Field(default_factory=list)
    budget: str = "moderate"
    transport: TravelMode = "scooter"
    must_try: list[MustTryItem] = Field(default_factory=list)
    souvenirs: list[SouvenirItem] = Field(default_factory=list)
    practical_guide: TripPracticalGuide | None = None
    days: list[DayPlan] = Field(default_factory=list)
    crew_log: list[AgentEvent] = Field(default_factory=list)
    data_sources: list[str] = Field(default_factory=list)
    llm_provider_used: str = "deterministic"


class SwapSlotRequest(BaseModel):
    day: int
    slot_id: str
    backup_place_id: str
