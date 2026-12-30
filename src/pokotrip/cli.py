"""CLI entrypoint for PokoTrip (`plan`, `serve`, `export-static`, `mcp`)."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Literal

import typer
import uvicorn
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from pokotrip.agents.orchestrator import TripOrchestrator
from pokotrip.config import get_settings
from pokotrip.models import AgentEvent, TravelMode, TripRequest
from pokotrip.seed_trips import build_showcase_trips
from pokotrip.store import TripStore

app = typer.Typer(help="PokoTrip — Cozy multi-agent travel agenda planner 🌿")
console = Console()


@app.command()
def plan(
    destination: str = typer.Argument(..., help="Tên thành phố / địa điểm muốn đi (vd: 'Đà Lạt', 'Hà Nội', 'Kyoto')"),
    days: int = typer.Option(2, "--days", "-d", min=1, max=5, help="Số ngày du lịch"),
    budget: Literal["budget", "moderate", "treat"] = typer.Option("moderate", "--budget", "-b"),
    pace: Literal["chill", "balanced", "packed"] = typer.Option("balanced", "--pace", "-p"),
    transport: TravelMode = typer.Option("scooter", "--transport", "-t"),
    vibe: list[str] = typer.Option(["hot_tiktok", "cozy_cafe", "local_food"], "--vibe", "-v"),
    offline: bool = typer.Option(False, "--offline", help="Chạy không gọi mạng ngoài (dùng dữ liệu curated/fallback)"),
    export_web: bool = typer.Option(True, "--export-web/--no-export-web", help="Xuất JSON sang web/public/data/"),
) -> None:
    """Chạy đội 5 agent lên lịch trình tuyến tính cho một điểm đến."""
    settings = get_settings()
    store = TripStore(settings.db_path)
    orch = TripOrchestrator(settings, store)

    async def on_event(ev: AgentEvent) -> None:
        console.print(f"[bold green]{ev.emoji} {ev.agent}[/] [dim]({ev.role})[/]: {ev.message}")

    req = TripRequest(
        destination=destination,
        days=days,
        vibes=vibe,
        budget=budget,
        pace=pace,
        transport=transport,
    )
    trip = asyncio.run(orch.plan_trip(req, on_event=on_event, use_live_network=not offline))

    console.print()
    console.print(Panel.fit(f"[bold]{trip.title}[/]\n[dim]{trip.subtitle}[/]", border_style="green"))
    for day in trip.days:
        table = Table(title=f"{day.title} ({day.total_distance_km} km · {day.linearity_score}% tuyến tính)")
        table.add_column("Giờ", style="cyan", no_wrap=True)
        table.add_column("Hoạt động", style="magenta")
        table.add_column("Địa điểm chính", style="bold")
        table.add_column("Option thay thế", style="yellow")
        for s in day.slots:
            alt_text = " / ".join(b.place.name for b in s.backups[:2]) or "-"
            table.add_row(f"{s.start_time}-{s.end_time}", s.label, s.primary.name, alt_text)
        console.print(table)

    if export_web:
        export_static_data(Path("web/public/data"), extra_trips=[trip])
        console.print("[green]✓ Đã xuất JSON vào web/public/data/ để mở ngay trên web![/]")


@app.command("export-static")
def export_static(
    out_dir: Path = typer.Option(Path("web/public/data"), "--out", "-o", help="Thư mục xuất static JSON cho GitHub Pages"),
) -> None:
    """Xuất các trip mẫu + trip đã lưu trong SQLite ra JSON tĩnh cho GitHub Pages."""
    export_static_data(out_dir)
    console.print(f"[bold green]✓ Đã xuất static showcase data vào {out_dir}[/]")


def export_static_data(out_dir: Path, extra_trips: list | None = None) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    trips_dir = out_dir / "trips"
    trips_dir.mkdir(parents=True, exist_ok=True)

    settings = get_settings()
    store = TripStore(settings.db_path)

    showcase_trips = {t.trip_id: t for t in build_showcase_trips()}
    all_trips = dict(showcase_trips)
    for summary in store.list_trips():
        tid = str(summary["trip_id"])
        if tid in showcase_trips:
            continue
        loaded = store.get_trip(tid)
        if loaded:
            all_trips[tid] = loaded
    for t in extra_trips or []:
        all_trips[t.trip_id] = t

    index_items = []
    for trip in all_trips.values():
        (trips_dir / f"{trip.trip_id}.json").write_text(
            trip.model_dump_json(indent=2),
            encoding="utf-8",
        )
        index_items.append(
            {
                "trip_id": trip.trip_id,
                "destination": trip.destination,
                "title": trip.title,
                "subtitle": trip.subtitle,
                "island_theme": trip.island_theme,
                "days_count": len(trip.days),
                "stops_count": sum(len(d.slots) for d in trip.days),
                "created_at": trip.created_at,
                "vibes": trip.vibes,
            }
        )

    (out_dir / "index.json").write_text(
        json.dumps({"trips": index_items}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


@app.command()
def serve(
    host: str = typer.Option("127.0.0.1", "--host"),
    port: int = typer.Option(8000, "--port", "-p"),
    reload: bool = typer.Option(False, "--reload"),
) -> None:
    """Chạy FastAPI backend (+ static web nếu đã build)."""
    uvicorn.run("pokotrip.api:app", host=host, port=port, reload=reload)


@app.command()
def mcp() -> None:
    """Chạy PokoTrip MCP server qua stdio để cắm vào harness / Claude / Antigravity."""
    from pokotrip.mcp_server import mcp as mcp_server

    mcp_server.run()


if __name__ == "__main__":
    app()
