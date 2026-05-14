"""Database operations for Traffic Violation Detection System."""
import sqlite3
import hashlib
import secrets
from datetime import datetime
from typing import List, Optional, Dict, Any
from contextlib import contextmanager

from config import DATABASE_URL, BASE_DIR
from config import DEFAULT_ADMIN_USERNAME, DEFAULT_ADMIN_PASSWORD
from law_rules import get_violation_law


class Database:
    def __init__(self, db_path: str = None):
        self.db_path = db_path or str(BASE_DIR / DATABASE_URL)
        self.init_db()

    @contextmanager
    def get_connection(self):
        """Context manager for database connections."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def init_db(self):
        """Initialize database with violations table."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS violations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    type TEXT NOT NULL,
                    timestamp DATETIME NOT NULL,
                    image_path TEXT,
                    plate TEXT,
                    confidence REAL,
                    video_path TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            self._ensure_column(cursor, "violations", "fine_amount", "INTEGER DEFAULT 0")
            self._ensure_column(cursor, "violations", "law_section", "TEXT")
            self._ensure_column(cursor, "violations", "law_description", "TEXT")
            self._ensure_column(cursor, "violations", "status", "TEXT DEFAULT 'pending'")
            self._ensure_column(cursor, "violations", "reviewed_by", "TEXT")
            self._ensure_column(cursor, "violations", "notes", "TEXT")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL CHECK(role IN ('viewer', 'reviewer', 'admin')),
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS audit_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    action TEXT NOT NULL,
                    entity_type TEXT,
                    entity_id INTEGER,
                    actor TEXT,
                    details TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS notifications (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    message TEXT NOT NULL,
                    category TEXT NOT NULL DEFAULT 'info',
                    violation_id INTEGER,
                    link TEXT,
                    is_read INTEGER DEFAULT 0,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            cursor.execute("SELECT COUNT(*) AS total FROM users")
            if cursor.fetchone()["total"] == 0:
                cursor.execute("""
                    INSERT INTO users (username, password_hash, role)
                    VALUES (?, ?, 'admin')
                """, (
                    DEFAULT_ADMIN_USERNAME,
                    self.hash_password(DEFAULT_ADMIN_PASSWORD),
                ))
            law = get_violation_law("no_helmet")
            cursor.execute("""
                UPDATE violations
                SET fine_amount = ?,
                    law_section = COALESCE(law_section, ?),
                    law_description = COALESCE(law_description, ?),
                    status = COALESCE(status, 'pending')
                WHERE type = 'no_helmet' AND COALESCE(fine_amount, 0) = 0
            """, (law["fine_amount"], law["law_section"], law["law_description"]))
            conn.commit()

    def _ensure_column(self, cursor, table: str, column: str, definition: str):
        cursor.execute(f"PRAGMA table_info({table})")
        columns = {row["name"] for row in cursor.fetchall()}
        if column not in columns:
            cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")

    @staticmethod
    def hash_password(password: str, salt: str = None) -> str:
        salt = salt or secrets.token_hex(16)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 120000)
        return f"{salt}${digest.hex()}"

    @staticmethod
    def verify_password(password: str, password_hash: str) -> bool:
        try:
            salt, _ = password_hash.split("$", 1)
        except ValueError:
            return False
        return secrets.compare_digest(Database.hash_password(password, salt), password_hash)

    def add_violation(self, violation_type: str, timestamp: datetime,
                     image_path: str = None, plate: str = None,
                     confidence: float = None, video_path: str = None,
                     fine_amount: int = 0, law_section: str = None,
                     law_description: str = None, status: str = "pending") -> int:
        """Add a new violation record."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO violations (
                    type, timestamp, image_path, plate, confidence, video_path,
                    fine_amount, law_section, law_description, status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                violation_type, timestamp, image_path, plate, confidence, video_path,
                fine_amount, law_section, law_description, status
            ))
            conn.commit()
            return cursor.lastrowid

    def get_violations(
        self,
        limit: int = 100,
        offset: int = 0,
        violation_type: Optional[str] = None,
        status: Optional[str] = None,
        query: Optional[str] = None,
        plate: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        min_fine: Optional[int] = None,
        max_fine: Optional[int] = None,
        sort_by: str = "timestamp DESC",
    ) -> List[Dict[str, Any]]:
        """Get violations ordered by timestamp with optional filters."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            where = ["type NOT IN ('seatbelt', 'no_seatbelt')"]
            params: List[Any] = []
            if violation_type:
                where.append("type = ?")
                params.append(violation_type)
            if status and status != "all":
                where.append("status = ?")
                params.append(status)
            if query:
                where.append("(LOWER(type) LIKE ? OR LOWER(COALESCE(plate, '')) LIKE ? OR CAST(id AS TEXT) LIKE ?)")
                like = f"%{query.lower()}%"
                params.extend([like, like, like])
            if plate:
                where.append("LOWER(COALESCE(plate, '')) LIKE ?")
                params.append(f"%{plate.lower()}%")
            if start_date:
                where.append("date(timestamp) >= date(?)")
                params.append(start_date)
            if end_date:
                where.append("date(timestamp) <= date(?)")
                params.append(end_date)
            if min_fine is not None:
                where.append("COALESCE(fine_amount, 0) >= ?")
                params.append(min_fine)
            if max_fine is not None:
                where.append("COALESCE(fine_amount, 0) <= ?")
                params.append(max_fine)

            where_sql = f"WHERE {' AND '.join(where)}" if where else ""
            sort_sql = sort_by if sort_by in {"timestamp DESC", "timestamp ASC", "created_at DESC", "created_at ASC", "fine_amount DESC", "fine_amount ASC"} else "timestamp DESC"
            params.extend([limit, offset])
            cursor.execute(f"""
                SELECT id, type, timestamp, image_path, plate, confidence, video_path,
                       fine_amount, law_section, law_description, status, reviewed_by,
                       notes, created_at
                FROM violations
                {where_sql}
                ORDER BY {sort_sql}
                LIMIT ? OFFSET ?
            """, params)
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    def get_violation_by_id(self, violation_id: int) -> Optional[Dict[str, Any]]:
        """Get a single violation by ID."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, type, timestamp, image_path, plate, confidence, video_path,
                       fine_amount, law_section, law_description, status, reviewed_by,
                       notes, created_at
                FROM violations
                WHERE id = ?
            """, (violation_id,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def get_violations_by_type(self, violation_type: str) -> List[Dict[str, Any]]:
        """Get violations filtered by type."""
        return self.get_violations(limit=1000, offset=0, violation_type=violation_type)

    def get_stats(self) -> Dict[str, int]:
        """Get statistics for dashboard."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT
                    COUNT(*) as total,
                    COALESCE(SUM(CASE WHEN type = 'no_helmet' THEN 1 ELSE 0 END), 0) as no_helmet,
                    COALESCE(SUM(CASE WHEN type = 'helmet' THEN 1 ELSE 0 END), 0) as helmet,
                    COALESCE(SUM(fine_amount), 0) as total_fines,
                    COALESCE(SUM(CASE WHEN status = 'approved' THEN 1 ELSE 0 END), 0) as approved,
                    COALESCE(SUM(CASE WHEN status = 'rejected' THEN 1 ELSE 0 END), 0) as rejected,
                    COALESCE(SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END), 0) as pending
                FROM violations
                WHERE type NOT IN ('seatbelt', 'no_seatbelt')
            """)
            row = cursor.fetchone()
            return dict(row) if row else {"total": 0, "no_helmet": 0, "helmet": 0}

    def delete_violation(self, violation_id: int) -> bool:
        """Delete a violation record."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM violations WHERE id = ?", (violation_id,))
            conn.commit()
            return cursor.rowcount > 0

    def update_violation_status(self, violation_id: int, status: str,
                                reviewed_by: str = None, notes: str = None) -> bool:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE violations
                SET status = ?, reviewed_by = ?, notes = ?
                WHERE id = ?
            """, (status, reviewed_by, notes, violation_id))
            conn.commit()
            return cursor.rowcount > 0

    def log_event(self, action: str, actor: str = None, entity_type: str = None,
                  entity_id: int = None, details: str = None) -> int:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO audit_logs (action, entity_type, entity_id, actor, details)
                VALUES (?, ?, ?, ?, ?)
            """, (action, entity_type, entity_id, actor, details))
            conn.commit()
            return cursor.lastrowid

    def get_audit_logs(self, limit: int = 100, offset: int = 0, violation_id: int = None) -> List[Dict[str, Any]]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            params: List[Any] = []
            where = ""
            if violation_id is not None:
                where = "WHERE entity_type = 'violation' AND entity_id = ?"
                params.append(violation_id)
            params.extend([limit, offset])
            cursor.execute(f"""
                SELECT id, action, entity_type, entity_id, actor, details, created_at
                FROM audit_logs
                {where}
                ORDER BY created_at DESC, id DESC
                LIMIT ? OFFSET ?
            """, params)
            return [dict(row) for row in cursor.fetchall()]

    def add_notification(self, title: str, message: str, category: str = "info",
                         violation_id: int = None, link: str = None) -> int:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO notifications (title, message, category, violation_id, link)
                VALUES (?, ?, ?, ?, ?)
            """, (title, message, category, violation_id, link))
            conn.commit()
            return cursor.lastrowid

    def get_notifications(
        self,
        limit: int = 50,
        offset: int = 0,
        unread_only: bool = False,
        violation_id: int = None,
    ) -> List[Dict[str, Any]]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            params: List[Any] = []
            where_clauses = []
            if unread_only:
                where_clauses.append("is_read = 0")
            if violation_id is not None:
                where_clauses.append("violation_id = ?")
                params.append(violation_id)
            where = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
            params.extend([limit, offset])
            cursor.execute(f"""
                SELECT id, title, message, category, violation_id, link, is_read, created_at
                FROM notifications
                {where}
                ORDER BY created_at DESC, id DESC
                LIMIT ? OFFSET ?
            """, params)
            return [dict(row) for row in cursor.fetchall()]

    def mark_notification_read(self, notification_id: int) -> bool:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE notifications SET is_read = 1 WHERE id = ?
            """, (notification_id,))
            conn.commit()
            return cursor.rowcount > 0

    def get_unread_notification_count(self) -> int:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) AS total FROM notifications WHERE is_read = 0")
            row = cursor.fetchone()
            return int(row["total"]) if row else 0

    def get_analytics(self) -> Dict[str, Any]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT date(timestamp) AS day, COUNT(*) AS total
                FROM violations
                GROUP BY date(timestamp)
                ORDER BY day DESC
                LIMIT 14
            """)
            daily = [dict(row) for row in cursor.fetchall()][::-1]

            cursor.execute("""
                SELECT strftime('%H', timestamp) AS hour, COUNT(*) AS total
                FROM violations
                GROUP BY strftime('%H', timestamp)
                ORDER BY hour
            """)
            hourly = [dict(row) for row in cursor.fetchall()]

            cursor.execute("""
                SELECT type, COUNT(*) AS total
                FROM violations
                GROUP BY type
                ORDER BY total DESC
            """)
            top_types = [dict(row) for row in cursor.fetchall()]

            cursor.execute("""
                SELECT status, COUNT(*) AS total
                FROM violations
                GROUP BY status
            """)
            status_breakdown = {row["status"]: row["total"] for row in cursor.fetchall()}

            cursor.execute("""
                SELECT COUNT(*) AS total, COALESCE(SUM(fine_amount), 0) AS fine_total
                FROM violations
            """)
            totals = cursor.fetchone() or {"total": 0, "fine_total": 0}

            cursor.execute("""
                SELECT action, actor, entity_type, entity_id, details, created_at
                FROM audit_logs
                ORDER BY created_at DESC, id DESC
                LIMIT 8
            """)
            recent_activity = [dict(row) for row in cursor.fetchall()]

            return {
                "daily_violations": daily,
                "hourly_violations": hourly,
                "top_types": top_types,
                "status_breakdown": status_breakdown,
                "total_violations": int(totals["total"]),
                "total_fine_amount": int(totals["fine_total"]),
                "recent_activity": recent_activity,
                "unread_notifications": self.get_unread_notification_count(),
            }

    def get_user_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, username, password_hash, role, created_at FROM users WHERE username = ?", (username,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def get_user_by_id(self, user_id: int) -> Optional[Dict[str, Any]]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, username, role, created_at FROM users WHERE id = ?", (user_id,))
            row = cursor.fetchone()
            return dict(row) if row else None

    def add_user(self, username: str, password: str, role: str) -> int:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO users (username, password_hash, role)
                VALUES (?, ?, ?)
            """, (username, self.hash_password(password), role))
            conn.commit()
            return cursor.lastrowid

    def list_users(self) -> List[Dict[str, Any]]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT id, username, role, created_at FROM users ORDER BY id")
            return [dict(row) for row in cursor.fetchall()]


# Global database instance
db = Database()
