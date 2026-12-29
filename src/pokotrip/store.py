"""SQLite provenance store for places, trips, and agent event logs."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from pokotrip.models import AgentEvent, PlaceCandidate, TripAgenda


class TripStore:
    """Thread-safe lightweight SQLite store keeping verified candidates & saved trips."""

    def __init__(self, db_path: Path | str) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS places (
                    trip_id TEXT NOT NULL,
                    place_id TEXT NOT NULL,
                    payload TEXT NOT NULL,
                    PRIMARY KEY (trip_id, place_id)
                );
                CREATE TABLE IF NOT EXISTS trips (
                    trip_id TEXT PRIMARY KEY,
                    destination TEXT NOT NULL,
                    title TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    payload TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    trip_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    agent TEXT NOT NULL,
                    payload TEXT NOT NULL
                );
                """
            )

    def save_candidates(self, trip_id: str, places: list[PlaceCandidate]) -> None:
        with self._connect() as conn:
            conn.executemany(
                "INSERT OR REPLACE INTO places (trip_id, place_id, payload) VALUES (?, ?, ?)",
                [(trip_id, p.place_id, p.model_dump_json()) for p in places],
            )

    def get_candidates(self, trip_id: str) -> dict[str, PlaceCandidate]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT place_id, payload FROM places WHERE trip_id = ?",
                (trip_id,),
            ).fetchall()
        return {
            row["place_id"]: PlaceCandidate.model_validate_json(row["payload"])
            for row in rows
        }

    def save_trip(self, trip: TripAgenda) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO trips (trip_id, destination, title, created_at, payload)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    trip.trip_id,
                    trip.destination,
                    trip.title,
                    trip.created_at,
                    trip.model_dump_json(),
                ),
            )

    def get_trip(self, trip_id: str) -> TripAgenda | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT payload FROM trips WHERE trip_id = ?",
                (trip_id,),
            ).fetchone()
        if not row:
            return None
        return TripAgenda.model_validate_json(row["payload"])

    def list_trips(self) -> list[dict[str, object]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT trip_id, destination, title, created_at, payload FROM trips ORDER BY created_at DESC"
            ).fetchall()
        summaries: list[dict[str, object]] = []
        for row in rows:
            data = json.loads(row["payload"])
            summaries.append(
                {
                    "trip_id": row["trip_id"],
                    "destination": row["destination"],
                    "title": row["title"],
                    "subtitle": data.get("subtitle", ""),
                    "island_theme": data.get("island_theme", "sunny_street"),
                    "days_count": len(data.get("days", [])),
                    "stops_count": sum(len(d.get("slots", [])) for d in data.get("days", [])),
                    "created_at": row["created_at"],
                    "vibes": data.get("vibes", []),
                }
            )
        return summaries

    def append_event(self, trip_id: str, event: AgentEvent) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO events (trip_id, timestamp, agent, payload) VALUES (?, ?, ?, ?)",
                (trip_id, event.timestamp, event.agent, event.model_dump_json()),
            )
