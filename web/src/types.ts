export type SlotCategory =
  | "cloud_hunting"
  | "breakfast"
  | "coffee"
  | "activity"
  | "lunch"
  | "afternoon_cafe"
  | "sunset"
  | "dinner"
  | "nightlife";

export type TimeOfDay = "dawn" | "morning" | "midday" | "afternoon" | "sunset" | "night";
export type StartScheduleMode = "cloud_hunting" | "sunrise" | "standard" | "late_chill" | "evening_tour";
export type TravelFocus = "balanced" | "photo" | "foodie" | "explore";

export interface MustTryItem {
  item_id: string;
  emoji: string;
  name: string;
  kind: "food" | "drink" | "experience" | "souvenir";
  why_famous: string;
  best_time: string;
  price_hint: string;
  matched_slot_id: string | null;
  matched_place_name: string;
  maps_url: string;
  source: "curated" | "duckduckgo";
}
export type TravelMode = "auto" | "walk" | "scooter" | "taxi" | "car" | "transit";
export type IslandTheme = "highland_pine" | "sunny_street" | "sakura_town" | "coastal_breeze";
export type CafeStyle = "view" | "quality" | "both";
export type StayStyle = "any" | "none" | "homestay" | "hotel" | "resort" | "budget";
export type BudgetTier = "flexible" | "budget" | "moderate" | "treat" | "custom";
export type PhotoKind = "space" | "food" | "menu" | "checkin";

export interface PlacePhoto {
  url: string;
  kind: PhotoKind;
  caption: string;
  source_name: string;
  source_url: string;
}

export interface PhotoSpot {
  title: string;
  angle_tip: string;
  best_light: string;
}

export interface ReviewHighlight {
  author: string;
  source: "google_maps" | "review_web" | "tiktok" | "curated";
  rating: number | null;
  text: string;
  url: string;
}

export interface MenuComboSuggestion {
  title: string;
  items: string[];
  estimated_total_vnd: string;
  per_person_vnd: string;
  note: string;
}

export interface StayOption {
  name: string;
  area: string;
  style: StayStyle;
  price_per_night_vnd: string;
  why_fit: string;
  maps_url: string;
  rating: number | null;
}

export interface RentalGuide {
  recommended_vehicle: string;
  price_per_day_vnd: string;
  fuel_or_transit_note: string;
  per_person_per_day_vnd: string;
  tips: string[];
}

export interface CostBreakdown {
  group_size: number;
  nights: number;
  stay_per_person_vnd: string;
  transport_per_person_vnd: string;
  food_cafe_per_person_vnd: string;
  tickets_misc_per_person_vnd: string;
  total_per_person_vnd: string;
  total_group_vnd: string;
}

export interface SouvenirItem {
  item_id: string;
  emoji: string;
  name: string;
  category: "food_gift" | "craft" | "lifestyle";
  where_to_buy: string;
  price_range_vnd: string;
  packing_tip: string;
  maps_url: string;
}

export interface TripPracticalGuide {
  best_area_summary: string;
  stay_options: StayOption[];
  rental_guide: RentalGuide;
  cost_breakdown: CostBreakdown;
}

export interface GeoCenter {
  destination: string;
  display_name: string;
  lat: number;
  lon: number;
  country_code: string;
  bbox: number[];
}

export interface SocialSignal {
  platform: "tiktok" | "threads" | "instagram" | "google_maps" | "web";
  title: string;
  snippet: string;
  url: string;
  buzz_tags: string[];
  viral_score: number;
}

export interface PlaceCandidate {
  place_id: string;
  name: string;
  category: SlotCategory;
  lat: number;
  lon: number;
  address: string;
  rating: number | null;
  review_count: number | null;
  price_level: string;
  estimated_cost_vnd: string;
  opening_hours: string;
  signature_items: string[];
  vibe_tags: string[];
  source: string;
  trust_tier: "verified_map_and_social" | "verified_map" | "social_lead";
  social_buzz_score: number;
  social_reason: string;
  social_signals: SocialSignal[];
  photos?: PlacePhoto[];
  photo_spots?: PhotoSpot[];
  review_highlights?: ReviewHighlight[];
  maps_url: string;
  website: string;
  indoor: boolean;
}

export interface BackupOption {
  place: PlaceCandidate;
  reason: string;
  distance_from_primary_km: number;
  extra_minutes: number;
}

export interface RouteLeg {
  from_place_id: string;
  to_place_id: string;
  from_name: string;
  to_name: string;
  distance_km: number;
  duration_min: number;
  mode: TravelMode;
  tip: string;
  directions_url: string;
  polyline: number[][];
  source: "osrm" | "haversine";
}

export interface AgendaSlot {
  slot_id: string;
  day: number;
  order: number;
  start_time: string;
  end_time: string;
  leave_prev_at?: string;
  stay_duration_min?: number;
  label: string;
  category: SlotCategory;
  time_of_day: TimeOfDay;
  primary: PlaceCandidate;
  why_picked: string;
  insider_tip: string;
  what_next_note?: string;
  recommended_combo?: MenuComboSuggestion | null;
  backups: BackupOption[];
  route_to_next: RouteLeg | null;
  island_x: number;
  island_z: number;
}

export interface DayPlan {
  day: number;
  title: string;
  theme_summary: string;
  total_distance_km: number;
  linearity_score: number;
  route_flow_summary: string;
  estimated_budget: string;
  slots: AgendaSlot[];
}

export interface AgentEvent {
  timestamp: string;
  agent: string;
  role: string;
  emoji: string;
  phase: string;
  message: string;
  detail?: Record<string, unknown>;
}

export interface TripAgenda {
  trip_id: string;
  title: string;
  subtitle: string;
  destination: string;
  created_at: string;
  center: GeoCenter;
  island_theme: IslandTheme;
  group_size?: number;
  travel_focus?: TravelFocus;
  start_mode?: StartScheduleMode;
  start_time?: string;
  cafe_style?: CafeStyle;
  cuisine_prefs?: string[];
  stay_style?: StayStyle;
  custom_notes?: string;
  vibes: string[];
  budget: string;
  transport: TravelMode;
  must_try?: MustTryItem[];
  souvenirs?: SouvenirItem[];
  practical_guide?: TripPracticalGuide | null;
  days: DayPlan[];
  crew_log: AgentEvent[];
  data_sources: string[];
  llm_provider_used: string;
}

export interface TripSummary {
  trip_id: string;
  destination: string;
  title: string;
  subtitle: string;
  island_theme: IslandTheme;
  days_count: number;
  stops_count: number;
  created_at: string;
  vibes: string[];
}

export interface TripRequestPayload {
  destination: string;
  days: number;
  group_size: number;
  travel_focus: TravelFocus;
  start_mode: StartScheduleMode;
  start_time: string;
  pinned_must_try: string[];
  vibes: string[];
  cafe_style: CafeStyle;
  cuisine_prefs: string[];
  stay_style: StayStyle;
  budget: BudgetTier;
  custom_budget_vnd: string;
  pace: "chill" | "balanced" | "packed";
  transport: TravelMode;
  custom_notes: string;
}

export const CATEGORY_META: Record<
  SlotCategory,
  { emoji: string; label: string; color: string; bg: string }
> = {
  cloud_hunting: { emoji: "☁️", label: "Săn mây", color: "#584C99", bg: "#ECE8FF" },
  breakfast: { emoji: "🥐", label: "Ăn sáng", color: "#B86B27", bg: "#FFF1D6" },
  coffee: { emoji: "☕", label: "Cà phê", color: "#6E4A36", bg: "#F4E5D5" },
  activity: { emoji: "📸", label: "Đi chơi", color: "#367A4B", bg: "#DEF5E3" },
  lunch: { emoji: "🍜", label: "Ăn trưa", color: "#C2513B", bg: "#FFE4DC" },
  afternoon_cafe: { emoji: "🍵", label: "Trà chiều", color: "#4D8247", bg: "#E5F5DF" },
  sunset: { emoji: "🌅", label: "Hoàng hôn", color: "#C6632E", bg: "#FFEAD6" },
  dinner: { emoji: "🍲", label: "Ăn tối", color: "#A23E48", bg: "#FCE0E5" },
  nightlife: { emoji: "🏮", label: "Chill đêm", color: "#544793", bg: "#E9E5FA" },
};
