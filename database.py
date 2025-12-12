"""
Database initialization and connection utilities.
"""
import sqlite3
from pathlib import Path
from contextlib import contextmanager
import json
from datetime import datetime

# Database file location
DB_PATH = Path(__file__).parent / "art_promo.db"
SCHEMA_PATH = Path(__file__).parent / "schema.sql"


def init_db():
    """Initialize the database with schema."""
    with get_db() as conn:
        with open(SCHEMA_PATH, 'r') as f:
            conn.executescript(f.read())
        conn.commit()
    print(f"Database initialized at {DB_PATH}")


@contextmanager
def get_db():
    """Context manager for database connections."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
    finally:
        conn.close()


def dict_from_row(row):
    """Convert sqlite3.Row to dictionary."""
    if row is None:
        return None
    return dict(zip(row.keys(), row))


def get_setting(key: str, default=None):
    """Get a setting value from the database."""
    with get_db() as conn:
        row = conn.execute(
            "SELECT value FROM settings WHERE key = ?", (key,)
        ).fetchone()
        return row['value'] if row else default


def set_setting(key: str, value: str):
    """Set a setting value in the database."""
    with get_db() as conn:
        conn.execute("""
            INSERT INTO settings (key, value, updated_at) 
            VALUES (?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(key) DO UPDATE SET value = ?, updated_at = CURRENT_TIMESTAMP
        """, (key, value, value))
        conn.commit()


def insert_post(platform: str, platform_id: str, content_type: str, 
                title: str, body: str, url: str, author: str = None,
                upvotes: int = 0, comments_count: int = 0,
                metadata: dict = None, platform_created_at: datetime = None):
    """Insert a post into the database, ignoring duplicates."""
    with get_db() as conn:
        try:
            conn.execute("""
                INSERT OR IGNORE INTO posts 
                (platform, platform_id, content_type, title, body, url, author,
                 upvotes, comments_count, metadata, platform_created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                platform, platform_id, content_type, title, body, url, author,
                upvotes, comments_count, 
                json.dumps(metadata) if metadata else None,
                platform_created_at.isoformat() if platform_created_at else None
            ))
            conn.commit()
            return conn.execute(
                "SELECT id FROM posts WHERE platform = ? AND platform_id = ?",
                (platform, platform_id)
            ).fetchone()['id']
        except Exception as e:
            print(f"Error inserting post: {e}")
            return None


def get_unanalyzed_posts(limit: int = 100):
    """Get posts that haven't been analyzed yet."""
    with get_db() as conn:
        rows = conn.execute("""
            SELECT * FROM posts 
            WHERE analyzed = FALSE 
            ORDER BY collected_at DESC 
            LIMIT ?
        """, (limit,)).fetchall()
        return [dict_from_row(row) for row in rows]


def get_high_priority_posts(limit: int = 50, platform: str = None, 
                            sentiment: str = None):
    """Get high-priority posts with their analysis data."""
    with get_db() as conn:
        query = """
            SELECT p.*, s.positive, s.negative, s.neutral, s.sentiment_label,
                   r.total_score, r.keyword_score, r.intent_score, 
                   r.engagement_score, r.recency_score, r.score_breakdown,
                   resp.suggested_response, resp.status as response_status
            FROM posts p
            JOIN relevance_scores r ON p.id = r.post_id
            LEFT JOIN sentiment_scores s ON p.id = s.post_id
            LEFT JOIN response_suggestions resp ON p.id = resp.post_id
            WHERE r.is_high_priority = TRUE
        """
        params = []
        
        if platform:
            query += " AND p.platform = ?"
            params.append(platform)
        if sentiment:
            query += " AND s.sentiment_label = ?"
            params.append(sentiment)
            
        query += " ORDER BY r.total_score DESC LIMIT ?"
        params.append(limit)
        
        rows = conn.execute(query, params).fetchall()
        return [dict_from_row(row) for row in rows]


def log_job_start(job_type: str) -> int:
    """Log the start of a scheduled job."""
    with get_db() as conn:
        cursor = conn.execute("""
            INSERT INTO job_runs (job_type, started_at, status)
            VALUES (?, CURRENT_TIMESTAMP, 'running')
        """, (job_type,))
        conn.commit()
        return cursor.lastrowid


def log_job_complete(job_id: int, items_processed: int = 0, 
                     error_message: str = None):
    """Log the completion of a scheduled job."""
    with get_db() as conn:
        status = 'failed' if error_message else 'completed'
        conn.execute("""
            UPDATE job_runs 
            SET completed_at = CURRENT_TIMESTAMP,
                status = ?,
                items_processed = ?,
                error_message = ?,
                duration_seconds = (julianday(CURRENT_TIMESTAMP) - julianday(started_at)) * 86400
            WHERE id = ?
        """, (status, items_processed, error_message, job_id))
        conn.commit()


if __name__ == "__main__":
    init_db()
    print("Database setup complete!")
