import "./styles/main.css";
import { PokoApiClient } from "./api";
import { CozyAudio } from "./audio";
import { CozyIslandScene } from "./scene/CozyIslandScene";
import {
  CATEGORY_META,
  type AgendaSlot,
  type AgentEvent,
  type DayPlan,
  type TimeOfDay,
  type TravelMode,
  type TripAgenda,
  type TripSummary,
} from "./types";

const api = new PokoApiClient();
const audio = new CozyAudio();

interface AppState {
  summaries: TripSummary[];
  currentTrip: TripAgenda | null;
  currentDayIndex: number;
  selectedSlotId: string | null;
  openBackupSlots: Set<string>;
  tourTimer: number | null;
  planningBusy: boolean;
}

const state: AppState = {
  summaries: [],
  currentTrip: null,
  currentDayIndex: 0,
  selectedSlotId: null,
  openBackupSlots: new Set(),
  tourTimer: null,
  planningBusy: false,
};

let islandScene: CozyIslandScene;

function mountShell(): void {
  const root = document.getElementById("app")!;
  root.innerHTML = `
    <div class="layout">
      <aside class="nook-panel">
        <header class="nook-header">
          <div class="brand-row">
            <div class="brand-title">
              <div class="brand-badge">🌿</div>
              <div>
                <h1>PokoTrip</h1>
                <small>Đảo Lịch Trình Du Lịch Multi-Agent</small>
              </div>
            </div>
            <span id="mode-chip" class="mode-chip">Đang kết nối...</span>
          </div>
          <div id="trip-switcher" class="trip-switcher"></div>
        </header>

        <section id="day-controls" class="day-controls"></section>
        <main id="timeline-scroll" class="timeline-scroll"></main>
      </aside>

      <section class="stage-wrapper">
        <div id="canvas-host"></div>
        <div id="pin-layer" class="pin-layer"></div>

        <div class="stage-hud-top">
          <button id="btn-tod" class="hud-pill" type="button" title="Đổi ánh sáng theo khung giờ">🌤️ Sáng</button>
          <button id="btn-reset-cam" class="hud-pill" type="button">🧭 Góc nhìn đảo</button>
          <button id="btn-audio" class="hud-pill" type="button">🔊 Âm thanh</button>
        </div>

        <div class="villager-box">
          <div id="villager-speaker" class="villager-speaker">🌿 Poko · Hướng dẫn viên</div>
          <div class="villager-row">
            <div id="villager-text" class="villager-text">
              Chọn từng quán bên trái hoặc bấm trực tiếp lên nhà 3D trên đảo để bé Poko dẫn đường nhé!
            </div>
            <button id="btn-open-crew" class="btn-crew-log" type="button">🐾 Nhật ký 5 Agent</button>
          </div>
        </div>
      </section>
    </div>

    <!-- Modal: Create New Trip with 5 Agents -->
    <div id="planner-modal" class="modal-backdrop">
      <div class="modal-card">
        <div class="modal-head">
          <h2>✨ Triệu hồi 5 Agent lên lịch mới</h2>
          <button id="btn-close-planner" class="btn-close" type="button">✕</button>
        </div>
        <div id="static-mode-warning" class="static-notice" style="display:none">
          🏝️ Bạn đang xem bản <strong>Static Showcase</strong> (GitHub Pages). Bạn vẫn có thể xem 3 đảo mẫu, chạy tour và <strong>đổi quán thay thế trực tiếp</strong>! Để gọi đội 5 Agent quét OpenStreetMap + TikTok cho điểm đến bất kỳ, chạy <code>uv run pokotrip serve</code> trên máy nhé.
        </div>
        <form id="planner-form">
          <div class="form-group">
            <label for="inp-dest">Bạn muốn đi đâu?</label>
            <input id="inp-dest" class="text-input" placeholder="Ví dụ: Đà Lạt, Hà Nội, Đà Nẵng, Hội An, Kyoto..." value="Đà Nẵng" required />
            <div class="quick-cities">
              ${["Đà Lạt", "Hà Nội", "Đà Nẵng", "Hội An", "Sài Gòn", "Kyoto", "Bangkok"]
                .map((c) => `<button type="button" class="chip-btn city-quick" data-city="${c}">${c}</button>`)
                .join("")}
            </div>
          </div>

          <div class="form-row-3">
            <div class="form-group">
              <label for="inp-days">Số ngày</label>
              <select id="inp-days" class="select-input">
                <option value="1">1 ngày</option>
                <option value="2" selected>2 ngày</option>
                <option value="3">3 ngày</option>
              </select>
            </div>
            <div class="form-group">
              <label for="inp-pace">Nhịp đi chơi</label>
              <select id="inp-pace" class="select-input">
                <option value="chill">Chill nhẹ</option>
                <option value="balanced" selected>Cân bằng</option>
                <option value="packed">Đi hết mình</option>
              </select>
            </div>
            <div class="form-group">
              <label for="inp-transport">Di chuyển</label>
              <select id="inp-transport" class="select-input">
                <option value="scooter" selected>🛵 Xe máy</option>
                <option value="walk">🚶 Đi bộ</option>
                <option value="taxi">🚕 Taxi/Grab</option>
              </select>
            </div>
          </div>

          <div class="form-group">
            <label>Gu đi chơi & ăn uống</label>
            <div class="vibe-chips" id="vibe-chips">
              <button type="button" class="chip-btn selected" data-vibe="hot_tiktok">🔥 Hot TikTok</button>
              <button type="button" class="chip-btn selected" data-vibe="cozy_cafe">☕ Cafe sống ảo</button>
              <button type="button" class="chip-btn selected" data-vibe="local_food">🍜 Ăn sập local</button>
              <button type="button" class="chip-btn" data-vibe="sunset">🌅 Ngắm hoàng hôn</button>
              <button type="button" class="chip-btn" data-vibe="nightlife">🏮 Chill đêm</button>
            </div>
          </div>

          <button id="btn-submit-plan" class="btn-submit-plan" type="submit">
            🐾 Bắt đầu lên lộ trình tuyến tính!
          </button>
        </form>
        <div id="crew-console" class="crew-console" style="display:none"></div>
      </div>
    </div>

    <!-- Modal: Crew Log Inspector -->
    <div id="crew-modal" class="modal-backdrop">
      <div class="modal-card">
        <div class="modal-head">
          <h2>🐾 Nhật ký làm việc của đội 5 Agent</h2>
          <button id="btn-close-crew" class="btn-close" type="button">✕</button>
        </div>
        <div id="crew-log-body" class="crew-console" style="max-height:58vh"></div>
      </div>
    </div>
  `;

  islandScene = new CozyIslandScene(
    document.getElementById("canvas-host")!,
    document.getElementById("pin-layer")!,
    (slotId) => selectSlot(slotId, true)
  );

  bindGlobalControls();
}

function bindGlobalControls(): void {
  const todOrder: TimeOfDay[] = ["morning", "midday", "afternoon", "sunset", "night"];
  const todLabels: Record<TimeOfDay, string> = {
    morning: "🌤️ Sáng",
    midday: "☀️ Trưa",
    afternoon: "🍯 Chiều",
    sunset: "🌅 Hoàng hôn",
    night: "🌙 Đêm sao",
  };
  let todIdx = 0;

  document.getElementById("btn-tod")!.addEventListener("click", () => {
    todIdx = (todIdx + 1) % todOrder.length;
    const tod = todOrder[todIdx];
    islandScene.setTimeOfDay(tod);
    document.getElementById("btn-tod")!.textContent = todLabels[tod];
    audio.playPop(620);
  });

  document.getElementById("btn-reset-cam")!.addEventListener("click", () => {
    islandScene.resetCamera();
    audio.playPop(500);
  });

  document.getElementById("btn-audio")!.addEventListener("click", (e) => {
    audio.enabled = !audio.enabled;
    (e.currentTarget as HTMLButtonElement).textContent = audio.enabled ? "🔊 Âm thanh" : "🔇 Đã tắt tiếng";
    if (audio.enabled) audio.playPop(660);
  });

  // Planner Modal
  const plannerModal = document.getElementById("planner-modal")!;
  document.getElementById("btn-close-planner")!.addEventListener("click", () => {
    if (!state.planningBusy) plannerModal.classList.remove("open");
  });
  plannerModal.addEventListener("click", (e) => {
    if (e.target === plannerModal && !state.planningBusy) plannerModal.classList.remove("open");
  });

  document.querySelectorAll<HTMLButtonElement>(".city-quick").forEach((btn) => {
    btn.addEventListener("click", () => {
      (document.getElementById("inp-dest") as HTMLInputElement).value = btn.dataset.city ?? "";
      audio.playPop(560);
    });
  });

  document.querySelectorAll<HTMLButtonElement>("#vibe-chips .chip-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      btn.classList.toggle("selected");
      audio.playPop(580);
    });
  });

  document.getElementById("planner-form")!.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (state.planningBusy) return;
    await handleCreateTrip();
  });

  // Crew Log Modal
  const crewModal = document.getElementById("crew-modal")!;
  document.getElementById("btn-open-crew")!.addEventListener("click", () => {
    renderCrewLogModal();
    crewModal.classList.add("open");
    audio.playPop(540);
  });
  document.getElementById("btn-close-crew")!.addEventListener("click", () => {
    crewModal.classList.remove("open");
  });
  crewModal.addEventListener("click", (e) => {
    if (e.target === crewModal) crewModal.classList.remove("open");
  });
}

function getCurrentDay(): DayPlan | null {
  if (!state.currentTrip) return null;
  return state.currentTrip.days[state.currentDayIndex] ?? state.currentTrip.days[0] ?? null;
}

function renderTripSwitcher(): void {
  const el = document.getElementById("trip-switcher")!;
  const themeEmoji: Record<string, string> = {
    highland_pine: "🌲",
    sunny_street: "☀️",
    sakura_town: "🌸",
    coastal_breeze: "🌊",
  };

  const pillsHtml = state.summaries
    .map((s) => {
      const active = state.currentTrip?.trip_id === s.trip_id ? "active" : "";
      const icon = themeEmoji[s.island_theme] ?? "🏝️";
      return `<button type="button" class="trip-pill ${active}" data-trip-id="${s.trip_id}">${icon} ${escapeHtml(s.destination)} (${s.days_count}N)</button>`;
    })
    .join("");

  el.innerHTML = `<button type="button" id="btn-open-planner" class="btn-new-trip">+ Lên lịch mới</button>${pillsHtml}`;

  document.getElementById("btn-open-planner")!.addEventListener("click", () => {
    document.getElementById("static-mode-warning")!.style.display = api.isLive ? "none" : "block";
    document.getElementById("planner-modal")!.classList.add("open");
    audio.playPop(640);
  });

  el.querySelectorAll<HTMLButtonElement>(".trip-pill").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const id = btn.dataset.tripId;
      if (id) {
        audio.playPop(540);
        await loadTripById(id);
      }
    });
  });
}

function renderDayControls(): void {
  const el = document.getElementById("day-controls")!;
  const trip = state.currentTrip;
  const day = getCurrentDay();
  if (!trip || !day) {
    el.innerHTML = "";
    return;
  }

  const tabs = trip.days
    .map(
      (d, idx) =>
        `<button type="button" class="day-tab ${idx === state.currentDayIndex ? "active" : ""}" data-day-idx="${idx}">Ngày ${d.day}</button>`
    )
    .join("");

  const playing = state.tourTimer !== null;

  el.innerHTML = `
    <div class="day-tabs-row">
      <div class="day-tabs">${tabs}</div>
      <button type="button" id="btn-tour-toggle" class="btn-tour ${playing ? "playing" : ""}">
        ${playing ? "⏸ Dừng tour" : "▶ Đi thử tuyến"}
      </button>
    </div>
    <div class="day-meta-banner">
      <strong>${escapeHtml(day.title)}</strong>
      <span>${escapeHtml(day.theme_summary)}</span>
      <div class="linearity-pills">
        <span class="pill-mini linear-good">🧭 ${escapeHtml(day.route_flow_summary)}</span>
        <span class="pill-mini">📏 Tổng ${day.total_distance_km} km</span>
        ${day.estimated_budget ? `<span class="pill-mini">💰 ${escapeHtml(day.estimated_budget)}</span>` : ""}
      </div>
    </div>
  `;

  el.querySelectorAll<HTMLButtonElement>(".day-tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      stopTour();
      state.currentDayIndex = Number(btn.dataset.dayIdx ?? 0);
      const nextDay = getCurrentDay();
      state.selectedSlotId = nextDay?.slots[0]?.slot_id ?? null;
      audio.playPop(590);
      renderAllCurrentDay();
    });
  });

  document.getElementById("btn-tour-toggle")!.addEventListener("click", () => {
    if (state.tourTimer !== null) stopTour();
    else startTour();
  });
}

function renderTimeline(): void {
  const container = document.getElementById("timeline-scroll")!;
  const day = getCurrentDay();
  if (!day) {
    container.innerHTML = "";
    return;
  }

  const parts: string[] = [];
  for (const slot of day.slots) {
    const meta = CATEGORY_META[slot.category];
    const p = slot.primary;
    const isActive = slot.slot_id === state.selectedSlotId;
    const backupsOpen = state.openBackupSlots.has(slot.slot_id);
    const isHot = p.social_buzz_score >= 0.8 || p.trust_tier === "verified_map_and_social";
    const ratingStr = p.rating
      ? `⭐ ${p.rating.toFixed(1)}${p.review_count ? ` (${formatCount(p.review_count)})` : ""}`
      : "📍 Verified OSM";

    const sigChips = [
      ...p.signature_items.slice(0, 2).map((s) => `<span class="sig-chip">🍽️ ${escapeHtml(s)}</span>`),
      `<span class="sig-chip">💸 ${escapeHtml(p.estimated_cost_vnd)}</span>`,
      `<span class="sig-chip">${p.indoor ? "🏠 Trong nhà" : "🌤️ Ngoài trời"}</span>`,
    ].join("");

    const backupsHtml = slot.backups
      .map(
        (b) => `
        <div class="backup-item">
          <div class="backup-info">
            <strong>${escapeHtml(b.place.name)} ${b.place.rating ? `· ⭐${b.place.rating.toFixed(1)}` : ""}</strong>
            <span>${escapeHtml(b.reason)} (cách ${b.distance_from_primary_km} km · ~${b.extra_minutes}p)</span>
          </div>
          <button type="button" class="btn-swap-now" data-slot-id="${slot.slot_id}" data-backup-id="${b.place.place_id}">
            Đổi quán
          </button>
        </div>`
      )
      .join("");

    parts.push(`
      <article class="slot-card ${isActive ? "active" : ""}" data-slot-id="${slot.slot_id}">
        <div class="slot-top">
          <span class="slot-time-badge" style="background:${meta.bg};color:${meta.color}">
            <span class="slot-num">${slot.order}</span>
            ${meta.emoji} ${slot.start_time}–${slot.end_time} · ${escapeHtml(slot.label)}
          </span>
          <div class="slot-badges">
            ${isHot ? `<span class="badge-hot">🔥 Hot MXH</span>` : ""}
            <span class="badge-rating">${ratingStr}</span>
          </div>
        </div>

        <h3 class="slot-place-name">${escapeHtml(p.name)}</h3>
        <div class="slot-address">📍 ${escapeHtml(p.address)}</div>
        <p class="slot-why">${escapeHtml(slot.why_picked)}</p>
        <div class="sig-tags">${sigChips}</div>
        ${slot.insider_tip ? `<div class="slot-tip">💡 ${escapeHtml(slot.insider_tip)}</div>` : ""}

        <div class="slot-actions">
          <a class="btn-link-map" href="${escapeHtml(p.maps_url)}" target="_blank" rel="noopener noreferrer">
            🗺️ Xem Google Maps ↗
          </a>
          ${
            slot.backups.length > 0
              ? `<button type="button" class="btn-toggle-backup" data-toggle-backup="${slot.slot_id}">
                  🔄 Option thay thế (${slot.backups.length}) ${backupsOpen ? "▲" : "▼"}
                </button>`
              : ""
          }
        </div>

        ${
          slot.backups.length > 0
            ? `<div class="backup-drawer ${backupsOpen ? "open" : ""}">${backupsHtml}</div>`
            : ""
        }
      </article>
    `);

    if (slot.route_to_next) {
      const leg = slot.route_to_next;
      const modeIcon = leg.mode === "walk" ? "🚶 Đi bộ" : leg.mode === "scooter" ? "🛵 Xe máy" : "🚕 Taxi";
      parts.push(`
        <div class="route-connector">
          <span>${modeIcon} · <strong>${leg.duration_min} phút</strong> (${leg.distance_km} km)</span>
          <a href="${escapeHtml(leg.directions_url)}" target="_blank" rel="noopener noreferrer">Chỉ đường ↗</a>
        </div>
      `);
    }
  }

  container.innerHTML = parts.join("");

  // Bind card selection
  container.querySelectorAll<HTMLElement>(".slot-card").forEach((card) => {
    card.addEventListener("click", (e) => {
      const target = e.target as HTMLElement;
      if (target.closest("a") || target.closest("button")) return;
      const sid = card.dataset.slotId;
      if (sid) selectSlot(sid, false);
    });
  });

  // Bind backup drawer toggles
  container.querySelectorAll<HTMLButtonElement>("[data-toggle-backup]").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      const sid = btn.dataset.toggleBackup!;
      if (state.openBackupSlots.has(sid)) state.openBackupSlots.delete(sid);
      else state.openBackupSlots.add(sid);
      audio.playPop(520);
      renderTimeline();
    });
  });

  // Bind live backup swap!
  container.querySelectorAll<HTMLButtonElement>(".btn-swap-now").forEach((btn) => {
    btn.addEventListener("click", async (e) => {
      e.stopPropagation();
      if (!state.currentTrip) return;
      const dayObj = getCurrentDay();
      if (!dayObj) return;
      const sid = btn.dataset.slotId!;
      const bid = btn.dataset.backupId!;
      btn.textContent = "Đang đổi...";
      btn.disabled = true;

      try {
        const updated = await api.swapBackup(state.currentTrip, dayObj.day, sid, bid);
        state.currentTrip = updated;
        audio.playSwapChime();
        renderAllCurrentDay(sid);
        const swappedSlot = getCurrentDay()?.slots.find((s) => s.slot_id === sid);
        if (swappedSlot) {
          setVillagerDialogue(
            "🧭 Tama · Dẫn đường",
            `Đã đổi sang ${swappedSlot.primary.name} và tự động tính lại đường đi tuyến tính (${getCurrentDay()?.linearity_score ?? 92}% độ thẳng)!`
          );
        }
      } catch (err) {
        alert((err as Error).message);
      }
    });
  });
}

function selectSlot(slotId: string, scrollCardIntoView: boolean): void {
  const day = getCurrentDay();
  if (!day) return;
  const slot = day.slots.find((s) => s.slot_id === slotId);
  if (!slot) return;

  state.selectedSlotId = slotId;
  islandScene.focusSlot(slotId, false);
  updateTodPill(slot.time_of_day);
  audio.playPop(560 + slot.order * 24);

  // Highlight active card without blowing away scroll position
  document.querySelectorAll<HTMLElement>(".slot-card").forEach((el) => {
    el.classList.toggle("active", el.dataset.slotId === slotId);
  });

  if (scrollCardIntoView) {
    const card = document.querySelector<HTMLElement>(`.slot-card[data-slot-id="${slotId}"]`);
    card?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  const legMsg = slot.route_to_next
    ? ` Tiếp theo: ${slot.route_to_next.tip}`
    : " Đây là điểm chốt ngày cực chill rồi đó!";
  setVillagerDialogue(
    `${CATEGORY_META[slot.category].emoji} Điểm ${slot.order}: ${slot.primary.name}`,
    `${slot.why_picked}${legMsg}`
  );
}

function updateTodPill(tod: TimeOfDay): void {
  const labels: Record<TimeOfDay, string> = {
    morning: "🌤️ Sáng",
    midday: "☀️ Trưa",
    afternoon: "🍯 Chiều",
    sunset: "🌅 Hoàng hôn",
    night: "🌙 Đêm sao",
  };
  document.getElementById("btn-tod")!.textContent = labels[tod];
}

function setVillagerDialogue(speaker: string, text: string): void {
  document.getElementById("villager-speaker")!.textContent = speaker;
  document.getElementById("villager-text")!.textContent = text;
}

function renderAllCurrentDay(keepSlotId?: string): void {
  const trip = state.currentTrip;
  const day = getCurrentDay();
  if (!trip || !day) return;

  const targetSlot = keepSlotId ?? state.selectedSlotId ?? day.slots[0]?.slot_id ?? null;
  state.selectedSlotId = targetSlot;

  renderTripSwitcher();
  renderDayControls();
  renderTimeline();
  islandScene.loadDay(day, trip.island_theme, targetSlot ?? undefined);

  const active = day.slots.find((s) => s.slot_id === targetSlot);
  if (active) {
    updateTodPill(active.time_of_day);
    setVillagerDialogue(
      `🌿 Poko · ${trip.destination} Ngày ${day.day}`,
      `${day.route_flow_summary}! Đang dừng ở điểm #${active.order} ${active.primary.name}. Bấm "Đi thử tuyến" để xem bé Poko chạy dọc tuyến nha!`
    );
  }
}

function startTour(): void {
  stopTour();
  const day = getCurrentDay();
  if (!day || day.slots.length === 0) return;

  let idx = Math.max(
    0,
    day.slots.findIndex((s) => s.slot_id === state.selectedSlotId)
  );
  selectSlot(day.slots[idx].slot_id, true);

  state.tourTimer = window.setInterval(() => {
    const d = getCurrentDay();
    if (!d || d.slots.length === 0) {
      stopTour();
      return;
    }
    idx = (idx + 1) % d.slots.length;
    selectSlot(d.slots[idx].slot_id, true);
  }, 2900);

  renderDayControls();
}

function stopTour(): void {
  if (state.tourTimer !== null) {
    clearInterval(state.tourTimer);
    state.tourTimer = null;
    renderDayControls();
  }
}

async function handleCreateTrip(): Promise<void> {
  const dest = (document.getElementById("inp-dest") as HTMLInputElement).value.trim();
  const days = Number((document.getElementById("inp-days") as HTMLSelectElement).value);
  const pace = (document.getElementById("inp-pace") as HTMLSelectElement).value as "chill" | "balanced" | "packed";
  const transport = (document.getElementById("inp-transport") as HTMLSelectElement).value as TravelMode;
  const vibes = Array.from(document.querySelectorAll<HTMLButtonElement>("#vibe-chips .chip-btn.selected"))
    .map((b) => b.dataset.vibe!)
    .filter(Boolean);

  const consoleEl = document.getElementById("crew-console")!;
  const submitBtn = document.getElementById("btn-submit-plan") as HTMLButtonElement;
  consoleEl.style.display = "flex";
  consoleEl.innerHTML = "";

  state.planningBusy = true;
  submitBtn.disabled = true;
  submitBtn.textContent = "🐾 Đội 5 Agent đang đi khảo sát thực tế...";

  const pushMsg = (ev: AgentEvent) => {
    const div = document.createElement("div");
    div.className = "crew-msg";
    div.innerHTML = `<strong>${ev.emoji} ${escapeHtml(ev.agent)} (${escapeHtml(ev.role)}):</strong> ${escapeHtml(ev.message)}`;
    consoleEl.appendChild(div);
    consoleEl.scrollTop = consoleEl.scrollHeight;
  };

  try {
    const trip = await api.planTripStream(
      {
        destination: dest,
        days,
        pace,
        transport,
        budget: "moderate",
        vibes: vibes.length ? vibes : ["hot_tiktok", "cozy_cafe", "local_food"],
      },
      pushMsg
    );

    audio.playSwapChime();
    state.summaries = await api.listTrips();
    state.currentTrip = trip;
    state.currentDayIndex = 0;
    state.selectedSlotId = trip.days[0]?.slots[0]?.slot_id ?? null;
    state.openBackupSlots.clear();
    renderAllCurrentDay();

    setTimeout(() => {
      document.getElementById("planner-modal")!.classList.remove("open");
    }, 650);
  } catch (err) {
    const div = document.createElement("div");
    div.className = "crew-msg";
    div.style.background = "#ffe4dc";
    div.textContent = `⚠️ ${(err as Error).message}`;
    consoleEl.appendChild(div);
  } finally {
    state.planningBusy = false;
    submitBtn.disabled = false;
    submitBtn.textContent = "🐾 Bắt đầu lên lộ trình tuyến tính!";
  }
}

function renderCrewLogModal(): void {
  const body = document.getElementById("crew-log-body")!;
  const trip = state.currentTrip;
  if (!trip) {
    body.innerHTML = `<div class="crew-msg">Chưa có lịch trình nào được chọn.</div>`;
    return;
  }

  const header = `<div class="crew-msg" style="background:#e5f5e6">
    <strong>📦 Nguồn dữ liệu:</strong> ${escapeHtml(trip.data_sources.join(" · "))}<br/>
    <strong>🤖 Engine:</strong> ${escapeHtml(trip.llm_provider_used)}
  </div>`;

  const logs = trip.crew_log
    .map(
      (ev) => `
      <div class="crew-msg">
        <strong>${ev.emoji} ${escapeHtml(ev.agent)} · ${escapeHtml(ev.role)}:</strong>
        ${escapeHtml(ev.message)}
      </div>`
    )
    .join("");

  body.innerHTML = header + logs;
}

async function loadTripById(tripId: string): Promise<void> {
  stopTour();
  state.openBackupSlots.clear();
  state.currentTrip = await api.getTrip(tripId);
  state.currentDayIndex = 0;
  state.selectedSlotId = state.currentTrip.days[0]?.slots[0]?.slot_id ?? null;
  renderAllCurrentDay();
}

function formatCount(n: number): string {
  if (n >= 1000) return `${(n / 1000).toFixed(1)}k`;
  return String(n);
}

function escapeHtml(s: string): string {
  return s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c] ?? c));
}

async function boot(): Promise<void> {
  mountShell();
  const isLive = await api.detectMode();
  const chip = document.getElementById("mode-chip")!;
  if (isLive) {
    chip.textContent = "🟢 Live Multi-Agent";
    chip.classList.remove("static");
  } else {
    chip.textContent = "🏝️ Static Showcase";
    chip.classList.add("static");
  }

  state.summaries = await api.listTrips();
  if (state.summaries.length > 0) {
    await loadTripById(state.summaries[0].trip_id);
  }
}

void boot();
