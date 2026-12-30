"""SQLite persistence and searchable frame index."""
from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path
from typing import Any

DEFAULT_DB = os.getenv("DATABASE_PATH", "data/drone_agent.db")


def _connect(db_path: str = DEFAULT_DB) -> sqlite3.Connection:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: str = DEFAULT_DB) -> None:
    with _connect(db_path) as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS frames (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            frame_no INTEGER NOT NULL,
            timestamp TEXT NOT NULL,
            location TEXT NOT NULL,
            altitude_m REAL NOT NULL,
            speed_mps REAL NOT NULL,
            description TEXT NOT NULL,
            objects_json TEXT NOT NULL,
            activity TEXT NOT NULL,
            summary TEXT NOT NULL,
            confidence REAL NOT NULL,
            analysis_source TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            frame_id INTEGER NOT NULL REFERENCES frames(id) ON DELETE CASCADE,
            timestamp TEXT NOT NULL,
            severity TEXT NOT NULL,
            rule_name TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(frame_id, rule_name)
        );
        CREATE INDEX IF NOT EXISTS idx_frames_timestamp ON frames(timestamp);
        CREATE INDEX IF NOT EXISTS idx_frames_location ON frames(location);
        CREATE INDEX IF NOT EXISTS idx_alerts_timestamp ON alerts(timestamp);
        """)


def clear_demo_data(db_path: str = DEFAULT_DB) -> None:
    with _connect(db_path) as conn:
        conn.execute("DELETE FROM alerts")
        conn.execute("DELETE FROM frames")


def insert_frame(frame: Any, analysis: Any, db_path: str = DEFAULT_DB) -> int:
    with _connect(db_path) as conn:
        cur = conn.execute(
            """INSERT INTO frames
            (frame_no, timestamp, location, altitude_m, speed_mps, description,
             objects_json, activity, summary, confidence, analysis_source)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                frame.frame_no, frame.timestamp, frame.location, frame.altitude_m,
                frame.speed_mps, frame.description, json.dumps(analysis.objects),
                analysis.activity, analysis.summary, analysis.confidence, analysis.source,
            ),
        )
        return int(cur.lastrowid)


def insert_alert(frame_id: int, timestamp: str, severity: str, rule_name: str,
                 message: str, db_path: str = DEFAULT_DB) -> None:
    with _connect(db_path) as conn:
        conn.execute(
            """INSERT OR IGNORE INTO alerts
            (frame_id, timestamp, severity, rule_name, message) VALUES (?, ?, ?, ?, ?)""",
            (frame_id, timestamp, severity, rule_name, message),
        )


def get_frames(search: str = "", location: str = "All", db_path: str = DEFAULT_DB) -> list[dict[str, Any]]:
    sql = "SELECT * FROM frames WHERE 1=1"
    params: list[Any] = []
    if location != "All":
        sql += " AND location = ?"
        params.append(location)
    if search.strip():
        term = f"%{search.strip().lower()}%"
        sql += " AND (lower(timestamp) LIKE ? OR lower(description) LIKE ? OR lower(objects_json) LIKE ? OR lower(summary) LIKE ? OR lower(activity) LIKE ?)"
        params.extend([term, term, term, term, term])
    sql += " ORDER BY timestamp ASC, frame_no ASC"
    with _connect(db_path) as conn:
        rows = conn.execute(sql, params).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        item["objects"] = json.loads(item.pop("objects_json"))
        result.append(item)
    return result


def get_alerts(db_path: str = DEFAULT_DB) -> list[dict[str, Any]]:
    with _connect(db_path) as conn:
        rows = conn.execute("SELECT * FROM alerts ORDER BY timestamp DESC, id DESC").fetchall()
    return [dict(row) for row in rows]


def get_locations(db_path: str = DEFAULT_DB) -> list[str]:
    with _connect(db_path) as conn:
        rows = conn.execute("SELECT DISTINCT location FROM frames ORDER BY location").fetchall()
    return [row[0] for row in rows]


def count_frames(db_path: str = DEFAULT_DB) -> int:
    with _connect(db_path) as conn:
        return int(conn.execute("SELECT COUNT(*) FROM frames").fetchone()[0])
