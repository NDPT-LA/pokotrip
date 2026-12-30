"""FastAPI backend for PokoTrip: live multi-agent SSE planning, live backup-swap re-routing, and static hosting."""

from __future__ import annotations

import asyncio
import json
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncGenerator

from urllib.parse import urlparse

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response, StreamingResponse
from fastapi.staticfiles import StaticFiles

from pokotrip.agents.must_try import get_city_must_try_preview
from pokotrip.agents.navigator import evaluate_day_linearity, project_slots_to_island, sync_day_clock_schedule
from pokotrip.agents.orchestrator import TripOrchestrator
from pokotrip.agents.practical import build_menu_combo
from pokotrip.config import Settings, get_settings
from pokotrip.models import AgentEvent, BackupOption, SwapSlotRequest, TripAgenda, TripRequest
from pokotrip.seed_trips import build_showcase_trips
from pokotrip.store import TripStore
from pokotrip.tools.http_utils import is_safe_public_http_url, make_async_client
from pokotrip.tools.media_scout import build_fallback_photo_spots, scout_place_media
from pokotrip.tools.routing import compute_route_leg, haversine_km


def create_app(settings: Settings | None = None) -> FastAPI:
    cfg = settings or get_settings()
    store = TripStore(cfg.db_path)

    def ensure_seed_trips() -> None:
        existing_ids = {str(s["trip_id"]) for s in store.list_trips()}
        for trip in build_showcase_trips():
            if trip.trip_id not in existing_ids:
                store.save_trip(trip)
            else:
                saved = store.get_trip(trip.trip_id)
                if saved and not any(slot.primary.photos for d in saved.days for slot in d.slots):
                    store.save_trip(trip)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
        ensure_seed_trips()
        yield

    app = FastAPI(
        title="PokoTrip API",
        description="Cozy multi-agent travel agenda planner with linear route optimization.",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.state.settings = cfg
    app.state.store = store
    ensure_seed_trips()

    @app.get("/api/health")
    async def health() -> dict[str, object]:
        return {
            "status": "ok",
            "mode": "live",
            "llm_providers": cfg.active_llm_providers() or ["deterministic"],
            "google_places_enabled": bool(cfg.google_maps_api_key.strip()),
        }

    @app.get("/api/trips")
    async def list_trips() -> dict[str, object]:
        return {"trips": store.list_trips()}

    @app.get("/api/must-try")
    async def must_try_preview(destination: str = "") -> dict[str, object]:
        return {"destination": destination, "items": get_city_must_try_preview(destination)}

    @app.get("/api/image-proxy")
    async def image_proxy(url: str = Query(..., min_length=10, max_length=1200)) -> Response:
        """SSRF-safe image proxy fallback when a third-party review blog blocks browser Referer hotlinking."""
        if not is_safe_public_http_url(url):
            raise HTTPException(status_code=400, detail="URL ảnh không hợp lệ.")

        parsed = urlparse(url)
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
            ),
            "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
            "Referer": f"{parsed.scheme}://{parsed.netloc}/",
        }
        try:
            async with make_async_client(timeout=8.0, headers=headers) as client:
                resp = await client.get(url)
                if resp.status_code != 200:
                    raise HTTPException(status_code=502, detail="Không tải được ảnh nguồn.")
                ctype = (resp.headers.get("content-type") or "").split(";")[0].strip().lower()
                if not ctype.startswith("image/"):
                    raise HTTPException(status_code=415, detail="Tài nguyên không phải hình ảnh.")
                if len(resp.content) > 6 * 1024 * 1024:
                    raise HTTPException(status_code=413, detail="Ảnh vượt quá dung lượng cho phép.")
                return Response(
                    content=resp.content,
                    media_type=ctype,
                    headers={"Cache-Control": "public, max-age=86400"},
                )
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"Lỗi tải ảnh: {exc}") from exc

    @app.get("/api/trips/{trip_id}", response_model=TripAgenda)
    async def get_trip(trip_id: str) -> TripAgenda:
        trip = store.get_trip(trip_id)
        if not trip:
            raise HTTPException(status_code=404, detail="Không tìm thấy lịch trình này.")
        return trip

    @app.post("/api/plan", response_model=TripAgenda)
    async def plan_trip(request: TripRequest) -> TripAgenda:
        orch = TripOrchestrator(cfg, store)
        return await orch.plan_trip(request)

    @app.post("/api/plan/stream")
    async def plan_trip_stream(request: TripRequest) -> StreamingResponse:
        """Stream live multi-agent crew events via SSE, finishing with the complete TripAgenda."""
        queue: asyncio.Queue[tuple[str, dict[str, object]]] = asyncio.Queue()

        async def on_event(ev: AgentEvent) -> None:
            await queue.put(("agent_event", ev.model_dump()))

        async def run_job() -> None:
            try:
                orch = TripOrchestrator(cfg, store)
                trip = await orch.plan_trip(request, on_event=on_event)
                await queue.put(("trip_ready", trip.model_dump()))
            except Exception as exc:
                await queue.put(("error", {"message": str(exc)}))
            finally:
                await queue.put(("eof", {}))

        asyncio.create_task(run_job())

        async def event_generator() -> AsyncGenerator[str, None]:
            while True:
                ev_type, payload = await queue.get()
                if ev_type == "eof":
                    break
                data = json.dumps(payload, ensure_ascii=False)
                yield f"event: {ev_type}\ndata: {data}\n\n"

        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )

    @app.post("/api/trips/{trip_id}/swap", response_model=TripAgenda)
    async def swap_slot_backup(trip_id: str, req: SwapSlotRequest) -> TripAgenda:
        """Swap a slot's primary venue with one of its backup options & recompute OSRM routes + 3D island coords."""
        trip = store.get_trip(trip_id)
        if not trip:
            raise HTTPException(status_code=404, detail="Không tìm thấy lịch trình này.")

        day_obj = next((d for d in trip.days if d.day == req.day), None)
        if not day_obj:
            raise HTTPException(status_code=404, detail="Không tìm thấy ngày tương ứng.")

        slot_idx = next((i for i, s in enumerate(day_obj.slots) if s.slot_id == req.slot_id), None)
        if slot_idx is None:
            raise HTTPException(status_code=404, detail="Không tìm thấy chặng tương ứng.")

        slot = day_obj.slots[slot_idx]
        backup_idx = next(
            (i for i, b in enumerate(slot.backups) if b.place.place_id == req.backup_place_id),
            None,
        )
        if backup_idx is None:
            raise HTTPException(status_code=404, detail="Không tìm thấy quán thay thế tương ứng.")

        old_primary = slot.primary
        chosen_backup = slot.backups[backup_idx]
        slot.primary = chosen_backup.place
        slot.why_picked = f"Đã đổi sang phương án thay thế: {chosen_backup.reason}."
        slot.recommended_combo = build_menu_combo(
            slot.primary, trip.group_size, slot.category, trip.budget
        )

        dist_back = round(haversine_km(slot.primary.lat, slot.primary.lon, old_primary.lat, old_primary.lon), 2)
        slot.backups[backup_idx] = BackupOption(
            place=old_primary,
            reason="Quay lại lựa chọn ban đầu của lịch trình",
            distance_from_primary_km=dist_back,
            extra_minutes=max(2, int(round(dist_back * 3.5))),
        )

        # Recompute affected incoming & outgoing legs
        if slot_idx > 0:
            day_obj.slots[slot_idx - 1].route_to_next = await compute_route_leg(
                day_obj.slots[slot_idx - 1].primary,
                slot.primary,
                trip.transport,
                cfg,
            )
        if slot_idx < len(day_obj.slots) - 1:
            slot.route_to_next = await compute_route_leg(
                slot.primary,
                day_obj.slots[slot_idx + 1].primary,
                trip.transport,
                cfg,
            )

        if not slot.primary.photo_spots:
            slot.primary.photo_spots = build_fallback_photo_spots(slot.primary)
        if not slot.primary.photos:
            try:
                photos, spots, reviews = await asyncio.wait_for(
                    scout_place_media(slot.primary, trip.destination, cfg, max_photos=5),
                    timeout=4.5,
                )
                if photos:
                    slot.primary.photos = photos
                if spots:
                    slot.primary.photo_spots = spots
                if reviews and not slot.primary.review_highlights:
                    slot.primary.review_highlights = reviews
            except Exception:
                pass

        day_obj.total_distance_km = round(
            sum(s.route_to_next.distance_km for s in day_obj.slots if s.route_to_next),
            2,
        )
        evaluate_day_linearity(day_obj)
        sync_day_clock_schedule(day_obj, day_depart_hhmm=trip.start_time if day_obj.day == 1 else None)
        project_slots_to_island(trip.days)
        store.save_trip(trip)
        return trip

    # Mount built frontend if present (for single-command production / local serve)
    web_dist = Path(__file__).resolve().parents[2] / "web" / "dist"
    if web_dist.exists():
        app.mount("/", StaticFiles(directory=str(web_dist), html=True), name="web")

    return app


app = create_app()
