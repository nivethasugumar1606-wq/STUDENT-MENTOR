import sqlite3
import threading
import time
from datetime import datetime
from pathlib import Path
from contextlib import contextmanager

_DB_PATH = Path(__file__).resolve().parent / "data" / "chat.db"
_LOCK = threading.RLock()
_THREAD_LOCAL = threading.local()
_WAL_INITIALIZED = False


def _ensure_db_dir():
    _DB_PATH.parent.mkdir(parents=True, exist_ok=True)


def _get_connection():
    """Return a thread-local pooled SQLite connection tuned for high concurrency."""
    global _WAL_INITIALIZED
    conn = getattr(_THREAD_LOCAL, "conn", None)
    conn_path = getattr(_THREAD_LOCAL, "conn_path", None)
    if conn is not None and conn_path == _DB_PATH:
        return conn
    if conn is not None:
        try:
            conn.close()
        except Exception:
            pass
    _ensure_db_dir()
    conn = sqlite3.connect(str(_DB_PATH), timeout=30.0, check_same_thread=False)
    conn.execute("PRAGMA busy_timeout=15000")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA cache_size=-32000")
    conn.execute("PRAGMA temp_store=MEMORY")
    if not _WAL_INITIALIZED:
        with _LOCK:
            if not _WAL_INITIALIZED:
                try:
                    conn.execute("PRAGMA journal_mode=WAL")
                    _WAL_INITIALIZED = True
                except sqlite3.OperationalError:
                    pass
    _THREAD_LOCAL.conn = conn
    _THREAD_LOCAL.conn_path = _DB_PATH
    return conn


@contextmanager
def _get_db_cursor():
    """Yield a cursor on the thread-local connection with commit/rollback and busy retry."""
    conn = _get_connection()
    cursor = conn.cursor()
    try:
        yield cursor
        for attempt in range(4):
            try:
                conn.commit()
                break
            except sqlite3.OperationalError as exc:
                if "locked" in str(exc).lower() and attempt < 3:
                    time.sleep(0.05 * (attempt + 1))
                    continue
                raise
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        raise
    finally:
        cursor.close()


def initialize_database():
    """Initialize the database with required tables."""
    with _LOCK:
        with _get_db_cursor() as cursor:
            # Create conversations table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    pinned INTEGER NOT NULL DEFAULT 0
                )
            """)

            # Migration: add pinned column if it doesn't exist yet
            try:
                cursor.execute("ALTER TABLE conversations ADD COLUMN pinned INTEGER NOT NULL DEFAULT 0")
            except Exception:
                pass  # column already exists — safe to ignore

            # Create messages table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id TEXT NOT NULL,
                    sender TEXT NOT NULL,
                    message_text TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    FOREIGN KEY (conversation_id) REFERENCES conversations (id) ON DELETE CASCADE
                )
            """)

            # Create indexes for better performance
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_messages_conversation_id 
                ON messages(conversation_id)
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_messages_timestamp 
                ON messages(timestamp)
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_conversations_updated_at 
                ON conversations(updated_at)
            """)

            # ===== REVISION LIBRARY TABLES =====
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS revision_topics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    subject TEXT NOT NULL,
                    topic TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    date_added TEXT NOT NULL,
                    last_revised TEXT NOT NULL,
                    UNIQUE(subject, topic)
                )
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_revision_subject
                ON revision_topics(subject)
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_revision_topic
                ON revision_topics(topic)
            """)

            # ===== LIBRARY TOPICS (permanent 30-topic bank) =====
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS library_topics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    subject TEXT NOT NULL,
                    topic TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    UNIQUE(subject, topic)
                )
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_library_subject
                ON library_topics(subject)
            """)

            # ===== REVISION HISTORY (every topic the user studies) =====
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS revision_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    subject TEXT NOT NULL,
                    topic TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    date_added TEXT NOT NULL,
                    last_revised TEXT NOT NULL,
                    UNIQUE(subject, topic)
                )
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_rev_history_revised
                ON revision_history(last_revised)
            """)

            # ===== REVISION CYCLE STATE (tracks display offset) =====
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS revision_cycle_state (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    current_offset INTEGER NOT NULL DEFAULT 0
                )
            """)
            # Ensure the single state row exists
            cursor.execute("""
                INSERT OR IGNORE INTO revision_cycle_state (id, current_offset)
                VALUES (1, 0)
            """)      
            # ===== BOOKINGS (Block D — Accept/Decline flow) =====
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS bookings (
                    id TEXT PRIMARY KEY,
                    token TEXT NOT NULL UNIQUE,
                    mentor_id TEXT NOT NULL,
                    mentor_name TEXT NOT NULL,
                    mentor_email TEXT NOT NULL,
                    student_name TEXT NOT NULL,
                    student_email TEXT NOT NULL,
                    interview_type TEXT NOT NULL,
                    slot_date TEXT NOT NULL,
                    slot_time TEXT NOT NULL,
                    slot_label TEXT NOT NULL,
                    duration_minutes INTEGER NOT NULL DEFAULT 45,
                    meeting_link TEXT,
                    status TEXT NOT NULL DEFAULT 'pending',
                    created_at TEXT NOT NULL,
                    responded_at TEXT
                )
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_bookings_student_email
                ON bookings(student_email)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_bookings_mentor_email
                ON bookings(mentor_email)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_bookings_token
                ON bookings(token)
            """)

def _now_timestamp():
    return datetime.now().strftime("%H:%M")


def _now_datetime():
    return datetime.now().isoformat()


def generate_conversation_id():
    """Generate a unique conversation ID."""
    import uuid
    return f"conv_{uuid.uuid4().hex[:12]}"


def create_conversation(title=None):
    """Create a new conversation."""
    with _LOCK:
        with _get_db_cursor() as cursor:
            conv_id = generate_conversation_id()
            if not title:
                title = "New Chat"
            
            now = _now_datetime()
            cursor.execute(
                "INSERT INTO conversations (id, title, created_at, updated_at) VALUES (?, ?, ?, ?)",
                (conv_id, title, now, now)
            )
            return conv_id


def update_conversation_title(conversation_id, title):
    """Update the title of a conversation."""
    with _LOCK:
        with _get_db_cursor() as cursor:
            now = _now_datetime()
            cursor.execute(
                "UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?",
                (title, now, conversation_id)
            )


def update_conversation_timestamp(conversation_id):
    """Update the updated_at timestamp of a conversation."""
    with _LOCK:
        with _get_db_cursor() as cursor:
            now = _now_datetime()
            cursor.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ?",
                (now, conversation_id)
            )


def get_conversation(conversation_id):
    """Get a conversation by ID."""
    with _LOCK:
        with _get_db_cursor() as cursor:
            cursor.execute(
                "SELECT id, title, created_at, updated_at, pinned FROM conversations WHERE id = ?",
                (conversation_id,)
            )
            row = cursor.fetchone()
            if row:
                return {
                    "id": row[0],
                    "title": row[1],
                    "created_at": row[2],
                    "updated_at": row[3],
                    "pinned": bool(row[4])
                }
            return None


def get_all_conversations():
    """Get all conversations ordered by pinned DESC, then updated_at DESC."""
    with _LOCK:
        with _get_db_cursor() as cursor:
            cursor.execute(
                "SELECT id, title, created_at, updated_at, pinned FROM conversations "
                "ORDER BY pinned DESC, updated_at DESC"
            )
            rows = cursor.fetchall()
            return [
                {
                    "id": row[0],
                    "title": row[1],
                    "created_at": row[2],
                    "updated_at": row[3],
                    "pinned": bool(row[4])
                }
                for row in rows
            ]


def delete_conversation(conversation_id):
    """Delete a conversation and all its messages."""
    with _LOCK:
        with _get_db_cursor() as cursor:
            cursor.execute("DELETE FROM messages WHERE conversation_id = ?", (conversation_id,))
            cursor.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))


def toggle_pin_conversation(conversation_id):
    """Toggle the pinned state of a conversation. Returns the new pinned state."""
    with _LOCK:
        with _get_db_cursor() as cursor:
            cursor.execute(
                "SELECT pinned FROM conversations WHERE id = ?", (conversation_id,)
            )
            row = cursor.fetchone()
            if not row:
                return None
            new_pinned = 0 if row[0] else 1
            cursor.execute(
                "UPDATE conversations SET pinned = ? WHERE id = ?",
                (new_pinned, conversation_id)
            )
            return bool(new_pinned)


def search_conversations(query):
    """Search conversations by title (case-insensitive)."""
    with _LOCK:
        with _get_db_cursor() as cursor:
            pattern = f"%{query}%"
            cursor.execute(
                "SELECT id, title, created_at, updated_at, pinned FROM conversations "
                "WHERE title LIKE ? ORDER BY pinned DESC, updated_at DESC",
                (pattern,)
            )
            rows = cursor.fetchall()
            return [
                {
                    "id": row[0],
                    "title": row[1],
                    "created_at": row[2],
                    "updated_at": row[3],
                    "pinned": bool(row[4])
                }
                for row in rows
            ]


def add_message(conversation_id, sender, message_text, timestamp=None):
    """Add a message to a conversation."""
    with _LOCK:
        with _get_db_cursor() as cursor:
            ts = timestamp or _now_timestamp()
            cursor.execute(
                "INSERT INTO messages (conversation_id, sender, message_text, timestamp) VALUES (?, ?, ?, ?)",
                (conversation_id, sender, message_text, ts)
            )
            # Update conversation timestamp using the same active cursor/transaction
            cursor.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ?",
                (_now_datetime(), conversation_id)
            )
            return {
                "conversation_id": conversation_id,
                "sender": sender,
                "message_text": message_text,
                "timestamp": ts
            }


def get_conversation_messages(conversation_id, limit=None):
    """Get messages in the order they were saved.

    ``timestamp`` is intentionally a short display value (for example, ``14:05``),
    so it must not be used to reconstruct a conversation.  The SQLite primary key
    is the reliable chronological order, including across days.
    """
    with _LOCK:
        with _get_db_cursor() as cursor:
            if limit:
                cursor.execute(
                    "SELECT sender, message_text, timestamp FROM ("
                    "SELECT id, sender, message_text, timestamp FROM messages "
                    "WHERE conversation_id = ? ORDER BY id DESC LIMIT ?"
                    ") ORDER BY id ASC",
                    (conversation_id, limit)
                )
            else:
                cursor.execute(
                    "SELECT sender, message_text, timestamp FROM messages WHERE conversation_id = ? ORDER BY id ASC",
                    (conversation_id,)
                )
            rows = cursor.fetchall()
            return [
                {
                    "sender": row[0],
                    "messageText": row[1],
                    "timestamp": row[2]
                }
                for row in rows
            ]


def get_all_messages(limit=None):
    """Get all messages (for backward compatibility)."""
    with _LOCK:
        with _get_db_cursor() as cursor:
            if limit:
                cursor.execute(
                    "SELECT sender, message_text, timestamp FROM messages ORDER BY timestamp DESC LIMIT ?",
                    (limit,)
                )
            else:
                cursor.execute(
                    "SELECT sender, message_text, timestamp FROM messages ORDER BY timestamp DESC"
                )
            rows = cursor.fetchall()
            return [
                {
                    "sender": row[0],
                    "messageText": row[1],
                    "timestamp": row[2]
                }
                for row in rows
            ]


# ===========================================================================
# REVISION LIBRARY — permanent topic bank (topics are NEVER deleted on refresh)
# ===========================================================================

def get_all_revision_topics():
    """Return all saved revision topics ordered by subject, then topic."""
    with _LOCK:
        with _get_db_cursor() as cursor:
            cursor.execute(
                "SELECT id, subject, topic, summary, date_added, last_revised "
                "FROM revision_topics ORDER BY subject ASC, topic ASC"
            )
            rows = cursor.fetchall()
            return [
                {
                    "id": row[0],
                    "subject": row[1],
                    "topic": row[2],
                    "summary": row[3],
                    "date_added": row[4],
                    "last_revised": row[5],
                }
                for row in rows
            ]


def upsert_revision_topic(subject, topic, summary):
    """Insert a new revision topic or update its summary if it already exists.
    Old topics and summaries are NEVER deleted — only updated when re-submitted.
    Returns the saved topic row.
    """
    with _LOCK:
        with _get_db_cursor() as cursor:
            now = _now_datetime()
            # Check if topic already exists
            cursor.execute(
                "SELECT id FROM revision_topics WHERE subject = ? AND topic = ?",
                (subject, topic)
            )
            existing = cursor.fetchone()
            if existing:
                cursor.execute(
                    "UPDATE revision_topics SET summary = ?, last_revised = ? WHERE id = ?",
                    (summary, now, existing[0])
                )
            else:
                cursor.execute(
                    "INSERT INTO revision_topics (subject, topic, summary, date_added, last_revised) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (subject, topic, summary, now, now)
                )
            cursor.execute(
                "SELECT id, subject, topic, summary, date_added, last_revised "
                "FROM revision_topics WHERE subject = ? AND topic = ?",
                (subject, topic)
            )
            row = cursor.fetchone()
            if row:
                return {
                    "id": row[0],
                    "subject": row[1],
                    "topic": row[2],
                    "summary": row[3],
                    "date_added": row[4],
                    "last_revised": row[5],
                }
            return None


def mark_topic_revised(topic_id):
    """Update the last_revised timestamp for a topic."""
    with _LOCK:
        with _get_db_cursor() as cursor:
            now = _now_datetime()
            cursor.execute(
                "UPDATE revision_topics SET last_revised = ? WHERE id = ?",
                (now, topic_id)
            )


def search_revision_topics(query):
    """Search topics by subject or topic name (case-insensitive)."""
    with _LOCK:
        with _get_db_cursor() as cursor:
            pattern = f"%{query}%"
            cursor.execute(
                "SELECT id, subject, topic, summary, date_added, last_revised "
                "FROM revision_topics "
                "WHERE subject LIKE ? OR topic LIKE ? "
                "ORDER BY subject ASC, topic ASC",
                (pattern, pattern)
            )
            rows = cursor.fetchall()
            return [
                {
                    "id": row[0],
                    "subject": row[1],
                    "topic": row[2],
                    "summary": row[3],
                    "date_added": row[4],
                    "last_revised": row[5],
                }
                for row in rows
            ]


def get_revision_topic_count():
    """Return the total number of saved revision topics."""
    with _LOCK:
        with _get_db_cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM revision_topics")
            row = cursor.fetchone()
            return row[0] if row else 0


# ===========================================================================
# LIBRARY TOPICS — permanent 30-topic bank (never deleted)
# ===========================================================================

def seed_library_topics(topics_list):
    """Seed library_topics with topics_list.
    Inserts new topics or updates summaries of existing topics.
    """
    updated = 0
    with _LOCK:
        with _get_db_cursor() as cursor:
            for t in topics_list:
                try:
                    cursor.execute(
                        "SELECT id FROM library_topics WHERE subject = ? AND topic = ?",
                        (t["subject"], t["topic"])
                    )
                    existing = cursor.fetchone()
                    if existing:
                        cursor.execute(
                            "UPDATE library_topics SET summary = ? WHERE id = ?",
                            (t["summary"], existing[0])
                        )
                    else:
                        cursor.execute(
                            "INSERT INTO library_topics (subject, topic, summary) VALUES (?, ?, ?)",
                            (t["subject"], t["topic"], t["summary"])
                        )
                    updated += 1
                except Exception:
                    pass
    return updated


def update_library_topic_summary(topic_id: int, new_summary: str):
    """Update summary for a specific topic in library_topics by ID."""
    with _LOCK:
        with _get_db_cursor() as cursor:
            cursor.execute(
                "UPDATE library_topics SET summary = ? WHERE id = ?",
                (new_summary, topic_id)
            )
            return cursor.rowcount > 0


def get_library_topic_by_id(topic_id: int):
    """Get a single topic from library_topics by ID."""
    with _LOCK:
        with _get_db_cursor() as cursor:
            cursor.execute(
                "SELECT id, subject, topic, summary FROM library_topics WHERE id = ?",
                (topic_id,)
            )
            row = cursor.fetchone()
            if row:
                return {"id": row[0], "subject": row[1], "topic": row[2], "summary": row[3]}
            return None


def get_library_topics_count():
    """Return total rows in library_topics."""
    with _LOCK:
        with _get_db_cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM library_topics")
            row = cursor.fetchone()
            return row[0] if row else 0


def get_library_page(offset: int, limit: int = 10):
    """Return *limit* topics from library_topics starting at *offset*.
    Wraps around when offset exceeds the total count.
    """
    with _LOCK:
        with _get_db_cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM library_topics")
            total = cursor.fetchone()[0]
            if total == 0:
                return [], 0
            safe_offset = offset % total
            cursor.execute(
                "SELECT id, subject, topic, summary FROM library_topics "
                "ORDER BY id ASC LIMIT ? OFFSET ?",
                (limit, safe_offset)
            )
            rows = cursor.fetchall()
            result = [
                {"id": r[0], "subject": r[1], "topic": r[2], "summary": r[3]}
                for r in rows
            ]
            # If we hit the end of the table, wrap around from the start
            if len(result) < limit and total > limit:
                needed = limit - len(result)
                cursor.execute(
                    "SELECT id, subject, topic, summary FROM library_topics "
                    "ORDER BY id ASC LIMIT ?",
                    (needed,)
                )
                wrap_rows = cursor.fetchall()
                result += [
                    {"id": r[0], "subject": r[1], "topic": r[2], "summary": r[3]}
                    for r in wrap_rows
                ]
            return result, total


def get_library_subjects():
    """Return a list of distinct subjects from library_topics with topic counts."""
    with _LOCK:
        with _get_db_cursor() as cursor:
            cursor.execute(
                "SELECT subject, COUNT(*) as cnt FROM library_topics "
                "GROUP BY subject ORDER BY subject ASC"
            )
            rows = cursor.fetchall()
            return [{"subject": r[0], "count": r[1]} for r in rows]


def get_library_topics_by_subject(subject: str):
    """Return all topics for a given subject from library_topics."""
    with _LOCK:
        with _get_db_cursor() as cursor:
            cursor.execute(
                "SELECT id, subject, topic, summary FROM library_topics "
                "WHERE subject = ? ORDER BY id ASC",
                (subject,)
            )
            rows = cursor.fetchall()
            return [
                {"id": r[0], "subject": r[1], "topic": r[2], "summary": r[3]}
                for r in rows
            ]


def get_current_cycle_offset():
    """Return the current display offset from revision_cycle_state."""
    with _LOCK:
        with _get_db_cursor() as cursor:
            cursor.execute("SELECT current_offset FROM revision_cycle_state WHERE id = 1")
            row = cursor.fetchone()
            return row[0] if row else 0


def advance_cycle_offset(step: int = 10):
    """Advance the cycle offset by *step* and return the NEW offset."""
    with _LOCK:
        with _get_db_cursor() as cursor:
            cursor.execute("SELECT current_offset FROM revision_cycle_state WHERE id = 1")
            row = cursor.fetchone()
            current = row[0] if row else 0
            new_offset = current + step
            cursor.execute(
                "UPDATE revision_cycle_state SET current_offset = ? WHERE id = 1",
                (new_offset,)
            )
            return new_offset


# ===========================================================================
# REVISION HISTORY — everything the user has studied (never deleted)
# ===========================================================================

def save_to_revision_history(subject: str, topic: str, summary: str):
    """Upsert a topic into revision_history.
    date_added is set only on first insert; last_revised is always updated.
    """
    with _LOCK:
        with _get_db_cursor() as cursor:
            now = _now_datetime()
            cursor.execute(
                "SELECT id, date_added FROM revision_history "
                "WHERE subject = ? AND topic = ?",
                (subject, topic)
            )
            existing = cursor.fetchone()
            if existing:
                cursor.execute(
                    "UPDATE revision_history SET summary = ?, last_revised = ? "
                    "WHERE id = ?",
                    (summary, now, existing[0])
                )
            else:
                cursor.execute(
                    "INSERT INTO revision_history "
                    "(subject, topic, summary, date_added, last_revised) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (subject, topic, summary, now, now)
                )


def get_revision_history():
    """Return all rows from revision_history ordered by last_revised DESC."""
    with _LOCK:
        with _get_db_cursor() as cursor:
            cursor.execute(
                "SELECT id, subject, topic, summary, date_added, last_revised "
                "FROM revision_history ORDER BY last_revised DESC"
            )
            rows = cursor.fetchall()
            return [
                {
                    "id": r[0],
                    "subject": r[1],
                    "topic": r[2],
                    "summary": r[3],
                    "date_added": r[4],
                    "last_revised": r[5],
                }
                for r in rows
            ]



# ===========================================================================
# BOOKINGS — Accept/Decline flow (Block D)
# ===========================================================================

def create_booking(booking_id, token, mentor_id, mentor_name, mentor_email,
                   student_name, student_email, interview_type,
                   slot_date, slot_time, slot_label, duration_minutes,
                   meeting_link):
    """Insert a new booking with status='pending' and return the row."""
    with _LOCK:
        with _get_db_cursor() as cursor:
            now = _now_datetime()
            cursor.execute(
                """INSERT INTO bookings
                   (id, token, mentor_id, mentor_name, mentor_email,
                    student_name, student_email, interview_type,
                    slot_date, slot_time, slot_label, duration_minutes,
                    meeting_link, status, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)""",
                (booking_id, token, mentor_id, mentor_name, mentor_email,
                 student_name, student_email, interview_type,
                 slot_date, slot_time, slot_label, duration_minutes,
                 meeting_link, now)
            )
            return _row_to_booking(cursor.execute(
                """SELECT id, token, mentor_id, mentor_name, mentor_email,
                          student_name, student_email, interview_type,
                          slot_date, slot_time, slot_label, duration_minutes,
                          meeting_link, status, created_at, responded_at
                   FROM bookings WHERE id = ?""",
                (booking_id,)
            ).fetchone())


def get_booking_by_id(booking_id):
    """Fetch a single booking row as a dict, or None."""
    with _LOCK:
        with _get_db_cursor() as cursor:
            cursor.execute(
                """SELECT id, token, mentor_id, mentor_name, mentor_email,
                          student_name, student_email, interview_type,
                          slot_date, slot_time, slot_label, duration_minutes,
                          meeting_link, status, created_at, responded_at
                   FROM bookings WHERE id = ?""",
                (booking_id,)
            )
            return _row_to_booking(cursor.fetchone())


def get_booking_by_token(token):
    """Fetch a single booking row by its accept/decline token."""
    with _LOCK:
        with _get_db_cursor() as cursor:
            cursor.execute(
                """SELECT id, token, mentor_id, mentor_name, mentor_email,
                          student_name, student_email, interview_type,
                          slot_date, slot_time, slot_label, duration_minutes,
                          meeting_link, status, created_at, responded_at
                   FROM bookings WHERE token = ?""",
                (token,)
            )
            return _row_to_booking(cursor.fetchone())


def update_booking_status(token, new_status):
    """Mark a booking as 'accepted' or 'declined'. Returns updated row or None."""
    if new_status not in ('accepted', 'declined'):
        raise ValueError("new_status must be 'accepted' or 'declined'")
    with _LOCK:
        with _get_db_cursor() as cursor:
            now = _now_datetime()
            cursor.execute(
                """UPDATE bookings SET status = ?, responded_at = ?
                   WHERE token = ?""",
                (new_status, now, token)
            )
            if cursor.rowcount == 0:
                return None
            cursor.execute(
                """SELECT id, token, mentor_id, mentor_name, mentor_email,
                          student_name, student_email, interview_type,
                          slot_date, slot_time, slot_label, duration_minutes,
                          meeting_link, status, created_at, responded_at
                   FROM bookings WHERE token = ?""",
                (token,)
            )
            return _row_to_booking(cursor.fetchone())


def get_bookings_for_student(student_email):
    """Return all bookings for a given student, newest first."""
    with _LOCK:
        with _get_db_cursor() as cursor:
            cursor.execute(
                """SELECT id, token, mentor_id, mentor_name, mentor_email,
                          student_name, student_email, interview_type,
                          slot_date, slot_time, slot_label, duration_minutes,
                          meeting_link, status, created_at, responded_at
                   FROM bookings WHERE student_email = ?
                   ORDER BY created_at DESC""",
                (student_email,)
            )
            rows = cursor.fetchall()
            return [_row_to_booking(r) for r in rows]


def _row_to_booking(row):
    """Convert a bookings table row into a dict."""
    if not row:
        return None
    return {
        "id": row[0],
        "token": row[1],
        "mentor_id": row[2],
        "mentor_name": row[3],
        "mentor_email": row[4],
        "student_name": row[5],
        "student_email": row[6],
        "interview_type": row[7],
        "slot_date": row[8],
        "slot_time": row[9],
        "slot_label": row[10],
        "duration_minutes": row[11],
        "meeting_link": row[12],
        "status": row[13],
        "created_at": row[14],
        "responded_at": row[15],
    }