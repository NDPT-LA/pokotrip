export type SlotCategory =
  | "breakfast"
  | "coffee"
  | "activity"
  | "lunch"
  | "afternoon_cafe"
  | "sunset"
  | "dinner"
  | "nightlife";

export type TimeOfDay = "morning" | "midday" | "afternoon" | "sunset" | "night";
export type TravelMode = "walk" | "scooter" | "taxi";
export type IslandTheme = "highland_pine" | "sunny_street" | "sakura_town" | "coastal_breeze";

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
  label: string;
  category: SlotCategory;
  time_of_day: TimeOfDay;
  primary: PlaceCandidate;
  why_picked: string;
  insider_tip: string;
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
  vibes: string[];
  budget: string;
  transport: TravelMode;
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
  vibes: string[];
  budget: "budget" | "moderate" | "treat";
  pace: "chill" | "balanced" | "packed";
  transport: TravelMode;
}

export const CATEGORY_META: Record<
  SlotCategory,
  { emoji: string; label: string; color: string; bg: string }
> = {
  breakfast: { emoji: "🥐", label: "Ăn sáng", color: "#B86B27", bg: "#FFF1D6" },
  coffee: { emoji: "☕", label: "Cà phê", color: "#6E4A36", bg: "#F4E5D5" },
  activity: { emoji: "📸", label: "Đi chơi", color: "#367A4B", bg: "#DEF5E3" },
  lunch: { emoji: "🍜", label: "Ăn trưa", color: "#C2513B", bg: "#FFE4DC" },
  afternoon_cafe: { emoji: "🍵", label: "Trà chiều", color: "#4D8247", bg: "#E5F5DF" },
  sunset: { emoji: "🌅", label: "Hoàng hôn", color: "#C6632E", bg: "#FFEAD6" },
  dinner: { emoji: "🍲", label: "Ăn tối", color: "#A23E48", bg: "#FCE0E5" },
  nightlife: { emoji: "🏮", label: "Chill đêm", color: "#544793", bg: "#E9E5FA" },
};
