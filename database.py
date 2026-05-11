from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from models import PostStatus, PostRecord


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_db_path() -> str:
    return os.getenv("DATABASE_PATH", "linkedin_editorial.db")


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                topic TEXT NOT NULL,
                angle TEXT,
                audience TEXT,
                objective TEXT,
                content TEXT NOT NULL,
                status TEXT NOT NULL,
                review_json TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


def create_post(
    topic: str,
    angle: Optional[str],
    audience: Optional[str],
    objective: Optional[str],
    content: str,
    status: PostStatus = PostStatus.DRAFT,
) -> int:
    now = utc_now()
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO posts (topic, angle, audience, objective, content, status, review_json, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (topic, angle, audience, objective, content, status.value, None, now, now),
        )
        conn.commit()
        return int(cur.lastrowid)


def update_post_review(post_id: int, content: str, status: PostStatus, review_json: Dict[str, Any]) -> None:
    now = utc_now()
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE posts
            SET content = ?, status = ?, review_json = ?, updated_at = ?
            WHERE id = ?
            """,
            (content, status.value, json.dumps(review_json, ensure_ascii=False), now, post_id),
        )
        conn.commit()


def update_post_status(post_id: int, status: PostStatus) -> None:
    now = utc_now()
    with get_connection() as conn:
        conn.execute(
            "UPDATE posts SET status = ?, updated_at = ? WHERE id = ?",
            (status.value, now, post_id),
        )
        conn.commit()


def get_post(post_id: int) -> Optional[PostRecord]:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()

    if not row:
        return None

    return row_to_post(row)


def list_posts(limit: int = 50) -> List[PostRecord]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM posts ORDER BY created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()

    return [row_to_post(row) for row in rows]


def row_to_post(row: sqlite3.Row) -> PostRecord:
    review_json = None
    if row["review_json"]:
        try:
            review_json = json.loads(row["review_json"])
        except json.JSONDecodeError:
            review_json = {"raw": row["review_json"]}

    return PostRecord(
        id=int(row["id"]),
        topic=row["topic"],
        angle=row["angle"],
        audience=row["audience"],
        objective=row["objective"],
        content=row["content"],
        status=PostStatus(row["status"]),
        review_json=review_json,
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )
