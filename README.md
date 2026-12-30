<div align="center">

# POKOTRIP

**A cozy multi-agent travel agenda planner — displayed as a cute pastel interactive map & 3D miniature island.**

Six specialized agents scout trending TikTok & social spots, verify real OpenStreetMap / Google Maps places,
build a minute-accurate food, coffee & sightseeing agenda with corridor-aligned backup options, must-try & souvenir
checklists, real venue/food/menu/check-in photos & shooting-angle guides, and stay/rental cost estimates — optimized into a **linear, non-backtracking route**.

[![ci](https://github.com/NDPT-LA/pokotrip/actions/workflows/ci.yml/badge.svg)](https://github.com/NDPT-LA/pokotrip/actions/workflows/ci.yml)
[![pages](https://github.com/NDPT-LA/pokotrip/actions/workflows/pages.yml/badge.svg)](https://github.com/NDPT-LA/pokotrip/actions/workflows/pages.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![MCP](https://img.shields.io/badge/MCP-FastMCP-6f42c1)
![Leaflet](https://img.shields.io/badge/Leaflet-Cozy%20Map-5ea867?logo=leaflet&logoColor=white)
![Three.js](https://img.shields.io/badge/Three.js-3D%20Island-000000?logo=three.js)

[**Live Demo**](https://ndpt-la.github.io/pokotrip/) · [Demo Video](#live-walkthrough-demo) · [How it works](#how-it-works) · [AI vs Pure Code](#ai-only-where-needed) · [Quick start](#quick-start) · [Usage guide](#using-pokotrip) · [MCP server](#mcp-server)

<img src="docs/images/hero.jpg" alt="PokoTrip — Cozy Multi-Agent Travel Planner" width="100%">

</div>

---

## Live Walkthrough Demo

<div align="center">
  <img src="docs/images/demo.gif" alt="PokoTrip Interactive Demo — Real Venue Photos, Lightbox, Live Backup Swap, Stamps & 3D Island" width="100%">
  <p><sub><b>Interactive Demo</b> — Real venue/food/menu/check-in photo gallery &amp; lightbox, iconic shooting-angle tips, live backup-venue swap with route recalculation, Must-Try stamps, cost guide &amp; 3D cozy island orbit.</sub></p>
</div>

## Previews

<table>
  <tr>
    <td width="50%">
      <img src="docs/images/preview-map.png" alt="Cozy Pastel Interactive Real Street Map & Real Venue Photos" width="100%">
      <p align="center"><sub><b>Cozy Interactive Map (Default)</b> — Real OpenStreetMap streets, curved OSRM road legs, real venue/food/menu/check-in photo strips &amp; lightbox, iconic photo-spot tips, compact backup pins (<code>🔄</code>), and Must-Try / Souvenir stamp checklist.</sub></p>
    </td>
    <td width="50%">
      <img src="docs/images/preview-3d.png" alt="Cute 3D Cozy Island Diorama Mode" width="100%">
      <p align="center"><sub><b>Cute 3D Island Mode</b> — Procedural pastel cafes, bistros, pine/sakura trees, golden-hour &amp; dawn lighting, and a hopping Poko explorer buddy.</sub></p>
    </td>
  </tr>
</table>

---

## Highlights

- **Linear corridor routing (no zigzagging).** Stops are scheduled along a directional sweep (e.g. North-East → Center → South) with backtracking penalties and an anti-zigzag optimizer, displaying each day's **linearity score (%)** and real **OSRM** road/walking legs.
- **Minute-accurate clock schedule.** Supports destination-aware golden-hour presets — e.g. **04:30 Cloud Hunting** in Đà Lạt (`dawn` sea of clouds), **05:00 Beach Sunrise** in Đà Nẵng, **08:30 Morning Ferry** in Cheung Chau (Trường Châu), or **09:30 Late Brunch** — automatically syncing departure/arrival times using real OSRM travel durations + buffer windows.
- **Corridor-aligned backup options on every stop.** Swap any primary stop with a rainy-day, less-crowded, or budget backup right from the itinerary card or directly from the purple `🔄` pin on the map — routes, departure clocks, linearity score, and menu combos recalculate live.
- **Personalized to how you actually travel.** Adapts daily structure to your **Travel Focus** (`📸 Photo/Check-in`, `🍜 Foodie/Food Tour`, `🎢 Explore`, `⚖️ Balanced`), flexible **days (1–14)** and **group size (1–30)**, **cafe style** (scenic view vs specialty), **cuisines** (local, noodle soup, Japanese, Western, BBQ/seafood, street food), **transport**, **stay preference**, and **custom budget**.
- **Real venue photos, menu, food/drink & iconic photo-spot guides (zero-key).** Agent **Yuzu** 📸 scouts real space/view, food/drink, menu, and check-in photos plus real visitor review snippets from public review articles & Wikimedia Commons — rendered with category filter pills, a full-screen cozy lightbox, and **`📸 Góc chụp nổi bật`** shooting-angle & best-light tips on every stop.
- **Complete practical travel guide.** Includes **group-size menu combo suggestions** on every food/cafe stop, **Must-Try & Souvenir Stamp Checklist** (with packing tips & shop links), **neighborhood stay picks**, **vehicle/transit rental pricing**, and a **per-person & whole-group cost breakdown**.
- **Provenance by construction & zero-key ready.** Every candidate venue lives in SQLite under a verified `place_id`. LLMs only pick from verified IDs — never fabricating coordinates or Google Maps URLs. Works out of the box with **zero API keys**, and upgrades automatically when free-tier keys are added in `.env`.
- **Dual-mode web app (Live + GitHub Pages).** Runs live locally with SSE agent streaming and live OSRM backup-swapping, and exports static JSON showcase trips (`Đà Lạt`, `Trường Châu`, `Sài Gòn`, `Tokyo`) for instant GitHub Pages deployment. Fully responsive across desktop, split-screen, tablet, and phone (with a native-style bottom switcher: `Lịch trình` / `Chia đôi` / `Toàn bản đồ`).

---

## How it works

```text
  User (Web UI / CLI / MCP)
              │
              ▼
    TripOrchestrator ──▶ SQLite provenance store (places, trips, agent events)
      │
      ├── pass 1 (parallel, pure code)
      │     ├── Mochi 🍡 (Social Scout)  ──▶ DuckDuckGo TikTok / Threads / MXH review buzz
      │     └── Bento 🍱 (Map Scout)     ──▶ Nominatim + OSM Overpass (+ optional Google Places)
      │                                       + nearby stays
      ├── pass 2 (pure code)
      │     └── Kuro  🔍 (Verifier)      ──▶ Dedupe, radius filter, social-to-map fusion -> SQLite
      │
      ├── pass 3 (LLM optional, ID-only provenance)
      │     └── Pip   🗺️ (Planner)       ──▶ TravelFocus slots + linear sweep + 2 backups/slot
      │                                       + group menu combos + Must-Try & Souvenirs
      ├── pass 4 (pure code)
      │     └── Tama  🧭 (Navigator)     ──▶ Anti-zigzag pass + OSRM real routes + clock sync
      │                                       + Stay/Rental/Cost guide + 3D island coords
      └── pass 5 (pure code, zero-key)
            └── Yuzu  📸 (Media Scout)   ──▶ Real venue/food/menu/check-in photos (review web & Wikimedia)
                                              + iconic Photo Spots & visitor review highlights
              │
              ├──▶ FastAPI Live API (/api/plan/stream SSE, /api/trips/{id}/swap, /api/image-proxy)
              └──▶ Static JSON export (web/public/data) ──▶ GitHub Pages
```

### AI only where needed

Following the principle of keeping data fetching, verification, geometry, and math deterministic:

| Agent | Role | Uses LLM? | Implementation |
| :--- | :--- | :---: | :--- |
| **Mochi** 🍡 | Social Scout | No | Pure Python DuckDuckGo / Yahoo public search + buzz signal extraction |
| **Bento** 🍱 | Map Scout | No | Pure Python Nominatim + OSM Overpass (+ optional Google Places v1) |
| **Kuro** 🔍 | Verifier | No | Pure Python deduplication, geo-filtering, social fusion, SQLite provenance |
| **Pip** 🗺️ | Itinerary Planner | **Optional** | Provider chain (`Gemini → Groq → OpenAI → Ollama`) choosing strictly by verified `place_id`, with full deterministic fallback |
| **Tama** 🧭 | Route Navigator | No | Linear sweep & anti-zigzag optimizer, OSRM routing, minute-accurate clock sync |
| **Yuzu** 📸 | Media & Photo Scout | No | Pure Python review-article & Wikimedia Commons photo scout (`space`/`food`/`menu`/`checkin`), photo-spot tips & review highlights |

---

## Quick start

### 1. Backend & CLI (Python 3.11+ / `uv`)

```bash
git clone https://github.com/NDPT-LA/pokotrip.git
cd pokotrip
cp .env.example .env      # optional — works out of the box with empty keys!
uv sync --extra dev

# Export showcase trips and build the web app
uv run pokotrip export-static
cd web && npm install && npm run build && cd ..

# Run the single-server app (Live FastAPI + Cozy Map & 3D Web UI)
uv run pokotrip serve
```

Open **`http://127.0.0.1:8000`** in your browser.

### Using PokoTrip

| Mode | What works out of the box |
| :--- | :--- |
| **Live Mode** (`uv run pokotrip serve`) | Click **`+ Mới`** to enter **any destination** (e.g. Đà Nẵng, Hội An, Hà Nội, Kyoto, Bangkok). All **6 agents** run live over SSE: scouting OpenStreetMap places + social trends, optimizing a linear OSRM road route, and running **Yuzu 📸** to automatically fetch real venue/food/menu/check-in photos, photo-spot tips & review snippets (with automatic `/api/image-proxy` fallback if a review blog blocks hotlinking). Swapping a backup stop (`🔄`) recomputes real OSRM legs & fetches photos for the new venue live. |
| **Static Showcase** ([GitHub Pages](https://ndpt-la.github.io/pokotrip/)) | Instant zero-backend preview of **4 pre-verified cities** (`Đà Lạt 2N`, `Trường Châu 1N`, `Sài Gòn 1N`, `Tokyo 1N`) — 100% of primary stops include browser-verified real photos, iconic shooting-angle guides, visitor review highlights, interactive backup swapping, Must-Try & Souvenir stamps, cost breakdowns, and 3D Island Mode. |

**Inside each stop card:**
- Filter real venue photos by **`🖼️ Tất cả`** · **`🏠 Không gian`** · **`🍜 Món & Nước`** · **`📋 Menu`** · **`📸 Check-in`**, or click any thumbnail (in the sidebar or on the map card) to open the full-screen **Cozy Lightbox** (`←` / `→` / `Esc`).
- Read **`📸 Góc chụp nổi bật & Mẹo check-in`** for famous shooting angles and best-light windows, **`🥢 Combo`** for group-sized ordering estimates, and **`💬 Review thực tế`** for visitor impressions.
- Use one-tap quick links (**`🗺️ Maps ↗`** · **`📋 Menu ↗`** · **`🎵 Check-in ↗`**) to jump straight to live Google Maps albums, latest menus, or TikTok check-in clips.
- Switch between **`🗺️ Bản đồ thật`** (Cozy Leaflet + OSRM roads) and **`🏝️ Đảo 3D`** (Three.js diorama with dawn/day/sunset/night lighting).

### 2. CLI trip generation

```bash
# Generate a linear 2-day itinerary from the terminal and export to web/public/data
uv run pokotrip plan "Đà Lạt" --days 2 --pace balanced --transport scooter

# Run the test suite
uv run pytest -v
```

### 3. Frontend dev mode (hot reload)

```bash
# Terminal 1: FastAPI backend on :8000
uv run pokotrip serve --reload

# Terminal 2: Vite dev server on :5173 (proxies /api to :8000)
cd web && npm run dev
```

---

## MCP server

PokoTrip ships with a standalone [FastMCP](src/pokotrip/mcp_server.py) server over stdio exposing four tools for agent harnesses (`NDPT-LA/harness`, Claude Desktop, Antigravity, etc.):

- `geocode_city(destination)` — resolve city center coordinates & bounding box
- `fetch_map_places(destination, radius_m, limit)` — real OSM + optional Google Places venues
- `scout_tiktok_and_social_trends(destination, vibes)` — public social buzz signals
- `calculate_route_between_places(...)` — OSRM distance, duration, mode tip & Google Maps directions URL

```bash
uv run pokotrip mcp
```

---

## Optional `.env` configuration

PokoTrip runs completely free with zero keys. Add any key below to enhance curation or ratings:

| Variable | Purpose |
| :--- | :--- |
| `GEMINI_API_KEY` | Free-tier Gemini LLM curation for **Pip** (1st in chain) |
| `GROQ_API_KEY` | Free-tier Groq Llama curation fallback (2nd in chain) |
| `OPENAI_API_KEY` | OpenAI-compatible endpoint fallback (3rd in chain) |
| `OLLAMA_BASE_URL` | Local Ollama model (e.g. `http://localhost:11434`, 4th in chain) |
| `GOOGLE_MAPS_API_KEY` | Optional Google Places API (New) enrichment for ratings & review counts |

---

## License

[MIT](LICENSE) © 2026 [NDPT-LA](https://github.com/NDPT-LA)
