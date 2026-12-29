<div align="center">

# POKOTRIP

**A cozy multi-agent travel agenda planner — displayed as an interactive Pokopia / Animal Crossing map & 3D island.**

Five specialized agents scout trending TikTok & social spots, verify real OpenStreetMap / Google Maps places,
build a minute-accurate food, coffee & sightseeing agenda with corridor-aligned backup options, must-try & souvenir
checklists, and stay/rental cost estimates — optimized into a **linear, non-backtracking route**.

[![ci](https://github.com/NDPT-LA/pokotrip/actions/workflows/ci.yml/badge.svg)](https://github.com/NDPT-LA/pokotrip/actions/workflows/ci.yml)
[![pages](https://github.com/NDPT-LA/pokotrip/actions/workflows/pages.yml/badge.svg)](https://github.com/NDPT-LA/pokotrip/actions/workflows/pages.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![MCP](https://img.shields.io/badge/MCP-FastMCP-6f42c1)
![Leaflet](https://img.shields.io/badge/Leaflet-Cozy%20Map-5ea867?logo=leaflet&logoColor=white)
![Three.js](https://img.shields.io/badge/Three.js-3D%20Island-000000?logo=three.js)

[**Live Demo**](https://ndpt-la.github.io/pokotrip/) · [How it works](#how-it-works) · [AI vs Pure Code](#ai-only-where-needed) · [Quick start](#quick-start) · [MCP server](#mcp-server)

<img src="docs/images/hero.jpg" alt="PokoTrip — Cozy Multi-Agent Travel Planner" width="100%">

</div>

---

## Previews

<table>
  <tr>
    <td width="50%">
      <img src="docs/images/preview-map.png" alt="Cozy Pastel Interactive Real Street Map & Souvenir Checklist" width="100%">
      <p align="center"><sub><b>Cozy Interactive Map (Default)</b> — Real OpenStreetMap streets, curved OSRM road legs, compact backup pins (<code>🔄</code>), on-map action card &amp; Must-Try / Souvenir stamp checklist.</sub></p>
    </td>
    <td width="50%">
      <img src="docs/images/preview-3d.png" alt="3D Pokopia / Animal Crossing Island Mode" width="100%">
      <p align="center"><sub><b>3D Pokopia Island Mode</b> — Procedural cafes, bistros, pine/sakura trees, 04:30 misty sea-of-clouds dawn lighting, and a hopping Poko explorer buddy.</sub></p>
    </td>
  </tr>
</table>

---

## Highlights

- **Linear corridor routing (no zigzagging).** Stops are scheduled along a directional sweep (e.g. North-East → Center → South) with backtracking penalties and an anti-zigzag optimizer, displaying each day's **linearity score (%)** and real **OSRM** road/walking legs.
- **Minute-accurate clock schedule.** Supports destination-aware golden-hour presets — e.g. **04:30 Cloud Hunting** in Đà Lạt (`dawn` sea of clouds), **05:00 Beach Sunrise** in Đà Nẵng, **08:30 Morning Ferry** in Cheung Chau (Trường Châu), or **09:30 Late Brunch** — automatically syncing departure/arrival times using real OSRM travel durations + buffer windows.
- **Corridor-aligned backup options on every stop.** Swap any primary stop with a rainy-day, less-crowded, or budget backup right from the itinerary card or directly from the purple `🔄` pin on the map — routes, departure clocks, linearity score, and menu combos recalculate live.
- **Personalized to how you actually travel.** Adapts daily structure to your **Travel Focus** (`📸 Photo/Check-in`, `🍜 Foodie/Food Tour`, `🎢 Explore`, `⚖️ Balanced`), flexible **days (1–14)** and **group size (1–30)**, **cafe style** (scenic view vs specialty), **cuisines** (local, noodle soup, Japanese, Western, BBQ/seafood, street food), **transport**, **stay preference**, and **custom budget**.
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
      └── pass 4 (pure code)
            └── Tama  🧭 (Navigator)     ──▶ Anti-zigzag pass + OSRM real routes + clock sync
                                              + Stay/Rental/Cost guide + 3D island coords
              │
              ├──▶ FastAPI Live API (/api/plan/stream SSE, /api/trips/{id}/swap)
              └──▶ Static JSON export (web/public/data) ──▶ GitHub Pages
```

### AI only where needed

Following the principle of keeping data fetching, verification, geometry, and math deterministic:

| Agent | Role | Uses LLM? | Implementation |
| :--- | :--- | :---: | :--- |
| **Mochi** 🍡 | Social Scout | No | Pure Python DuckDuckGo HTML search + buzz signal extraction |
| **Bento** 🍱 | Map Scout | No | Pure Python Nominatim + OSM Overpass (+ optional Google Places v1) |
| **Kuro** 🔍 | Verifier | No | Pure Python deduplication, geo-filtering, social fusion, SQLite provenance |
| **Pip** 🗺️ | Itinerary Planner | **Optional** | Provider chain (`Gemini → Groq → OpenAI → Ollama`) choosing strictly by verified `place_id`, with full deterministic fallback |
| **Tama** 🧭 | Route Navigator | No | Linear sweep & anti-zigzag optimizer, OSRM routing, minute-accurate clock sync |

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
