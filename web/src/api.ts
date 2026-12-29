/**
 * Dual-mode API client:
 * - Automatically detects live FastAPI backend (`/api/health`) for real-time SSE planning & OSRM swaps.
 * - Seamlessly falls back to static showcase JSONs (`./data/index.json` + `./data/trips/*.json`)
 *   when hosted on GitHub Pages, with client-side backup swapping & Haversine re-routing!
 */

import type {
  AgentEvent,
  PlaceCandidate,
  RouteLeg,
  TravelMode,
  TripAgenda,
  TripRequestPayload,
  TripSummary,
} from "./types";

export class PokoApiClient {
  public isLive = false;
  public llmProviders: string[] = [];

  async detectMode(): Promise<boolean> {
    try {
      const res = await fetch("./api/health", { signal: AbortSignal.timeout(1800) });
      if (res.ok) {
        const data = await res.json();
        this.isLive = data.status === "ok";
        this.llmProviders = data.llm_providers ?? [];
        return this.isLive;
      }
    } catch {
      // Fall back to static GitHub Pages mode
    }
    this.isLive = false;
    return false;
  }

  async listTrips(): Promise<TripSummary[]> {
    const url = this.isLive ? "./api/trips" : "./data/index.json";
    const res = await fetch(url);
    if (!res.ok) throw new Error("Không tải được danh sách lịch trình.");
    const data = await res.json();
    return data.trips ?? [];
  }

  async getTrip(tripId: string): Promise<TripAgenda> {
    const url = this.isLive
      ? `./api/trips/${encodeURIComponent(tripId)}`
      : `./data/trips/${encodeURIComponent(tripId)}.json`;
    const res = await fetch(url);
    if (!res.ok) throw new Error("Không tìm thấy lịch trình này.");
    return res.json();
  }

  async planTripStream(
    payload: TripRequestPayload,
    onEvent: (ev: AgentEvent) => void
  ): Promise<TripAgenda> {
    if (!this.isLive) {
      throw new Error(
        "Chế độ GitHub Pages tĩnh chỉ xem demo. Chạy `uv run pokotrip serve` trên máy để gọi đội 5 Agent tạo lịch trực tiếp!"
      );
    }

    const res = await fetch("./api/plan/stream", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!res.ok || !res.body) {
      throw new Error("Không thể kết nối tới đội Agent.");
    }

    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    let finalTrip: TripAgenda | null = null;

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const blocks = buffer.split("\n\n");
      buffer = blocks.pop() ?? "";

      for (const block of blocks) {
        let evType = "message";
        let dataStr = "";
        for (const line of block.split("\n")) {
          if (line.startsWith("event:")) evType = line.slice(6).trim();
          else if (line.startsWith("data:")) dataStr += line.slice(5).trim();
        }
        if (!dataStr) continue;
        const parsed = JSON.parse(dataStr);
        if (evType === "agent_event") {
          onEvent(parsed as AgentEvent);
        } else if (evType === "trip_ready") {
          finalTrip = parsed as TripAgenda;
        } else if (evType === "error") {
          throw new Error(parsed.message || "Agent gặp sự cố khi lên lịch.");
        }
      }
    }

    if (!finalTrip) {
      throw new Error("Luồng tạo lịch kết thúc sớm hơn dự kiến.");
    }
    return finalTrip;
  }

  async swapBackup(
    trip: TripAgenda,
    dayNum: number,
    slotId: string,
    backupPlaceId: string
  ): Promise<TripAgenda> {
    if (this.isLive) {
      const res = await fetch(`./api/trips/${encodeURIComponent(trip.trip_id)}/swap`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          day: dayNum,
          slot_id: slotId,
          backup_place_id: backupPlaceId,
        }),
      });
      if (res.ok) return res.json();
    }

    // Client-side swap fallback (works on GitHub Pages static mode too!)
    const cloned: TripAgenda = structuredClone(trip);
    const dayObj = cloned.days.find((d) => d.day === dayNum);
    if (!dayObj) return cloned;
    const slotIdx = dayObj.slots.findIndex((s) => s.slot_id === slotId);
    if (slotIdx === -1) return cloned;
    const slot = dayObj.slots[slotIdx];
    const bIdx = slot.backups.findIndex((b) => b.place.place_id === backupPlaceId);
    if (bIdx === -1) return cloned;

    const oldPrimary = slot.primary;
    const chosen = slot.backups[bIdx];
    slot.primary = chosen.place;
    slot.why_picked = `Đã đổi sang phương án thay thế: ${chosen.reason}.`;
    const distBack = haversineKm(slot.primary.lat, slot.primary.lon, oldPrimary.lat, oldPrimary.lon);
    slot.backups[bIdx] = {
      place: oldPrimary,
      reason: "Quay lại lựa chọn ban đầu của lịch trình",
      distance_from_primary_km: Number(distBack.toFixed(2)),
      extra_minutes: Math.max(2, Math.round(distBack * 3.5)),
    };

    if (slotIdx > 0) {
      dayObj.slots[slotIdx - 1].route_to_next = makeClientLeg(
        dayObj.slots[slotIdx - 1].primary,
        slot.primary,
        cloned.transport
      );
    }
    if (slotIdx < dayObj.slots.length - 1) {
      slot.route_to_next = makeClientLeg(
        slot.primary,
        dayObj.slots[slotIdx + 1].primary,
        cloned.transport
      );
    }
    dayObj.total_distance_km = Number(
      dayObj.slots.reduce((acc, s) => acc + (s.route_to_next?.distance_km ?? 0), 0).toFixed(2)
    );
    return cloned;
  }
}

function haversineKm(lat1: number, lon1: number, lat2: number, lon2: number): number {
  const R = 6371;
  const toRad = (v: number) => (v * Math.PI) / 180;
  const dLat = toRad(lat2 - lat1);
  const dLon = toRad(lon2 - lon1);
  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(lat1)) * Math.cos(toRad(lat2)) * Math.sin(dLon / 2) ** 2;
  return 2 * R * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}

function makeClientLeg(a: PlaceCandidate, b: PlaceCandidate, preferred: TravelMode): RouteLeg {
  const straight = haversineKm(a.lat, a.lon, b.lat, b.lon);
  const roadKm = Number(Math.max(0.18, straight * 1.3).toFixed(2));
  const effPref: TravelMode = preferred === "auto" ? "scooter" : preferred;
  const mode: TravelMode = roadKm <= 0.75 ? "walk" : effPref;
  const speed = mode === "walk" ? 4.5 : 22;
  const duration = Math.max(2, Math.round((roadKm / speed) * 60));
  const gmode =
    mode === "walk"
      ? "walking"
      : mode === "transit"
      ? "transit"
      : mode === "scooter"
      ? "two-wheeler"
      : "driving";
  return {
    from_place_id: a.place_id,
    to_place_id: b.place_id,
    from_name: a.name,
    to_name: b.name,
    distance_km: roadKm,
    duration_min: duration,
    mode,
    tip:
      mode === "walk"
        ? `Đi bộ nhẹ nhàng khoảng ${duration} phút (${roadKm} km) sang điểm kế tiếp.`
        : `Di chuyển tầm ${duration} phút (${roadKm} km) dọc theo tuyến đường đã cập nhật.`,
    directions_url: `https://www.google.com/maps/dir/?api=1&origin=${a.lat},${a.lon}&destination=${b.lat},${b.lon}&travelmode=${gmode}`,
    polyline: [
      [a.lat, a.lon],
      [b.lat, b.lon],
    ],
    source: "haversine",
  };
}
