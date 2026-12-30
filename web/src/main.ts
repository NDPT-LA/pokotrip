import "./styles/main.css";
import { PokoApiClient } from "./api";
import { CozyAudio } from "./audio";
import { getCityPlannerPreset } from "./cityPresets";
import { CozyIslandScene } from "./scene/CozyIslandScene";
import { CozyRealMap } from "./scene/CozyRealMap";
import {
  CATEGORY_META,
  type AgendaSlot,
  type AgentEvent,
  type BudgetTier,
  type CafeStyle,
  type DayPlan,
  type MustTryItem,
  type PhotoKind,
  type PlaceCandidate,
  type PlacePhoto,
  type StartScheduleMode,
  type StayStyle,
  type TimeOfDay,
  type TravelFocus,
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
  activeTab: "day" | "must_try" | "practical";
  stageMode: "map" | "island3d";
  selectedSlotId: string | null;
  openBackupSlots: Set<string>;
  slotPhotoFilter: Record<string, "all" | PhotoKind>;
  lightbox: {
    placeName: string;
    photos: PlacePhoto[];
    index: number;
  } | null;
  stampedMustTry: Set<string>;
  tourTimer: number | null;
  planningBusy: boolean;
}

const PHOTO_KIND_META: Record<PhotoKind, { emoji: string; label: string; cls: string }> = {
  space: { emoji: "🏠", label: "Không gian", cls: "pk-space" },
  food: { emoji: "🍜", label: "Món & Nước", cls: "pk-food" },
  menu: { emoji: "📋", label: "Menu", cls: "pk-menu" },
  checkin: { emoji: "📸", label: "Check-in", cls: "pk-checkin" },
};

function loadStampedItems(): Set<string> {
  try {
    const raw = localStorage.getItem("pokotrip_stamps");
    if (raw) return new Set(JSON.parse(raw) as string[]);
  } catch {
    // ignore storage restrictions
  }
  return new Set();
}

function saveStampedItems(stamps: Set<string>): void {
  try {
    localStorage.setItem("pokotrip_stamps", JSON.stringify(Array.from(stamps)));
  } catch {
    // ignore
  }
}

const state: AppState = {
  summaries: [],
  currentTrip: null,
  currentDayIndex: 0,
  activeTab: "day",
  stageMode: "map",
  selectedSlotId: null,
  openBackupSlots: new Set(),
  slotPhotoFilter: {},
  lightbox: null,
  stampedMustTry: loadStampedItems(),
  tourTimer: null,
  planningBusy: false,
};

let realMap: CozyRealMap;
let islandScene: CozyIslandScene | null = null;

function mountShell(): void {
  const root = document.getElementById("app")!;
  root.innerHTML = `
    <div id="layout-root" class="layout mobile-split">
      <aside class="nook-panel">
        <header class="nook-header">
          <div class="top-bar-row">
            <div class="brand-compact" title="PokoTrip — Đảo Lịch Trình Du Lịch Multi-Agent">
              <div class="brand-badge">🌿</div>
              <span class="brand-name">PokoTrip</span>
              <span id="mode-dot" class="mode-dot" title="Đang kết nối..."></span>
            </div>
            <div class="trip-select-wrap">
              <select id="trip-select" class="trip-select" aria-label="Chọn lịch trình"></select>
            </div>
            <button type="button" id="btn-open-planner" class="btn-new-trip">+ Mới</button>
          </div>

          <nav id="primary-tabs" class="primary-tabs" role="tablist"></nav>
          <div id="day-strip" class="day-strip"></div>
        </header>

        <main id="timeline-scroll" class="timeline-scroll"></main>
      </aside>

      <section class="stage-wrapper">
        <div id="map-host" class="map-host"></div>
        <div id="island3d-wrap" class="island3d-wrap" style="display:none">
          <div id="canvas-host"></div>
          <div id="pin-layer" class="pin-layer"></div>
        </div>

        <div class="stage-hud-top">
          <div class="stage-mode-switch" role="tablist">
            <button id="btn-mode-map" class="mode-switch-btn active" type="button">🗺️ Bản đồ thật</button>
            <button id="btn-mode-3d" class="mode-switch-btn" type="button">🏝️ Đảo 3D</button>
          </div>
          <button id="btn-tod" class="hud-pill" type="button" title="Đổi ánh sáng đảo 3D" style="display:none">🌤️ Sáng</button>
          <button id="btn-reset-cam" class="hud-pill" type="button">🎯 Xem toàn tuyến</button>
          <button id="btn-open-crew" class="hud-pill" type="button">🐾 6 Agent</button>
          <button id="btn-audio" class="hud-pill" type="button">🔊</button>
        </div>

        <!-- Rich On-Map Stop Action Card (collapsible so map is ALWAYS clear & unobstructed!) -->
        <div id="stop-action-card" class="stop-action-card">
          <div class="sac-header">
            <div class="sac-title-col">
              <div class="sac-title-inline">
                <span id="sac-badge" class="sac-badge">🌿 PokoTrip</span>
                <h3 id="sac-place-name">Chọn một điểm dừng trên bản đồ</h3>
              </div>
              <div id="sac-meta" class="sac-meta">Xem đường đi thực tế, món nên ăn và chặng tiếp theo ngay tại đây</div>
            </div>
            <div class="sac-nav-btns">
              <button id="btn-toggle-sac" class="sac-step-btn" type="button" title="Thu gọn / Mở rộng thẻ">▼</button>
              <button id="btn-prev-stop" class="sac-step-btn" type="button" title="Điểm trước">◀</button>
              <button id="btn-next-stop" class="sac-step-btn primary" type="button" title="Điểm kế tiếp">Tiếp ▶</button>
            </div>
          </div>
          <div id="sac-body" class="sac-body"></div>
          <div id="sac-footer" class="sac-footer"></div>
        </div>
      </section>

      <!-- Mobile-only bottom view switcher (visible <= 740px) -->
      <nav class="mobile-view-bar" aria-label="Chuyển chế độ xem trên điện thoại">
        <button type="button" class="mobile-view-btn" data-mobile-view="mobile-agenda">📋 Lịch trình</button>
        <button type="button" class="mobile-view-btn active" data-mobile-view="mobile-split">🌗 Chia đôi</button>
        <button type="button" class="mobile-view-btn" data-mobile-view="mobile-map">🗺️ Toàn bản đồ</button>
      </nav>
    </div>

    <!-- Modal: Create New Trip with 5 Agents -->
    <div id="planner-modal" class="modal-backdrop">
      <div class="modal-card">
        <div class="modal-head">
          <h2>✨ Triệu hồi 6 Agent lên lịch mới</h2>
          <button id="btn-close-planner" class="btn-close" type="button">✕</button>
        </div>
        <div id="static-mode-warning" class="static-notice" style="display:none">
          🏝️ Bạn đang xem bản <strong>Static Showcase</strong> (GitHub Pages). Bạn vẫn có thể xem 3 đảo mẫu, chạy tour và <strong>đổi quán thay thế trực tiếp</strong>! Để gọi đội 5 Agent quét OpenStreetMap + TikTok cho điểm đến bất kỳ, chạy <code>uv run pokotrip serve</code> trên máy nhé.
        </div>
        <form id="planner-form">
          <div class="form-group">
            <label for="inp-dest">Bạn muốn đi đâu?</label>
            <input id="inp-dest" class="text-input" placeholder="Ví dụ: Đà Lạt, Trường Châu, Đà Nẵng, Hội An, Sài Gòn, Tokyo..." value="Đà Lạt" required />
            <div class="quick-cities">
              ${["Đà Lạt", "Trường Châu", "Đà Nẵng", "Hội An", "Sài Gòn", "Hà Nội", "Tokyo", "Bangkok"]
                .map((c) => `<button type="button" class="chip-btn city-quick" data-city="${c}">${c}</button>`)
                .join("")}
            </div>
            <div id="city-transport-hint" class="city-hint-note"></div>
          </div>

          <div class="form-group">
            <label>🎯 Mục tiêu chuyến đi của bạn (đổi hẳn cách xếp lịch!)</label>
            <div class="vibe-chips" id="focus-chips">
              <button type="button" class="chip-btn selected" data-focus="balanced">⚖️ Cân bằng tất cả</button>
              <button type="button" class="chip-btn" data-focus="photo">📸 Chụp hình / Sống ảo</button>
              <button type="button" class="chip-btn" data-focus="foodie">🍜 Ăn sập / Food Tour</button>
              <button type="button" class="chip-btn" data-focus="explore">🎢 Đi chơi / Khám phá</button>
            </div>
          </div>

          <div class="form-row-3">
            <div class="form-group">
              <label for="inp-days">Số ngày (1–14)</label>
              <div class="stepper-box">
                <button type="button" class="stepper-btn" data-step-target="inp-days" data-step-delta="-1">−</button>
                <input id="inp-days" type="number" class="stepper-input" min="1" max="14" value="2" />
                <button type="button" class="stepper-btn" data-step-target="inp-days" data-step-delta="1">+</button>
              </div>
            </div>
            <div class="form-group">
              <label for="inp-group">Số người (1–30)</label>
              <div class="stepper-box">
                <button type="button" class="stepper-btn" data-step-target="inp-group" data-step-delta="-1">−</button>
                <input id="inp-group" type="number" class="stepper-input" min="1" max="30" value="2" />
                <button type="button" class="stepper-btn" data-step-target="inp-group" data-step-delta="1">+</button>
              </div>
            </div>
            <div class="form-group">
              <label for="inp-budget">Ngân sách</label>
              <select id="inp-budget" class="select-input">
                <option value="flexible" selected>✨ Linh hoạt</option>
                <option value="budget">💸 Tiết kiệm</option>
                <option value="moderate">💰 Vừa phải</option>
                <option value="treat">💎 Thoải mái</option>
                <option value="custom">✍️ Tự nhập...</option>
              </select>
            </div>
          </div>

          <div class="form-group" id="custom-budget-group" style="display:none">
            <label for="inp-custom-budget">Mức ngân sách mong muốn / người</label>
            <input id="inp-custom-budget" class="text-input" placeholder="VD: 1.5tr/người, dưới 800k/ngày, thoải mái..." />
          </div>

          <div class="form-row-3">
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
                <option value="auto" selected>✨ Theo nơi</option>
                <option value="scooter">🛵 Xe máy</option>
                <option value="walk">🚶 Đi bộ/Đạp xe</option>
                <option value="taxi">🚕 Taxi / Grab</option>
                <option value="car">🚗 Ô tô tự lái</option>
                <option value="transit">🚆 Tàu / Bus</option>
              </select>
            </div>
            <div class="form-group">
              <label for="inp-stay">Chỗ ở</label>
              <select id="inp-stay" class="select-input">
                <option value="any" selected>✨ Tuỳ chọn</option>
                <option value="homestay">🏡 Homestay</option>
                <option value="hotel">🏨 Khách sạn</option>
                <option value="resort">🌴 Resort/Villa</option>
                <option value="budget">🎒 Tiết kiệm</option>
                <option value="none">✅ Đã có phòng</option>
              </select>
            </div>
          </div>

          <div class="form-group">
            <label id="lbl-schedule-mode">⏰ Mốc khởi hành gợi ý cho Đà Lạt</label>
            <div class="schedule-mode-row">
              <div class="vibe-chips" id="start-mode-chips"></div>
              <div class="start-time-picker">
                <label for="inp-start-time">Giờ đi:</label>
                <input id="inp-start-time" type="time" class="time-input" value="07:30" />
              </div>
            </div>
          </div>

          <div class="form-group" id="must-try-preview-group" style="display:none">
            <label id="lbl-must-try-preview">🏅 Phải ăn / thử (bấm để ghim vào lịch)</label>
            <div class="vibe-chips" id="pinned-must-try-chips"></div>
          </div>

          <div class="form-group" id="cafe-style-group">
            <label>Gu quán Cà phê</label>
            <div class="vibe-chips" id="cafe-style-chips">
              <button type="button" class="chip-btn" data-cafe="view">🏞️ Lấy view đẹp / sống ảo</button>
              <button type="button" class="chip-btn" data-cafe="quality">☕ Quán ngon / Specialty</button>
              <button type="button" class="chip-btn selected" data-cafe="both">✨ Cả view lẫn ngon</button>
            </div>
          </div>

          <div class="form-group" id="cuisine-group">
            <label>Gu Ăn uống (chọn nhiều)</label>
            <div class="vibe-chips" id="cuisine-chips">
              <button type="button" class="chip-btn selected" data-cuisine="local">🥢 Đặc sản local</button>
              <button type="button" class="chip-btn selected" data-cuisine="noodle_soup">🍜 Món nước</button>
              <button type="button" class="chip-btn" data-cuisine="japanese">🍣 Món Nhật</button>
              <button type="button" class="chip-btn" data-cuisine="western">🍝 Món Âu / Brunch</button>
              <button type="button" class="chip-btn" data-cuisine="bbq_seafood">🔥 Nướng / Hải sản</button>
              <button type="button" class="chip-btn" data-cuisine="street_food">🍡 Ăn vặt / Đêm</button>
            </div>
          </div>

          <div class="form-group">
            <label for="inp-notes">Ghi chú sở thích thêm (tuỳ chọn)</label>
            <input id="inp-notes" class="text-input" placeholder="VD: không ăn cay, thích quán ngồi mát, cần chỗ đậu ô tô..." />
          </div>

          <button id="btn-submit-plan" class="btn-submit-plan" type="submit">
            🐾 Lên lịch + Phòng ở + Thuê xe + Combo!
          </button>
        </form>
        <div id="crew-console" class="crew-console" style="display:none"></div>
      </div>
    </div>

    <!-- Modal: Crew Log Inspector -->
    <div id="crew-modal" class="modal-backdrop">
      <div class="modal-card">
        <div class="modal-head">
          <h2>🐾 Nhật ký làm việc của đội 6 Agent</h2>
          <button id="btn-close-crew" class="btn-close" type="button">✕</button>
        </div>
        <div id="crew-log-body" class="crew-console" style="max-height:58vh"></div>
      </div>
    </div>

    <!-- Modal: Cozy Photo Lightbox -->
    <div id="photo-lightbox" class="modal-backdrop lightbox-backdrop">
      <div class="lightbox-card">
        <div class="lightbox-head">
          <div class="lightbox-title-wrap">
            <span id="lb-kind-badge" class="photo-kind-pill pk-space">🏠 Không gian</span>
            <h3 id="lb-place-name">Ảnh thực tế</h3>
            <span id="lb-counter" class="lb-counter">1 / 1</span>
          </div>
          <button id="btn-close-lightbox" class="btn-close" type="button" aria-label="Đóng">✕</button>
        </div>
        <div class="lightbox-stage">
          <button id="btn-lb-prev" class="lb-nav-btn prev" type="button" aria-label="Ảnh trước">◀</button>
          <img id="lb-img" class="lb-img" alt="Ảnh thực tế địa điểm" referrerpolicy="no-referrer" />
          <button id="btn-lb-next" class="lb-nav-btn next" type="button" aria-label="Ảnh tiếp theo">▶</button>
        </div>
        <div class="lightbox-meta">
          <p id="lb-caption" class="lb-caption"></p>
          <a id="lb-source-link" class="btn-link-map" href="#" target="_blank" rel="noopener noreferrer">🔗 Nguồn ảnh ↗</a>
        </div>
        <div id="lb-thumbs" class="lb-thumbs"></div>
      </div>
    </div>
  `;

  realMap = new CozyRealMap(
    document.getElementById("map-host")!,
    (slotId) => selectSlot(slotId, true),
    (slotId, backupPlaceId) => void performSwapBackup(slotId, backupPlaceId)
  );

  bindGlobalControls();
}

function ensure3DIsland(): CozyIslandScene {
  if (!islandScene) {
    islandScene = new CozyIslandScene(
      document.getElementById("canvas-host")!,
      document.getElementById("pin-layer")!,
      (slotId) => selectSlot(slotId, true)
    );
  }
  return islandScene;
}

function switchStageMode(mode: "map" | "island3d"): void {
  state.stageMode = mode;
  const mapHost = document.getElementById("map-host")!;
  const wrap3d = document.getElementById("island3d-wrap")!;
  const todBtn = document.getElementById("btn-tod")!;
  const btnMap = document.getElementById("btn-mode-map")!;
  const btn3d = document.getElementById("btn-mode-3d")!;

  btnMap.classList.toggle("active", mode === "map");
  btn3d.classList.toggle("active", mode === "island3d");

  if (mode === "map") {
    mapHost.style.display = "block";
    wrap3d.style.display = "none";
    todBtn.style.display = "none";
    realMap.invalidateSize();
    const day = getCurrentDay();
    if (day) {
      realMap.loadDay(day, state.selectedSlotId ?? undefined);
    }
  } else {
    mapHost.style.display = "none";
    wrap3d.style.display = "block";
    todBtn.style.display = "inline-flex";
    const scene = ensure3DIsland();
    const day = getCurrentDay();
    if (day && state.currentTrip) {
      scene.loadDay(day, state.currentTrip.island_theme, state.selectedSlotId ?? undefined);
    }
  }
  audio.playPop(mode === "map" ? 640 : 560);
}

function bindGlobalControls(): void {
  const todOrder: TimeOfDay[] = ["dawn", "morning", "midday", "afternoon", "sunset", "night"];
  const todLabels: Record<TimeOfDay, string> = {
    dawn: "☁️ Bình minh (Săn mây)",
    morning: "🌤️ Sáng",
    midday: "☀️ Trưa",
    afternoon: "🍯 Chiều",
    sunset: "🌅 Hoàng hôn",
    night: "🌙 Đêm sao",
  };
  let todIdx = 0;

  document.getElementById("btn-mode-map")!.addEventListener("click", () => switchStageMode("map"));
  document.getElementById("btn-mode-3d")!.addEventListener("click", () => switchStageMode("island3d"));

  document.getElementById("btn-tod")!.addEventListener("click", () => {
    todIdx = (todIdx + 1) % todOrder.length;
    const tod = todOrder[todIdx];
    islandScene?.setTimeOfDay(tod);
    document.getElementById("btn-tod")!.textContent = todLabels[tod];
    audio.playPop(620);
  });

  document.getElementById("btn-reset-cam")!.addEventListener("click", () => {
    if (state.stageMode === "map") realMap.fitFullRoute(true);
    else islandScene?.resetCamera();
    audio.playPop(500);
  });

  document.getElementById("btn-audio")!.addEventListener("click", (e) => {
    audio.enabled = !audio.enabled;
    (e.currentTarget as HTMLButtonElement).textContent = audio.enabled ? "🔊" : "🔇";
    if (audio.enabled) audio.playPop(660);
  });

  document.getElementById("btn-prev-stop")!.addEventListener("click", () => stepSlot(-1));
  document.getElementById("btn-next-stop")!.addEventListener("click", () => stepSlot(1));

  // Mobile bottom view switcher (Agenda full / Split / Map full)
  const layoutRoot = document.getElementById("layout-root")!;
  document.querySelectorAll<HTMLButtonElement>(".mobile-view-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const view = btn.dataset.mobileView ?? "mobile-split";
      layoutRoot.classList.remove("mobile-agenda", "mobile-split", "mobile-map");
      layoutRoot.classList.add(view);
      document.querySelectorAll(".mobile-view-btn").forEach((b) => b.classList.toggle("active", b === btn));
      if (view !== "mobile-agenda") {
        realMap.invalidateSize();
      }
      audio.playPop(600);
    });
  });

  // Collapsible Stop Action Card (starts compact on narrower/shorter panes so map stays 90% open!)
  const sacEl = document.getElementById("stop-action-card")!;
  const toggleSacBtn = document.getElementById("btn-toggle-sac")!;
  const setSacCollapsed = (collapsed: boolean) => {
    sacEl.classList.toggle("collapsed", collapsed);
    toggleSacBtn.textContent = collapsed ? "▲" : "▼";
    toggleSacBtn.title = collapsed ? "Mở chi tiết chặng" : "Thu gọn để xem bản đồ rộng hơn";
  };
  setSacCollapsed(window.innerWidth < 1180 || window.innerHeight < 760);
  toggleSacBtn.addEventListener("click", () => {
    setSacCollapsed(!sacEl.classList.contains("collapsed"));
    audio.playPop(540);
  });

  // Open Planner Modal button in compact top bar
  document.getElementById("btn-open-planner")!.addEventListener("click", () => {
    document.getElementById("static-mode-warning")!.style.display = api.isLive ? "none" : "block";
    document.getElementById("planner-modal")!.classList.add("open");
    audio.playPop(640);
  });

  // Compact Trip Selector dropdown
  document.getElementById("trip-select")!.addEventListener("change", async (e) => {
    const id = (e.currentTarget as HTMLSelectElement).value;
    if (id) {
      audio.playPop(540);
      await loadTripById(id);
    }
  });

  // Planner Modal
  const plannerModal = document.getElementById("planner-modal")!;
  document.getElementById("btn-close-planner")!.addEventListener("click", () => {
    if (!state.planningBusy) plannerModal.classList.remove("open");
  });
  plannerModal.addEventListener("click", (e) => {
    if (e.target === plannerModal && !state.planningBusy) plannerModal.classList.remove("open");
  });

  const destInput = document.getElementById("inp-dest") as HTMLInputElement;
  destInput.addEventListener("input", () => {
    syncPlannerFormToCity(destInput.value, false);
  });

  document.querySelectorAll<HTMLButtonElement>(".city-quick").forEach((btn) => {
    btn.addEventListener("click", () => {
      const city = btn.dataset.city ?? "";
      destInput.value = city;
      syncPlannerFormToCity(city, true);
      audio.playPop(560);
    });
  });

  document.querySelectorAll<HTMLButtonElement>("#cuisine-chips .chip-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      btn.classList.toggle("selected");
      audio.playPop(580);
    });
  });

  document.querySelectorAll<HTMLButtonElement>("#focus-chips .chip-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#focus-chips .chip-btn").forEach((b) => b.classList.remove("selected"));
      btn.classList.add("selected");
      const focus = (btn.dataset.focus ?? "balanced") as TravelFocus;
      // Gently align cafe style when user chooses photo-first vs foodie-first
      if (focus === "photo") {
        document.querySelectorAll<HTMLButtonElement>("#cafe-style-chips .chip-btn").forEach((b) => {
          b.classList.toggle("selected", b.dataset.cafe === "view");
        });
      } else if (focus === "foodie") {
        document.querySelectorAll<HTMLButtonElement>("#cafe-style-chips .chip-btn").forEach((b) => {
          b.classList.toggle("selected", b.dataset.cafe === "quality");
        });
      }
      audio.playPop(620);
    });
  });

  document.querySelectorAll<HTMLButtonElement>("#cafe-style-chips .chip-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#cafe-style-chips .chip-btn").forEach((b) => b.classList.remove("selected"));
      btn.classList.add("selected");
      audio.playPop(610);
    });
  });

  // Number stepper buttons (- / +) for flexible days & group size
  document.querySelectorAll<HTMLButtonElement>(".stepper-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const targetId = btn.dataset.stepTarget!;
      const delta = Number(btn.dataset.stepDelta ?? 0);
      const inp = document.getElementById(targetId) as HTMLInputElement;
      const min = Number(inp.min || 1);
      const max = Number(inp.max || 30);
      const cur = Number(inp.value || min);
      inp.value = String(Math.max(min, Math.min(max, cur + delta)));
      audio.playPop(delta > 0 ? 630 : 510);
    });
  });

  // Toggle inline custom budget field when user picks "✍️ Tự nhập..."
  const budgetSel = document.getElementById("inp-budget") as HTMLSelectElement;
  const customBudgetGroup = document.getElementById("custom-budget-group")!;
  budgetSel.addEventListener("change", () => {
    customBudgetGroup.style.display = budgetSel.value === "custom" ? "block" : "none";
    if (budgetSel.value === "custom") {
      (document.getElementById("inp-custom-budget") as HTMLInputElement).focus();
    }
  });

  syncPlannerFormToCity(destInput.value, true);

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

  // Cozy Photo Lightbox Controls
  const lbModal = document.getElementById("photo-lightbox")!;
  document.getElementById("btn-close-lightbox")!.addEventListener("click", closeLightbox);
  lbModal.addEventListener("click", (e) => {
    if (e.target === lbModal) closeLightbox();
  });
  document.getElementById("btn-lb-prev")!.addEventListener("click", () => stepLightbox(-1));
  document.getElementById("btn-lb-next")!.addEventListener("click", () => stepLightbox(1));
  window.addEventListener("keydown", (e) => {
    if (!state.lightbox) return;
    if (e.key === "Escape") closeLightbox();
    else if (e.key === "ArrowLeft") stepLightbox(-1);
    else if (e.key === "ArrowRight") stepLightbox(1);
  });
}

function getCurrentDay(): DayPlan | null {
  if (!state.currentTrip) return null;
  return state.currentTrip.days[state.currentDayIndex] ?? state.currentTrip.days[0] ?? null;
}

function renderTripSwitcher(): void {
  const selectEl = document.getElementById("trip-select") as HTMLSelectElement;
  const themeEmoji: Record<string, string> = {
    highland_pine: "🌲",
    sunny_street: "☀️",
    sakura_town: "🌸",
    coastal_breeze: "🌊",
  };

  selectEl.innerHTML = state.summaries
    .map((s) => {
      const icon = themeEmoji[s.island_theme] ?? "🏝️";
      const selected = state.currentTrip?.trip_id === s.trip_id ? "selected" : "";
      return `<option value="${escapeHtml(s.trip_id)}" ${selected}>${icon} ${escapeHtml(s.destination)} (${s.days_count}N · ${s.stops_count} điểm)</option>`;
    })
    .join("");
}

function renderDayControls(): void {
  const primaryTabsEl = document.getElementById("primary-tabs")!;
  const dayStripEl = document.getElementById("day-strip")!;
  const trip = state.currentTrip;
  const day = getCurrentDay();
  if (!trip || !day) {
    primaryTabsEl.innerHTML = "";
    dayStripEl.innerHTML = "";
    return;
  }

  const mustTryList = trip.must_try ?? [];
  const souvenirList = trip.souvenirs ?? [];
  const stampedCount = mustTryList.filter((m) => state.stampedMustTry.has(`${trip.trip_id}:${m.item_id}`)).length;
  const boughtCount = souvenirList.filter((s) => state.stampedMustTry.has(`${trip.trip_id}:gift:${s.item_id}`)).length;
  const totalCheck = mustTryList.length + souvenirList.length;

  primaryTabsEl.innerHTML = `
    <button type="button" class="ptab ${state.activeTab === "day" ? "active" : ""}" data-ptab="day">📅 Lịch trình</button>
    <button type="button" class="ptab ${state.activeTab === "must_try" ? "active" : ""}" data-ptab="must_try">🏅 Thử & Quà (${stampedCount + boughtCount}/${totalCheck})</button>
    <button type="button" class="ptab ${state.activeTab === "practical" ? "active" : ""}" data-ptab="practical">🏡 Phòng & Chi phí</button>
  `;

  primaryTabsEl.querySelectorAll<HTMLButtonElement>(".ptab").forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = btn.dataset.ptab as "day" | "must_try" | "practical";
      if (target !== "day") stopTour();
      state.activeTab = target;
      audio.playPop(target === "day" ? 590 : 640);
      renderDayControls();
      renderTimeline();
    });
  });

  if (state.activeTab === "day") {
    dayStripEl.style.display = "flex";
    const playing = state.tourTimer !== null;
    const dayBtns = trip.days
      .map(
        (d, idx) =>
          `<button type="button" class="day-pill ${idx === state.currentDayIndex ? "active" : ""}" data-day-idx="${idx}">Ngày ${d.day}</button>`
      )
      .join("");
    dayStripEl.innerHTML = `
      <div class="day-pills-scroll">${dayBtns}</div>
      <button type="button" id="btn-tour-toggle" class="btn-tour ${playing ? "playing" : ""}">
        ${playing ? "⏸ Dừng" : "▶ Đi thử"}
      </button>
    `;

    dayStripEl.querySelectorAll<HTMLButtonElement>(".day-pill").forEach((btn) => {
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
  } else {
    dayStripEl.style.display = "none";
    dayStripEl.innerHTML = "";
  }
}

function renderTimeline(): void {
  const container = document.getElementById("timeline-scroll")!;
  if (state.activeTab === "must_try" && state.currentTrip) {
    renderMustTryStampPanel(container, state.currentTrip);
    return;
  }
  if (state.activeTab === "practical" && state.currentTrip?.practical_guide) {
    renderPracticalGuidePanel(container, state.currentTrip);
    return;
  }

  const day = getCurrentDay();
  const trip = state.currentTrip;
  if (!day || !trip) {
    container.innerHTML = "";
    return;
  }

  const groupCount = trip.group_size ?? 2;
  const parts: string[] = [
    `<div class="day-meta-banner scrollable-banner">
      <strong>${escapeHtml(day.title)}</strong>
      <span>${escapeHtml(day.theme_summary)}</span>
      <div class="linearity-pills">
        <span class="pill-mini linear-good">🧭 ${day.linearity_score}% tuyến tính</span>
        <span class="pill-mini">📏 ${day.total_distance_km} km</span>
        <span class="pill-mini">👥 ${groupCount} người</span>
        ${day.estimated_budget ? `<span class="pill-mini">💰 ${escapeHtml(day.estimated_budget)}</span>` : ""}
      </div>
    </div>`,
  ];
  for (const slot of day.slots) {
    const meta = CATEGORY_META[slot.category];
    const p = slot.primary;
    const isActive = slot.slot_id === state.selectedSlotId;
    const backupsOpen = state.openBackupSlots.has(slot.slot_id);
    const isHot = p.social_buzz_score >= 0.8 || p.trust_tier === "verified_map_and_social";
    const ratingStr = p.rating
      ? `⭐ ${p.rating.toFixed(1)}${p.review_count ? ` (${formatCount(p.review_count)})` : ""}`
      : "📍 OSM";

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

    const photos = p.photos ?? [];
    const photoSpots = p.photo_spots ?? [];
    const reviews = p.review_highlights ?? [];
    const activeFilter = state.slotPhotoFilter[slot.slot_id] ?? "all";
    const filteredPhotos =
      activeFilter === "all" ? photos : photos.filter((ph) => ph.kind === activeFilter);
    const visiblePhotos = filteredPhotos.length > 0 ? filteredPhotos : photos;

    const kindCounts: Record<PhotoKind, number> = { space: 0, food: 0, menu: 0, checkin: 0 };
    for (const ph of photos) {
      kindCounts[ph.kind] = (kindCounts[ph.kind] ?? 0) + 1;
    }

    const filterPillsHtml =
      photos.length > 0
        ? [
            `<button type="button" class="photo-filter-btn ${activeFilter === "all" ? "active" : ""}" data-photo-filter-slot="${slot.slot_id}" data-photo-kind="all">🖼️ Tất cả (${photos.length})</button>`,
            ...(["space", "food", "menu", "checkin"] as PhotoKind[])
              .filter((k) => kindCounts[k] > 0)
              .map((k) => {
                const km = PHOTO_KIND_META[k];
                return `<button type="button" class="photo-filter-btn ${activeFilter === k ? "active" : ""}" data-photo-filter-slot="${slot.slot_id}" data-photo-kind="${k}">${km.emoji} ${km.label} (${kindCounts[k]})</button>`;
              }),
          ].join("")
        : "";

    const photoStripHtml =
      visiblePhotos.length > 0
        ? `<div class="photo-gallery-block">
            <div class="photo-filter-row">${filterPillsHtml}</div>
            <div class="photo-strip">
              ${visiblePhotos
                .map((ph) => {
                  const km = PHOTO_KIND_META[ph.kind];
                  const origIdx = photos.indexOf(ph);
                  return `
                  <button type="button" class="photo-tile" data-open-lb-slot="${slot.slot_id}" data-open-lb-idx="${origIdx}" title="${escapeHtml(ph.caption || p.name)}">
                    <img src="${escapeHtml(ph.url)}" data-raw-src="${escapeHtml(ph.url)}" alt="${escapeHtml(ph.caption || p.name)}" loading="lazy" referrerpolicy="no-referrer" />
                    <span class="photo-kind-pill ${km.cls}">${km.emoji} ${km.label}</span>
                    ${ph.caption ? `<span class="photo-cap">${escapeHtml(ph.caption)}</span>` : ""}
                  </button>`;
                })
                .join("")}
            </div>
          </div>`
        : "";

    const photoSpotsHtml =
      photoSpots.length > 0
        ? `<div class="photo-spots-box">
            <div class="photo-spots-head">📸 Góc chụp nổi bật & Mẹo check-in</div>
            <ul class="photo-spots-list">
              ${photoSpots
                .slice(0, 3)
                .map(
                  (sp) => `
                  <li>
                    <div class="spot-title-row">
                      <strong>${escapeHtml(sp.title)}</strong>
                      ${sp.best_light ? `<span class="spot-light-pill">☀️ ${escapeHtml(sp.best_light)}</span>` : ""}
                    </div>
                    <p>${escapeHtml(sp.angle_tip)}</p>
                  </li>`
                )
                .join("")}
            </ul>
          </div>`
        : "";

    const reviewsHtml =
      reviews.length > 0
        ? `<div class="review-box">
            <div class="review-head">💬 Review thực tế từ khách đi trước</div>
            ${reviews
              .slice(0, 2)
              .map(
                (rv) => `
                <div class="review-item">
                  <div class="review-meta">
                    <strong>${escapeHtml(rv.author)}</strong>
                    ${rv.rating ? `<span class="review-stars">⭐ ${rv.rating.toFixed(1)}</span>` : ""}
                    ${rv.url ? `<a href="${escapeHtml(rv.url)}" target="_blank" rel="noopener noreferrer">Xem bài ↗</a>` : ""}
                  </div>
                  <p>“${escapeHtml(rv.text)}”</p>
                </div>`
              )
              .join("")}
          </div>`
        : "";

    const quickMedia = buildQuickMediaLinks(p, trip.destination);
    const compactThumbHtml =
      photos.length > 0
        ? `<div class="compact-thumb-wrap">
            <img src="${escapeHtml(photos[0].url)}" data-raw-src="${escapeHtml(photos[0].url)}" alt="${escapeHtml(p.name)}" loading="lazy" referrerpolicy="no-referrer" />
            <span class="compact-thumb-count">📷 ${photos.length}</span>
          </div>`
        : "";

    parts.push(`
      <article class="slot-card ${isActive ? "active" : "compact"}" data-slot-id="${slot.slot_id}">
        <div class="slot-top">
          <span class="slot-time-badge" style="background:${meta.bg};color:${meta.color}">
            <span class="slot-num">${slot.order}</span>
            ${meta.emoji} ${slot.start_time}–${slot.end_time} · ${escapeHtml(slot.label)}
          </span>
          <div class="slot-badges">
            ${isHot ? `<span class="badge-hot">🔥 Hot</span>` : ""}
            <span class="badge-rating">${ratingStr}</span>
          </div>
        </div>

        <h3 class="slot-place-name">${escapeHtml(p.name)}</h3>
        <div class="slot-subline">
          ${slot.leave_prev_at ? `<span class="clock-inline">⏰ Đi ${escapeHtml(slot.leave_prev_at)}</span>` : ""}
          <span class="slot-address-inline">📍 ${escapeHtml(p.address)}</span>
        </div>

        ${
          !isActive
            ? `<div class="slot-compact-preview">
                <div class="compact-text-col">
                  <span class="compact-dish">${escapeHtml(p.signature_items[0] || slot.why_picked)}</span>
                  <span class="compact-more">${photos.length > 0 ? `Xem ${photos.length} ảnh thật & chi tiết ▾` : "Xem chi tiết ▾"}</span>
                </div>
                ${compactThumbHtml}
              </div>`
            : `
            ${photoStripHtml}
            <p class="slot-why">${escapeHtml(slot.why_picked)}</p>
            <div class="sig-tags">${sigChips}</div>
            ${photoSpotsHtml}
            ${
              slot.recommended_combo
                ? `<div class="combo-box">
                    <div class="combo-head">
                      <strong>🥢 ${escapeHtml(slot.recommended_combo.title)}</strong>
                      <span class="combo-price">${escapeHtml(slot.recommended_combo.estimated_total_vnd)} (${escapeHtml(slot.recommended_combo.per_person_vnd)})</span>
                    </div>
                    <ul class="combo-list">
                      ${slot.recommended_combo.items.map((it) => `<li>${escapeHtml(it)}</li>`).join("")}
                    </ul>
                    ${slot.recommended_combo.note ? `<div class="combo-note">${escapeHtml(slot.recommended_combo.note)}</div>` : ""}
                  </div>`
                : ""
            }
            ${reviewsHtml}
            ${slot.insider_tip ? `<div class="slot-tip">💡 ${escapeHtml(slot.insider_tip)}</div>` : ""}
            ${slot.what_next_note ? `<div class="next-step-box">➡️ ${escapeHtml(slot.what_next_note)}</div>` : ""}

            <div class="slot-actions">
              <a class="btn-link-map" href="${escapeHtml(p.maps_url)}" target="_blank" rel="noopener noreferrer">
                🗺️ Maps ↗
              </a>
              <a class="btn-link-media" href="${escapeHtml(quickMedia.menuSearchUrl)}" target="_blank" rel="noopener noreferrer">
                📋 Menu ↗
              </a>
              <a class="btn-link-media" href="${escapeHtml(quickMedia.tiktokUrl)}" target="_blank" rel="noopener noreferrer">
                🎵 Check-in ↗
              </a>
              ${
                slot.backups.length > 0
                  ? `<button type="button" class="btn-toggle-backup" data-toggle-backup="${slot.slot_id}">
                      🔄 Đổi quán (${slot.backups.length}) ${backupsOpen ? "▲" : "▼"}
                    </button>`
                  : ""
              }
            </div>

            ${
              slot.backups.length > 0
                ? `<div class="backup-drawer ${backupsOpen ? "open" : ""}">${backupsHtml}</div>`
                : ""
            }
          `
        }
      </article>
    `);

    if (slot.route_to_next) {
      const leg = slot.route_to_next;
      const modeIcon =
        leg.mode === "walk"
          ? "🚶 Đi bộ"
          : leg.mode === "transit"
          ? "🚆 Tàu / Bus"
          : leg.mode === "car"
          ? "🚗 Ô tô"
          : leg.mode === "scooter"
          ? "🛵 Xe máy"
          : "🚕 Taxi";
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

  // Attach resilient image fallback handlers (live proxy retry -> clean hide if dead)
  bindResilientImages(container);

  // Bind photo category filter pills
  container.querySelectorAll<HTMLButtonElement>("[data-photo-filter-slot]").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      const sid = btn.dataset.photoFilterSlot!;
      const kind = (btn.dataset.photoKind ?? "all") as "all" | PhotoKind;
      state.slotPhotoFilter[sid] = kind;
      audio.playPop(620);
      renderTimeline();
    });
  });

  // Bind photo tile click -> open cozy lightbox!
  container.querySelectorAll<HTMLButtonElement>("[data-open-lb-slot]").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.stopPropagation();
      const sid = btn.dataset.openLbSlot!;
      const idx = Number(btn.dataset.openLbIdx ?? 0);
      const targetSlot = day.slots.find((s) => s.slot_id === sid);
      if (targetSlot && (targetSlot.primary.photos?.length ?? 0) > 0) {
        openLightbox(targetSlot.primary.name, targetSlot.primary.photos!, idx);
      }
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
      const sid = btn.dataset.slotId!;
      const bid = btn.dataset.backupId!;
      btn.textContent = "Đang đổi...";
      btn.disabled = true;
      await performSwapBackup(sid, bid);
    });
  });
}

async function performSwapBackup(sid: string, bid: string): Promise<void> {
  if (!state.currentTrip) return;
  const dayObj = getCurrentDay();
  if (!dayObj) return;
  try {
    const updated = await api.swapBackup(state.currentTrip, dayObj.day, sid, bid);
    state.currentTrip = updated;
    audio.playSwapChime();
    renderAllCurrentDay(sid);
  } catch (err) {
    alert((err as Error).message);
  }
}

function stepSlot(delta: number): void {
  const day = getCurrentDay();
  if (!day || day.slots.length === 0) return;
  const curIdx = Math.max(0, day.slots.findIndex((s) => s.slot_id === state.selectedSlotId));
  const nextIdx = (curIdx + delta + day.slots.length) % day.slots.length;
  selectSlot(day.slots[nextIdx].slot_id, true);
}

function selectSlot(slotId: string, scrollCardIntoView: boolean): void {
  const day = getCurrentDay();
  if (!day) return;
  const slot = day.slots.find((s) => s.slot_id === slotId);
  if (!slot) return;

  state.selectedSlotId = slotId;
  if (state.stageMode === "map") {
    realMap.focusSlot(slotId, false);
  } else {
    islandScene?.focusSlot(slotId, false);
  }
  updateTodPill(slot.time_of_day);
  audio.playPop(560 + slot.order * 24);

  // Re-render timeline so the newly selected card expands cleanly while others stay compact & scannable!
  if (state.activeTab === "day") {
    renderTimeline();
    if (scrollCardIntoView) {
      const card = document.querySelector<HTMLElement>(`.slot-card[data-slot-id="${slotId}"]`);
      card?.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
  }

  renderStopActionCard(day, slot);
}

function renderStopActionCard(day: DayPlan, slot: AgendaSlot): void {
  const meta = CATEGORY_META[slot.category];
  const p = slot.primary;
  const idx = day.slots.findIndex((s) => s.slot_id === slot.slot_id);
  const nextSlot = idx >= 0 && idx < day.slots.length - 1 ? day.slots[idx + 1] : null;

  const badgeEl = document.getElementById("sac-badge")!;
  badgeEl.textContent = `${meta.emoji} Chặng #${slot.order}/${day.slots.length} · ${slot.start_time}–${slot.end_time}`;
  badgeEl.style.background = meta.bg;
  badgeEl.style.color = meta.color;

  document.getElementById("sac-place-name")!.textContent = p.name;
  const ratingTxt = p.rating ? `⭐ ${p.rating.toFixed(1)}` : "📍 OSM";
  const departTxt = slot.leave_prev_at ? `⏰ Xuất phát ${slot.leave_prev_at}` : "";
  document.getElementById("sac-meta")!.textContent = [departTxt, ratingTxt, p.estimated_cost_vnd, p.address].filter(Boolean).join(" · ");

  // Concrete "What to do / eat right here" bullets!
  const todos: string[] = [];
  if (p.signature_items.length > 0) {
    todos.push(`<strong>Nên thử ngay:</strong> ${escapeHtml(p.signature_items.slice(0, 3).join(" · "))}`);
  }
  if (slot.recommended_combo) {
    todos.push(
      `<strong>${escapeHtml(slot.recommended_combo.title)} (${escapeHtml(slot.recommended_combo.per_person_vnd)}):</strong> ${escapeHtml(slot.recommended_combo.items.slice(0, 2).join(", "))}`
    );
  } else {
    todos.push(`<strong>Hoạt động:</strong> ${escapeHtml(slot.why_picked)}`);
  }
  if (slot.insider_tip) {
    todos.push(`<strong>💡 Mẹo:</strong> ${escapeHtml(slot.insider_tip)}`);
  }

  const nextHtml = nextSlot && slot.route_to_next
    ? `<div class="sac-next-row">
        <span>➡️ <strong>Tiếp theo (#${nextSlot.order} ${escapeHtml(nextSlot.primary.name)}):</strong>
          ${slot.route_to_next.mode === "walk" ? "🚶 Đi bộ" : slot.route_to_next.mode === "transit" ? "🚆 Tàu/Bus" : slot.route_to_next.mode === "car" ? "🚗 Ô tô" : slot.route_to_next.mode === "scooter" ? "🛵 Xe máy" : "🚕 Taxi"}
          <strong>${slot.route_to_next.duration_min} phút</strong> (${slot.route_to_next.distance_km} km) · tới lúc ${escapeHtml(nextSlot.start_time)}
        </span>
      </div>`
    : `<div class="sac-next-row"><span>✨ <strong>Điểm cuối trong ngày!</strong> Nghỉ ngơi nạp pin sau ${escapeHtml(slot.end_time)}.</span></div>`;

  const sacPhotos = p.photos ?? [];
  const sacPhotoHtml =
    sacPhotos.length > 0
      ? `<div class="sac-photo-row">
          ${sacPhotos
            .slice(0, 4)
            .map((ph, pIdx) => {
              const km = PHOTO_KIND_META[ph.kind];
              return `<button type="button" class="sac-photo-thumb" data-sac-lb-idx="${pIdx}" title="${escapeHtml(ph.caption || p.name)}">
                <img src="${escapeHtml(ph.url)}" data-raw-src="${escapeHtml(ph.url)}" alt="${escapeHtml(ph.caption || p.name)}" loading="lazy" referrerpolicy="no-referrer" />
                <span class="sac-photo-badge">${km.emoji}</span>
              </button>`;
            })
            .join("")}
        </div>`
      : "";

  const sacBodyEl = document.getElementById("sac-body")!;
  sacBodyEl.innerHTML = `
    ${sacPhotoHtml}
    <ul class="sac-todo-list">${todos.map((t) => `<li>${t}</li>`).join("")}</ul>
    ${nextHtml}
  `;
  bindResilientImages(sacBodyEl);
  sacBodyEl.querySelectorAll<HTMLButtonElement>("[data-sac-lb-idx]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const idx = Number(btn.dataset.sacLbIdx ?? 0);
      openLightbox(p.name, sacPhotos, idx);
    });
  });

  const dirBtn =
    slot.route_to_next
      ? `<a class="sac-btn-link primary" href="${escapeHtml(slot.route_to_next.directions_url)}" target="_blank" rel="noopener noreferrer">🧭 Chỉ đường sang #${slot.order + 1} ↗</a>`
      : `<a class="sac-btn-link primary" href="${escapeHtml(p.maps_url)}" target="_blank" rel="noopener noreferrer">🗺️ Mở Google Maps ↗</a>`;

  const backupHint =
    slot.backups.length > 0
      ? `<span class="sac-backup-hint">🔄 Có ${slot.backups.length} quán dự phòng (pin tím trên bản đồ)</span>`
      : "";

  document.getElementById("sac-footer")!.innerHTML = `
    <div class="sac-footer-left">
      ${dirBtn}
      <a class="sac-btn-link" href="${escapeHtml(p.maps_url)}" target="_blank" rel="noopener noreferrer">📍 Xem quán ↗</a>
    </div>
    ${backupHint}
  `;

  const nextBtn = document.getElementById("btn-next-stop") as HTMLButtonElement;
  nextBtn.textContent = nextSlot ? `Sang #${nextSlot.order} ▶` : "Về #1 ↻";
}

function updateTodPill(tod: TimeOfDay): void {
  const labels: Record<TimeOfDay, string> = {
    dawn: "☁️ Bình minh (Săn mây)",
    morning: "🌤️ Sáng",
    midday: "☀️ Trưa",
    afternoon: "🍯 Chiều",
    sunset: "🌅 Hoàng hôn",
    night: "🌙 Đêm sao",
  };
  document.getElementById("btn-tod")!.textContent = labels[tod];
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

  if (state.stageMode === "map") {
    realMap.loadDay(day, targetSlot ?? undefined);
  } else {
    ensure3DIsland().loadDay(day, trip.island_theme, targetSlot ?? undefined);
  }

  const active = day.slots.find((s) => s.slot_id === targetSlot);
  if (active) {
    updateTodPill(active.time_of_day);
    renderStopActionCard(day, active);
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

function syncPlannerFormToCity(destination: string, updateTransport: boolean): void {
  const preset = getCityPlannerPreset(destination);

  // Highlight active quick-city pill
  document.querySelectorAll<HTMLButtonElement>(".city-quick").forEach((b) => {
    b.classList.toggle("selected", (b.dataset.city ?? "").toLowerCase() === destination.trim().toLowerCase());
  });

  const hintEl = document.getElementById("city-transport-hint");
  if (hintEl) hintEl.textContent = `💡 ${preset.transportHint}`;

  const notesEl = document.getElementById("inp-notes") as HTMLInputElement | null;
  if (notesEl) notesEl.placeholder = preset.notesPlaceholder;

  if (updateTransport) {
    const transSel = document.getElementById("inp-transport") as HTMLSelectElement | null;
    if (transSel) transSel.value = preset.defaultTransport;
  }

  // Dynamically rebuild destination-appropriate golden-hour / start-mode chips!
  const lblMode = document.getElementById("lbl-schedule-mode");
  if (lblMode) lblMode.textContent = `⏰ Mốc khởi hành gợi ý cho ${preset.displayName}`;

  const chipsWrap = document.getElementById("start-mode-chips");
  const timeInput = document.getElementById("inp-start-time") as HTMLInputElement | null;
  if (chipsWrap) {
    chipsWrap.innerHTML = preset.timeOptions
      .map(
        (opt, idx) =>
          `<button type="button" class="chip-btn ${idx === 0 ? "selected" : ""}" data-start-mode="${opt.mode}" data-default-time="${opt.time}">${escapeHtml(opt.label)}</button>`
      )
      .join("");
    if (timeInput && preset.timeOptions[0]) {
      timeInput.value = preset.timeOptions[0].time;
    }
    chipsWrap.querySelectorAll<HTMLButtonElement>(".chip-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        chipsWrap.querySelectorAll(".chip-btn").forEach((b) => b.classList.remove("selected"));
        btn.classList.add("selected");
        if (timeInput && btn.dataset.defaultTime) timeInput.value = btn.dataset.defaultTime;
        audio.playPop(640);
      });
    });
  }

  // Dynamically show city-specific "Đi X phải ăn/thử Y" chips!
  const mtGroup = document.getElementById("must-try-preview-group");
  const mtLbl = document.getElementById("lbl-must-try-preview");
  const mtChips = document.getElementById("pinned-must-try-chips");
  if (mtGroup && mtLbl && mtChips) {
    if (preset.mustTryChips.length > 0) {
      mtGroup.style.display = "block";
      mtLbl.textContent = `🏅 Đi ${preset.displayName} phải ăn / thử (bấm để ghim vào lịch)`;
      mtChips.innerHTML = preset.mustTryChips
        .map(
          (c, idx) =>
            `<button type="button" class="chip-btn ${idx < 2 ? "selected" : ""}" data-must-try="${escapeHtml(c.keyword)}">${c.emoji} ${escapeHtml(c.label)}</button>`
        )
        .join("");
      mtChips.querySelectorAll<HTMLButtonElement>(".chip-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
          btn.classList.toggle("selected");
          audio.playPop(600);
        });
      });
    } else {
      mtGroup.style.display = "none";
      mtChips.innerHTML = "";
    }
  }
}

async function handleCreateTrip(): Promise<void> {
  const dest = (document.getElementById("inp-dest") as HTMLInputElement).value.trim();
  const days = Math.max(1, Math.min(14, Number((document.getElementById("inp-days") as HTMLInputElement).value) || 2));
  const groupSize = Math.max(1, Math.min(30, Number((document.getElementById("inp-group") as HTMLInputElement).value) || 2));
  const budget = (document.getElementById("inp-budget") as HTMLSelectElement).value as BudgetTier;
  const customBudgetVnd = (document.getElementById("inp-custom-budget") as HTMLInputElement).value.trim();
  const pace = (document.getElementById("inp-pace") as HTMLSelectElement).value as "chill" | "balanced" | "packed";
  const transport = (document.getElementById("inp-transport") as HTMLSelectElement).value as TravelMode;
  const stayStyle = (document.getElementById("inp-stay") as HTMLSelectElement).value as StayStyle;
  const customNotes = (document.getElementById("inp-notes") as HTMLInputElement).value.trim();
  const travelFocus = (document.querySelector<HTMLButtonElement>("#focus-chips .chip-btn.selected")?.dataset.focus ?? "balanced") as TravelFocus;
  const startMode = (document.querySelector<HTMLButtonElement>("#start-mode-chips .chip-btn.selected")?.dataset.startMode ?? "standard") as StartScheduleMode;
  const startTime = (document.getElementById("inp-start-time") as HTMLInputElement).value || "07:30";

  const cafeStyle = (document.querySelector<HTMLButtonElement>("#cafe-style-chips .chip-btn.selected")?.dataset.cafe ?? "both") as CafeStyle;
  const cuisinePrefs = Array.from(document.querySelectorAll<HTMLButtonElement>("#cuisine-chips .chip-btn.selected"))
    .map((b) => b.dataset.cuisine!)
    .filter(Boolean);
  const pinnedMustTry = Array.from(document.querySelectorAll<HTMLButtonElement>("#pinned-must-try-chips .chip-btn.selected"))
    .map((b) => b.dataset.mustTry!)
    .filter(Boolean);
  const derivedVibes =
    travelFocus === "photo"
      ? ["hot_tiktok", "cozy_cafe", "sunset"]
      : travelFocus === "foodie"
      ? ["local_food", "hot_tiktok", "nightlife"]
      : travelFocus === "explore"
      ? ["sunset", "hot_tiktok", "local_food"]
      : ["hot_tiktok", "cozy_cafe", "local_food"];

  const consoleEl = document.getElementById("crew-console")!;
  const submitBtn = document.getElementById("btn-submit-plan") as HTMLButtonElement;
  consoleEl.style.display = "flex";
  consoleEl.innerHTML = "";

  state.planningBusy = true;
  submitBtn.disabled = true;
  submitBtn.textContent = "🐾 Đội 6 Agent đang đi khảo sát thực tế...";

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
        group_size: groupSize,
        travel_focus: travelFocus,
        start_mode: startMode,
        start_time: startTime,
        pinned_must_try: pinnedMustTry,
        cafe_style: cafeStyle,
        cuisine_prefs: cuisinePrefs.length ? cuisinePrefs : ["local"],
        stay_style: stayStyle,
        pace,
        transport,
        budget,
        custom_budget_vnd: customBudgetVnd,
        custom_notes: customNotes,
        vibes: derivedVibes,
      },
      pushMsg
    );

    audio.playSwapChime();
    state.summaries = await api.listTrips();
    state.currentTrip = trip;
    state.currentDayIndex = 0;
    state.activeTab = "day";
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
    submitBtn.textContent = "🐾 Lên lịch + Phòng ở + Thuê xe + Combo!";
  }
}

function renderMustTryStampPanel(container: HTMLElement, trip: TripAgenda): void {
  const items: MustTryItem[] = trip.must_try ?? [];
  const souvenirs = trip.souvenirs ?? [];
  if (items.length === 0 && souvenirs.length === 0) {
    container.innerHTML = `<section class="practical-card"><p class="practical-desc">Chưa có danh sách đặc sản phải thử hoặc quà lưu niệm cho điểm đến này.</p></section>`;
    return;
  }

  const kindLabel: Record<string, string> = {
    food: "🍽️ Món phải ăn",
    drink: "🥤 Thức uống",
    experience: "✨ Trải nghiệm",
    souvenir: "🎁 Quà mang về",
  };
  const giftCatLabel: Record<string, string> = {
    food_gift: "🍪 Đặc sản mang về",
    craft: "🎨 Thủ công / Kỷ niệm",
    lifestyle: "🛍️ Đồ cute / Đời sống",
  };

  const stampedCount = items.filter((m) => state.stampedMustTry.has(`${trip.trip_id}:${m.item_id}`)).length;
  const boughtCount = souvenirs.filter((s) => state.stampedMustTry.has(`${trip.trip_id}:gift:${s.item_id}`)).length;
  const headerBanner = `
    <div class="day-meta-banner scrollable-banner">
      <strong>🏅 Phải Ăn / Phải Thử & 🎁 Quà Lưu Niệm ở ${escapeHtml(trip.destination)}</strong>
      <span>Đóng dấu những món đã ăn và tick checklist quà mua mang về cho người thân, bạn bè!</span>
      <div class="linearity-pills">
        <span class="pill-mini linear-good">✨ Đã thử ${stampedCount}/${items.length} món</span>
        <span class="pill-mini">🎁 Đã mua ${boughtCount}/${souvenirs.length} quà</span>
      </div>
    </div>`;

  const mustTryHtml = items
    .map((item) => {
      const stampKey = `${trip.trip_id}:${item.item_id}`;
      const isStamped = state.stampedMustTry.has(stampKey);
      return `
      <article class="stamp-card ${isStamped ? "stamped" : ""}">
        <div class="stamp-top">
          <div class="stamp-title-wrap">
            <span class="stamp-emoji">${item.emoji}</span>
            <div>
              <h4>${escapeHtml(item.name)}</h4>
              <div class="stamp-meta">
                <span>${kindLabel[item.kind] ?? "✨ Đặc sản"}</span>
                · <span>⏰ ${escapeHtml(item.best_time)}</span>
                ${item.price_hint ? ` · <span>💸 ${escapeHtml(item.price_hint)}</span>` : ""}
              </div>
            </div>
          </div>
          <button type="button" class="btn-stamp ${isStamped ? "stamped" : ""}" data-stamp-key="${escapeHtml(stampKey)}">
            ${isStamped ? "✅ Đã thử!" : "⭕ Đóng dấu"}
          </button>
        </div>
        <p class="practical-desc">${escapeHtml(item.why_famous)}</p>
        <div class="slot-actions">
          ${
            item.matched_slot_id
              ? `<button type="button" class="btn-jump-slot" data-jump-slot="${escapeHtml(item.matched_slot_id)}">📍 Có trong lịch: ${escapeHtml(item.matched_place_name)} →</button>`
              : ""
          }
          ${
            item.maps_url
              ? `<a class="btn-link-map" href="${escapeHtml(item.maps_url)}" target="_blank" rel="noopener noreferrer">🗺️ Tìm quán gần nhất ↗</a>`
              : ""
          }
        </div>
      </article>`;
    })
    .join("");

  const souvenirSectionHtml =
    souvenirs.length > 0
      ? `
      <div class="section-divider">🎁 Quà lưu niệm & Đặc sản mua về (${boughtCount}/${souvenirs.length})</div>
      ${souvenirs
        .map((s) => {
          const buyKey = `${trip.trip_id}:gift:${s.item_id}`;
          const isBought = state.stampedMustTry.has(buyKey);
          return `
          <article class="stamp-card gift-card ${isBought ? "stamped" : ""}">
            <div class="stamp-top">
              <div class="stamp-title-wrap">
                <span class="stamp-emoji gift-emoji">${s.emoji}</span>
                <div>
                  <h4>${escapeHtml(s.name)}</h4>
                  <div class="stamp-meta">
                    <span>${giftCatLabel[s.category] ?? "🎁 Quà về"}</span>
                    · <span>💸 ${escapeHtml(s.price_range_vnd)}</span>
                  </div>
                </div>
              </div>
              <button type="button" class="btn-stamp ${isBought ? "stamped" : ""}" data-stamp-key="${escapeHtml(buyKey)}">
                ${isBought ? "🛍️ Đã mua!" : "🛒 Mua về"}
              </button>
            </div>
            <div class="gift-where">🏪 <strong>Mua ở đâu chuẩn:</strong> ${escapeHtml(s.where_to_buy)}</div>
            ${s.packing_tip ? `<div class="slot-tip">✈️ ${escapeHtml(s.packing_tip)}</div>` : ""}
            <div class="slot-actions">
              ${
                s.maps_url
                  ? `<a class="btn-link-map" href="${escapeHtml(s.maps_url)}" target="_blank" rel="noopener noreferrer">🗺️ Xem chỗ mua trên Maps ↗</a>`
                  : ""
              }
            </div>
          </article>`;
        })
        .join("")}
    `
      : "";

  container.innerHTML = headerBanner + mustTryHtml + souvenirSectionHtml;

  container.querySelectorAll<HTMLButtonElement>(".btn-stamp").forEach((btn) => {
    btn.addEventListener("click", () => {
      const key = btn.dataset.stampKey!;
      if (state.stampedMustTry.has(key)) {
        state.stampedMustTry.delete(key);
        audio.playPop(460);
      } else {
        state.stampedMustTry.add(key);
        audio.playSwapChime();
      }
      saveStampedItems(state.stampedMustTry);
      renderDayControls();
      renderTimeline();
    });
  });

  container.querySelectorAll<HTMLButtonElement>(".btn-jump-slot").forEach((btn) => {
    btn.addEventListener("click", () => {
      const targetSid = btn.dataset.jumpSlot!;
      // Find which day holds this slot
      const dayIdx = trip.days.findIndex((d) => d.slots.some((s) => s.slot_id === targetSid));
      if (dayIdx !== -1) {
        state.activeTab = "day";
        state.currentDayIndex = dayIdx;
        state.selectedSlotId = targetSid;
        renderAllCurrentDay(targetSid);
        selectSlot(targetSid, true);
      }
    });
  });
}

function renderPracticalGuidePanel(container: HTMLElement, trip: TripAgenda): void {
  const g = trip.practical_guide;
  if (!g) return;
  const cb = g.cost_breakdown;
  const stayLabel: Record<string, string> = {
    homestay: "🏡 Homestay",
    hotel: "🏨 Khách sạn",
    resort: "🌴 Resort",
    budget: "🎒 Tiết kiệm",
  };

  const staysHtml = g.stay_options
    .map(
      (st) => `
      <div class="practical-item">
        <div class="practical-item-head">
          <strong>${escapeHtml(st.name)}</strong>
          <span class="badge-rating">${escapeHtml(st.price_per_night_vnd)}</span>
        </div>
        <div class="practical-sub">
          <span>${stayLabel[st.style] ?? "🏡 Chỗ ở"}</span> · <span>📍 ${escapeHtml(st.area)}</span>
          ${st.rating ? ` · <span>⭐ ${st.rating.toFixed(1)}</span>` : ""}
        </div>
        <p class="practical-desc">${escapeHtml(st.why_fit)}</p>
        ${st.maps_url ? `<a class="btn-link-map" href="${escapeHtml(st.maps_url)}" target="_blank" rel="noopener noreferrer">🗺️ Xem vị trí trên Maps ↗</a>` : ""}
      </div>`
    )
    .join("");

  container.innerHTML = `
    <section class="practical-card">
      <h3>💰 Bảng dự trù chi phí (${cb.group_size} người · ${trip.days.length} ngày)</h3>
      <div class="cost-grid">
        <div class="cost-row"><span>🏡 Phòng ở / người</span><strong>${escapeHtml(cb.stay_per_person_vnd)}</strong></div>
        <div class="cost-row"><span>🛵 Thuê xe & đi lại / người</span><strong>${escapeHtml(cb.transport_per_person_vnd)}</strong></div>
        <div class="cost-row"><span>🍜 Ăn uống & Cafe / người</span><strong>${escapeHtml(cb.food_cafe_per_person_vnd)}</strong></div>
        <div class="cost-row"><span>🎟️ Vé tham quan & phát sinh</span><strong>${escapeHtml(cb.tickets_misc_per_person_vnd)}</strong></div>
        <div class="cost-row total"><span>✨ Tổng dự kiến / người</span><strong>${escapeHtml(cb.total_per_person_vnd)}</strong></div>
        <div class="cost-row total-group"><span>👥 Tổng cả nhóm (${cb.group_size} người)</span><strong>${escapeHtml(cb.total_group_vnd)}</strong></div>
      </div>
    </section>

    <section class="practical-card">
      <h3>🛵 Thuê xe & Đi lại (${cb.group_size} người)</h3>
      <div class="rental-highlight">
        <strong>${escapeHtml(g.rental_guide.recommended_vehicle)}</strong>
        <div class="linearity-pills">
          <span class="pill-mini linear-good">💵 ${escapeHtml(g.rental_guide.price_per_day_vnd)}</span>
          <span class="pill-mini">👤 ${escapeHtml(g.rental_guide.per_person_per_day_vnd)}</span>
        </div>
        <p class="practical-desc">${escapeHtml(g.rental_guide.fuel_or_transit_note)}</p>
      </div>
      <ul class="combo-list">
        ${g.rental_guide.tips.map((t) => `<li>💡 ${escapeHtml(t)}</li>`).join("")}
      </ul>
    </section>

    <section class="practical-card">
      <h3>🏡 Gợi ý chỗ ở tiện tuyến đường</h3>
      <p class="practical-desc" style="margin-bottom:10px">${formatBoldText(g.best_area_summary)}</p>
      <div class="practical-list">${staysHtml}</div>
    </section>
  `;
}

function formatBoldText(raw: string): string {
  return escapeHtml(raw).replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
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
  state.activeTab = "day";
  state.selectedSlotId = state.currentTrip.days[0]?.slots[0]?.slot_id ?? null;
  renderAllCurrentDay();
}

function cleanSearchTitle(name: string): string {
  return name.split("/")[0].split("—")[0].replace(/\([^)]*\)/g, "").trim() || name;
}

function buildQuickMediaLinks(place: PlaceCandidate, destination: string): {
  menuSearchUrl: string;
  tiktokUrl: string;
} {
  const clean = cleanSearchTitle(place.name);
  return {
    menuSearchUrl: `https://www.google.com/search?tbm=isch&q=${encodeURIComponent(`${clean} ${destination} menu bảng giá`)}`,
    tiktokUrl: `https://www.tiktok.com/search?q=${encodeURIComponent(`${clean} ${destination} review góc chụp`)}`,
  };
}

function bindResilientImages(root: HTMLElement): void {
  root.querySelectorAll<HTMLImageElement>("img[data-raw-src]").forEach((img) => {
    img.addEventListener("error", () => {
      const raw = img.dataset.rawSrc ?? "";
      if (api.isLive && raw && img.dataset.proxyTried !== "1") {
        img.dataset.proxyTried = "1";
        img.src = `./api/image-proxy?url=${encodeURIComponent(raw)}`;
        return;
      }
      // Hide broken tile gracefully so users never see ugly broken-image icons
      const tile = img.closest<HTMLElement>(".photo-tile, .sac-photo-thumb, .compact-thumb-wrap");
      if (tile) tile.style.display = "none";
      else img.style.display = "none";
    });
  });
}

function openLightbox(placeName: string, photos: PlacePhoto[], index: number): void {
  if (!photos.length) return;
  state.lightbox = {
    placeName,
    photos,
    index: Math.max(0, Math.min(photos.length - 1, index)),
  };
  renderLightbox();
  document.getElementById("photo-lightbox")!.classList.add("open");
  audio.playPop(660);
}

function closeLightbox(): void {
  state.lightbox = null;
  document.getElementById("photo-lightbox")!.classList.remove("open");
}

function stepLightbox(delta: number): void {
  if (!state.lightbox || state.lightbox.photos.length <= 1) return;
  const n = state.lightbox.photos.length;
  state.lightbox.index = (state.lightbox.index + delta + n) % n;
  audio.playPop(580);
  renderLightbox();
}

function renderLightbox(): void {
  const lb = state.lightbox;
  if (!lb) return;
  const ph = lb.photos[lb.index];
  const km = PHOTO_KIND_META[ph.kind];

  const badge = document.getElementById("lb-kind-badge")!;
  badge.className = `photo-kind-pill ${km.cls}`;
  badge.textContent = `${km.emoji} ${km.label}`;

  document.getElementById("lb-place-name")!.textContent = lb.placeName;
  document.getElementById("lb-counter")!.textContent = `${lb.index + 1} / ${lb.photos.length}`;

  const imgEl = document.getElementById("lb-img") as HTMLImageElement;
  imgEl.dataset.proxyTried = "0";
  imgEl.onerror = () => {
    if (api.isLive && imgEl.dataset.proxyTried !== "1") {
      imgEl.dataset.proxyTried = "1";
      imgEl.src = `./api/image-proxy?url=${encodeURIComponent(ph.url)}`;
    }
  };
  imgEl.src = ph.url;
  imgEl.alt = ph.caption || lb.placeName;

  document.getElementById("lb-caption")!.textContent = ph.caption || `Ảnh thực tế tại ${lb.placeName}`;
  const srcLink = document.getElementById("lb-source-link") as HTMLAnchorElement;
  if (ph.source_url) {
    srcLink.style.display = "inline-flex";
    srcLink.href = ph.source_url;
    srcLink.textContent = `🔗 ${ph.source_name || "Nguồn ảnh"} ↗`;
  } else {
    srcLink.style.display = "none";
  }

  const prevBtn = document.getElementById("btn-lb-prev") as HTMLButtonElement;
  const nextBtn = document.getElementById("btn-lb-next") as HTMLButtonElement;
  const showNav = lb.photos.length > 1;
  prevBtn.style.display = showNav ? "grid" : "none";
  nextBtn.style.display = showNav ? "grid" : "none";

  const thumbsEl = document.getElementById("lb-thumbs")!;
  thumbsEl.innerHTML = lb.photos
    .map(
      (item, idx) => `
      <button type="button" class="lb-thumb ${idx === lb.index ? "active" : ""}" data-lb-jump="${idx}">
        <img src="${escapeHtml(item.url)}" data-raw-src="${escapeHtml(item.url)}" alt="${escapeHtml(item.caption)}" referrerpolicy="no-referrer" />
      </button>`
    )
    .join("");
  bindResilientImages(thumbsEl);
  thumbsEl.querySelectorAll<HTMLButtonElement>("[data-lb-jump]").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (!state.lightbox) return;
      state.lightbox.index = Number(btn.dataset.lbJump ?? 0);
      audio.playPop(600);
      renderLightbox();
    });
  });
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
  const dot = document.getElementById("mode-dot")!;
  if (isLive) {
    dot.classList.add("live");
    dot.title = "🟢 Live Multi-Agent đang chạy";
  } else {
    dot.classList.add("static");
    dot.title = "🏝️ Chế độ Static Showcase";
  }

  state.summaries = await api.listTrips();
  if (state.summaries.length > 0) {
    await loadTripById(state.summaries[0].trip_id);
  }
}

void boot();
