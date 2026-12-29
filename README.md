<div align="center">

# POKOTRIP 🌿🗺️

**A cozy multi-agent travel agenda planner — displayed as an interactive Pokopia / Animal Crossing 3D island.**

Five specialized agents scout trending TikTok & social spots, verify real OpenStreetMap / Google Maps places,
build a full day-by-day food, coffee & sightseeing agenda with backup options, and optimize every stop into a
**linear, zero-zigzag travel corridor**.

![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![MCP](https://img.shields.io/badge/MCP-FastMCP-6f42c1)
![Three.js](https://img.shields.io/badge/Three.js-Cozy%203D-58a35c?logo=three.js)
![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)

</div>

## Highlights

- **Five-agent crew, not a single prompt.**
  1. **Mochi (Social Scout 🍡)** — hunts TikTok, Threads & local food/cafe buzz signals.
  2. **Bento (Map Scout 🍱)** — pulls real coordinates & venues from OpenStreetMap Overpass (+ optional Google Places API).
  3. **Kuro (Verifier 🔍)** — deduplicates, filters outliers, and fuses social buzz onto verified map candidates.
  4. **Pip (Itinerary Planner 🗺️)** — schedules breakfast, coffee, sightseeing, lunch, afternoon tea, sunset, dinner, and nightlife **plus 2 corridor-aligned backup options** per slot (rainy-day, less-crowded, budget swap).
  5. **Tama (Route Navigator 🧭)** — optimizes stops along a **linear directional sweep** (penalizing backtracking / U-turns), computes real **OSRM** road & walking routes, and projects real `(lat, lon)` onto the 3D island.
- **Provenance by construction.** Every place lives in SQLite under a verified `place_id`. LLMs only pick from verified IDs — never hallucinating coordinates or Google Maps links.
- **Zero-cost, zero-key ready.** Works immediately with OpenStreetMap + OSRM + DuckDuckGo + deterministic linear planner; plug in any free-tier key (`GEMINI_API_KEY`, `GROQ_API_KEY`, `OPENAI_API_KEY`, `OLLAMA_BASE_URL`, `GOOGLE_MAPS_API_KEY`) in `.env` to upgrade curation.
- **Live web app + GitHub Pages static showcase.** Run locally with live SSE agent streaming and instant backup-swapping with live OSRM re-routing, or export static JSONs for GitHub Pages.
- **Cozy Pokopia / Animal Crossing 3D Island UI.** Interactive Three.js diorama with dynamic time-of-day sky lighting (morning → midday → sunset → starry night), procedural miniature cafes/food stalls/parks, a hopping Ditto-inspired explorer buddy following the linear route, and a NookPhone parchment itinerary drawer.
- **Standalone MCP server.** Expose PokoTrip's geocoding, map discovery, social trend scouting, and OSRM routing tools over stdio (`uv run pokotrip mcp`).

## Architecture

```text
User / Web UI / CLI
        │
        ▼
  TripOrchestrator (SSE live events + SQLite provenance store)
    ├── Mochi (Social Scout) ──▶ TikTok / Threads / MXH web buzz
    ├── Bento (Map Scout)    ──▶ OpenStreetMap Overpass (+ optional Google Places)
    ├── Kuro  (Verifier)     ──▶ Dedupe, geo-filter, trust tier fusion -> SQLite
    ├── Pip   (Planner)      ──▶ Linear corridor sweep + 2 backups/slot (LLM chain or deterministic)
    └── Tama  (Navigator)    ──▶ Anti-zigzag pass + OSRM routes + Google Maps links + 3D coords
        │
        ├──▶ FastAPI Live API (/api/plan/stream, /api/trips/{id}/swap)
        └──▶ Static JSON export (web/public/data) ──▶ GitHub Pages
```

## Quick Start

### 1. Backend & CLI

```bash
cp .env.example .env   # optional: works even with empty keys!
uv sync --extra dev

# Run the live API server (auto-loads 3 curated showcase trips: Đà Lạt, Sài Gòn, Tokyo)
uv run pokotrip serve --reload

# Or generate a new trip from the CLI and export to web/public/data
uv run pokotrip plan "Đà Lạt" --days 2 --pace balanced --transport scooter

# Or run the MCP tool server over stdio
uv run pokotrip mcp
```

### 2. Cozy 3D Web App

```bash
cd web
npm install
npm run dev
```

Open `http://localhost:5173` (proxies `/api` to `http://127.0.0.1:8000` in live mode, and automatically falls back to static showcase JSONs when deployed to GitHub Pages).

### 3. Build Single-Server Bundle or GitHub Pages

```bash
uv run pokotrip export-static
cd web && npm run build
cd .. && uv run pokotrip serve   # serves both API and built 3D web app at http://127.0.0.1:8000
```
