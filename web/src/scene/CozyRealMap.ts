import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { CATEGORY_META, type AgendaSlot, type DayPlan, type TravelMode } from "../types";

const osrmCache = new Map<string, [number, number][]>();

export class CozyRealMap {
  private map: L.Map;
  private routeLayer = L.layerGroup();
  private backupLayer = L.layerGroup();
  private markerLayer = L.layerGroup();
  private buddyMarker: L.Marker | null = null;
  private buddyAnimRaf = 0;

  private currentDay: DayPlan | null = null;
  private activeSlotId: string | null = null;
  private stopMarkers = new Map<string, L.Marker>();
  private legLines = new Map<string, { casing: L.Polyline; line: L.Polyline; badge: L.Marker; coords: [number, number][] }>();

  private onSelectSlot: (slotId: string) => void;
  private onSwapBackup: (slotId: string, backupPlaceId: string) => void;

  constructor(
    container: HTMLElement,
    onSelectSlot: (slotId: string) => void,
    onSwapBackup: (slotId: string, backupPlaceId: string) => void
  ) {
    this.onSelectSlot = onSelectSlot;
    this.onSwapBackup = onSwapBackup;

    this.map = L.map(container, {
      zoomControl: false,
      attributionControl: true,
      preferCanvas: false,
    }).setView([11.9404, 108.4583], 14);

    // OpenStreetMap standard tiles (100% keyless, crisp Vietnamese/global street names, lakes & coastlines!)
    // Tinted into warm Pokopia / Animal Crossing pastel parchment via CSS filter.
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
      maxZoom: 19,
    }).addTo(this.map);

    L.control.zoom({ position: "topleft" }).addTo(this.map);

    this.routeLayer.addTo(this.map);
    this.backupLayer.addTo(this.map);
    this.markerLayer.addTo(this.map);
  }

  public invalidateSize(): void {
    setTimeout(() => this.map.invalidateSize(), 60);
  }

  public loadDay(day: DayPlan, selectedSlotId?: string): void {
    this.currentDay = day;
    this.routeLayer.clearLayers();
    this.backupLayer.clearLayers();
    this.markerLayer.clearLayers();
    this.stopMarkers.clear();
    this.legLines.clear();
    if (this.buddyMarker) {
      this.buddyMarker.remove();
      this.buddyMarker = null;
    }

    const slots = day.slots;
    if (slots.length === 0) return;

    // 1. Draw route legs between consecutive stops
    for (let i = 0; i < slots.length - 1; i++) {
      const a = slots[i];
      const b = slots[i + 1];
      const leg = a.route_to_next;
      const initialCoords: [number, number][] =
        leg && leg.polyline && leg.polyline.length >= 2
          ? leg.polyline.map((pt) => [pt[0], pt[1]] as [number, number])
          : [
              [a.primary.lat, a.primary.lon],
              [b.primary.lat, b.primary.lon],
            ];

      const casing = L.polyline(initialCoords, {
        color: "#fffdf7",
        weight: 9,
        opacity: 0.92,
        lineCap: "round",
        lineJoin: "round",
      }).addTo(this.routeLayer);

      const line = L.polyline(initialCoords, {
        color: "#5ea867",
        weight: 4.5,
        opacity: 0.92,
        dashArray: leg?.mode === "walk" ? "6 9" : undefined,
        lineCap: "round",
        lineJoin: "round",
      }).addTo(this.routeLayer);

      const mid = midpointOfPolyline(initialCoords);
      const modeIcon = modeEmoji(leg?.mode ?? "scooter");
      const badgeHtml = leg
        ? `<div class="map-leg-pill" title="${escapeAttr(leg.tip)}">${modeIcon} ${leg.duration_min}p · ${leg.distance_km}km</div>`
        : `<div class="map-leg-pill">➡️ Chặng ${a.order}→${b.order}</div>`;

      const badge = L.marker(mid, {
        interactive: true,
        zIndexOffset: 200,
        icon: L.divIcon({
          className: "map-leg-pill-wrap",
          html: badgeHtml,
          iconSize: [0, 0],
        }),
      })
        .on("click", () => this.onSelectSlot(a.slot_id))
        .addTo(this.routeLayer);

      this.legLines.set(a.slot_id, { casing, line, badge, coords: initialCoords });

      // Progressively enhance straight fallback lines with real OSRM street geometry!
      if (initialCoords.length <= 2) {
        void this.enhanceLegWithOSRM(a, b, leg?.mode ?? "scooter");
      }
    }

    // 2. Draw chunky cute numbered markers for every stop
    for (const slot of slots) {
      const marker = L.marker([slot.primary.lat, slot.primary.lon], {
        icon: this.buildStopIcon(slot, false),
        zIndexOffset: 400 + slot.order,
      })
        .on("click", () => this.onSelectSlot(slot.slot_id))
        .addTo(this.markerLayer);

      this.stopMarkers.set(slot.slot_id, marker);
    }

    // 3. Create cute Poko explorer avatar marker
    const first = slots[0];
    this.buddyMarker = L.marker([first.primary.lat, first.primary.lon], {
      interactive: false,
      zIndexOffset: 900,
      icon: L.divIcon({
        className: "map-poko-buddy-wrap",
        html: `<div class="map-poko-buddy">🌿</div>`,
        iconSize: [34, 34],
        iconAnchor: [17, 17],
      }),
    }).addTo(this.markerLayer);

    this.fitFullRoute(false);

    const targetId = selectedSlotId ?? slots[0].slot_id;
    this.focusSlot(targetId, true);
  }

  private getBottomMapPadding(): number {
    const card = document.getElementById("stop-action-card");
    if (!card) return 96;
    const h = card.getBoundingClientRect().height;
    return Math.max(72, Math.min(220, Math.round(h + 26)));
  }

  public focusSlot(slotId: string, skipFly = false): void {
    if (!this.currentDay) return;
    const slots = this.currentDay.slots;
    const idx = slots.findIndex((s) => s.slot_id === slotId);
    if (idx === -1) return;

    const prevIdx = this.activeSlotId ? slots.findIndex((s) => s.slot_id === this.activeSlotId) : -1;
    this.activeSlotId = slotId;
    const slot = slots[idx];

    // Update marker styles
    for (const s of slots) {
      const mk = this.stopMarkers.get(s.slot_id);
      if (!mk) continue;
      const isActive = s.slot_id === slotId;
      mk.setIcon(this.buildStopIcon(s, isActive));
      mk.setZIndexOffset(isActive ? 850 : 400 + s.order);
    }

    // Highlight outgoing leg from active stop in warm coral & only show its midpoint pill so map stays clean!
    for (const [sid, entry] of this.legLines.entries()) {
      const isActiveLeg = sid === slotId;
      entry.line.setStyle({
        color: isActiveLeg ? "#ef7550" : "#5ea867",
        weight: isActiveLeg ? 6.5 : 4.2,
        opacity: isActiveLeg ? 1.0 : 0.72,
      });
      entry.badge.setOpacity(isActiveLeg ? 1.0 : 0.0);
      entry.badge.setZIndexOffset(isActiveLeg ? 760 : 100);
      if (isActiveLeg) {
        entry.casing.bringToFront();
        entry.line.bringToFront();
      }
    }

    // Draw backup/alternative option pins around the active stop!
    this.renderBackupsForSlot(slot);

    // Animate Poko buddy along street path or hop smoothly to active stop
    if (this.buddyMarker) {
      if (prevIdx !== -1 && prevIdx + 1 === idx) {
        const legEntry = this.legLines.get(slots[prevIdx].slot_id);
        if (legEntry && legEntry.coords.length >= 2) {
          this.animateBuddyAlong(legEntry.coords);
        } else {
          this.buddyMarker.setLatLng([slot.primary.lat, slot.primary.lon]);
        }
      } else {
        this.buddyMarker.setLatLng([slot.primary.lat, slot.primary.lon]);
      }
    }

    if (!skipFly) {
      // Frame active stop cleanly above the Stop Action Card based on its actual height!
      const bottomPad = this.getBottomMapPadding();
      const nextSlot = slots[idx + 1];
      if (nextSlot) {
        const bounds = L.latLngBounds(
          [slot.primary.lat, slot.primary.lon],
          [nextSlot.primary.lat, nextSlot.primary.lon]
        );
        this.map.flyToBounds(bounds, {
          paddingTopLeft: [48, 68],
          paddingBottomRight: [48, bottomPad],
          maxZoom: 16,
          duration: 0.65,
        });
      } else {
        this.map.flyTo([slot.primary.lat, slot.primary.lon], Math.max(this.map.getZoom(), 15), {
          duration: 0.6,
        });
      }
    }
  }

  public fitFullRoute(animate = true): void {
    if (!this.currentDay || this.currentDay.slots.length === 0) return;
    const pts: [number, number][] = this.currentDay.slots.map((s) => [s.primary.lat, s.primary.lon]);
    const bounds = L.latLngBounds(pts);
    const opts: L.FitBoundsOptions = {
      paddingTopLeft: [48, 68],
      paddingBottomRight: [48, this.getBottomMapPadding()],
      maxZoom: 16,
      animate,
    };
    if (animate) this.map.flyToBounds(bounds, { ...opts, duration: 0.7 });
    else this.map.fitBounds(bounds, opts);
  }

  private renderBackupsForSlot(slot: AgendaSlot): void {
    this.backupLayer.clearLayers();
    if (!slot.backups || slot.backups.length === 0) return;

    for (const b of slot.backups) {
      // Dotted connector from primary stop to backup option
      L.polyline(
        [
          [slot.primary.lat, slot.primary.lon],
          [b.place.lat, b.place.lon],
        ],
        {
          color: "#8f7dc7",
          weight: 2.5,
          opacity: 0.7,
          dashArray: "4 7",
        }
      ).addTo(this.backupLayer);

      const popupEl = document.createElement("div");
      popupEl.className = "map-backup-popup";
      popupEl.innerHTML = `
        <div class="mbp-tag">🔄 Option thay thế cho chặng #${slot.order}</div>
        <strong>${escapeHtml(b.place.name)} ${b.place.rating ? `· ⭐${b.place.rating.toFixed(1)}` : ""}</strong>
        <p>${escapeHtml(b.reason)} (cách ${b.distance_from_primary_km} km · ~${b.extra_minutes}p)</p>
        <button type="button" class="mbp-swap-btn">🔄 Đổi sang quán này ngay</button>
      `;
      popupEl.querySelector(".mbp-swap-btn")!.addEventListener("click", () => {
        this.map.closePopup();
        this.onSwapBackup(slot.slot_id, b.place.place_id);
      });

      L.marker([b.place.lat, b.place.lon], {
        zIndexOffset: 360,
        icon: L.divIcon({
          className: "map-backup-pin-wrap",
          html: `<div class="map-backup-pin" title="Quán dự phòng: ${escapeAttr(b.place.name)}">🔄<span class="mbp-hover-name">${escapeHtml(truncate(b.place.name, 16))}</span></div>`,
          iconSize: [0, 0],
        }),
      })
        .bindPopup(popupEl, { maxWidth: 260, closeButton: true })
        .addTo(this.backupLayer);
    }
  }

  private buildStopIcon(slot: AgendaSlot, isActive: boolean): L.DivIcon {
    const meta = CATEGORY_META[slot.category];
    const labelHtml = isActive
      ? `<span class="mp-label">${escapeHtml(truncate(slot.primary.name, 22))}</span>`
      : "";
    return L.divIcon({
      className: "map-stop-pin-wrap",
      html: `
        <div class="map-stop-pin ${isActive ? "active" : ""}" style="--pin-bg:${meta.bg};--pin-accent:${meta.color}">
          <span class="mp-num">${slot.order}</span>
          <span class="mp-emoji">${meta.emoji}</span>
          ${labelHtml}
        </div>
      `,
      iconSize: [0, 0],
      iconAnchor: [0, 18],
    });
  }

  private async enhanceLegWithOSRM(a: AgendaSlot, b: AgendaSlot, mode: TravelMode): Promise<void> {
    const profile = mode === "walk" ? "foot" : "driving";
    const key = `${profile}:${a.primary.place_id}->${b.primary.place_id}`;
    let coords = osrmCache.get(key);

    if (!coords) {
      const url =
        `https://router.project-osrm.org/route/v1/${profile}/` +
        `${a.primary.lon.toFixed(6)},${a.primary.lat.toFixed(6)};` +
        `${b.primary.lon.toFixed(6)},${b.primary.lat.toFixed(6)}` +
        "?overview=simplified&geometries=geojson";
      try {
        const res = await fetch(url, { signal: AbortSignal.timeout(4500) });
        if (!res.ok) return;
        const data = await res.json();
        const raw: [number, number][] = data?.routes?.[0]?.geometry?.coordinates;
        if (!raw || raw.length < 2) return;
        coords = raw.map((c) => [c[1], c[0]] as [number, number]);
        osrmCache.set(key, coords);
      } catch {
        return;
      }
    }

    const entry = this.legLines.get(a.slot_id);
    if (!entry || !coords) return;
    entry.coords = coords;
    entry.casing.setLatLngs(coords);
    entry.line.setLatLngs(coords);
    entry.badge.setLatLng(midpointOfPolyline(coords));
  }

  private animateBuddyAlong(coords: [number, number][]): void {
    cancelAnimationFrame(this.buddyAnimRaf);
    if (!this.buddyMarker || coords.length < 2) return;
    const startTime = performance.now();
    const durationMs = 820;

    const step = (now: number) => {
      const t = Math.min(1, (now - startTime) / durationMs);
      const eased = t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
      const pos = samplePolyline(coords, eased);
      this.buddyMarker?.setLatLng(pos);
      if (t < 1) {
        this.buddyAnimRaf = requestAnimationFrame(step);
      }
    };
    this.buddyAnimRaf = requestAnimationFrame(step);
  }

  public dispose(): void {
    cancelAnimationFrame(this.buddyAnimRaf);
    this.map.remove();
  }
}

function midpointOfPolyline(coords: [number, number][]): [number, number] {
  return samplePolyline(coords, 0.5);
}

function samplePolyline(coords: [number, number][], fraction: number): [number, number] {
  if (coords.length === 0) return [0, 0];
  if (coords.length === 1) return coords[0];
  const segLens: number[] = [];
  let total = 0;
  for (let i = 0; i < coords.length - 1; i++) {
    const d = Math.hypot(coords[i + 1][0] - coords[i][0], coords[i + 1][1] - coords[i][1]);
    segLens.push(d);
    total += d;
  }
  if (total === 0) return coords[0];
  let target = total * Math.max(0, Math.min(1, fraction));
  for (let i = 0; i < segLens.length; i++) {
    if (target <= segLens[i] || i === segLens.length - 1) {
      const ratio = segLens[i] > 0 ? target / segLens[i] : 0;
      return [
        coords[i][0] + (coords[i + 1][0] - coords[i][0]) * ratio,
        coords[i][1] + (coords[i + 1][1] - coords[i][1]) * ratio,
      ];
    }
    target -= segLens[i];
  }
  return coords[coords.length - 1];
}

function modeEmoji(mode: TravelMode): string {
  if (mode === "walk") return "🚶";
  if (mode === "transit") return "🚆";
  if (mode === "car") return "🚗";
  if (mode === "taxi") return "🚕";
  return "🛵";
}

function truncate(s: string, max: number): string {
  return s.length > max ? s.slice(0, max - 1) + "…" : s;
}

function escapeHtml(s: string): string {
  return s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c] ?? c));
}

function escapeAttr(s: string): string {
  return escapeHtml(s);
}
