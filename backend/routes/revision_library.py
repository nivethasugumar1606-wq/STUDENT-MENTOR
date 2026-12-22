"""
Revision Library routes
-----------------------
All revision topics and summaries are stored PERMANENTLY in SQLite.
Refreshing cycles through the 30-topic bank 10 at a time — topics are NEVER deleted.
Individual topic summaries can be refreshed on demand with full AI summaries.
"""
import logging
import os

from flask import Blueprint, jsonify, request

from database import (
    initialize_database,
    get_all_revision_topics,
    upsert_revision_topic,
    mark_topic_revised,
    search_revision_topics,
    get_revision_topic_count,
    seed_library_topics,
    get_library_topics_count,
    get_library_page,
    get_current_cycle_offset,
    advance_cycle_offset,
    save_to_revision_history,
    get_revision_history,
    update_library_topic_summary,
    get_library_topic_by_id,
    get_library_subjects,
    get_library_topics_by_subject,
)
from services.gemini_service import GeminiServiceError, _get_client, _api_key
from topics_data import LIBRARY_TOPICS_30

from google.genai import types

logger = logging.getLogger(__name__)

revision_bp = Blueprint("revision", __name__)

# Ensure DB is ready
initialize_database()

# ---------------------------------------------------------------------------
# 25 seed topics organised by subject (used as the initial library)
# (kept for backward-compatibility with the old /revision/topics endpoint)
# ---------------------------------------------------------------------------
SEED_TOPICS = [
    # DBMS
    {"subject": "DBMS", "topic": "SQL Joins"},
    {"subject": "DBMS", "topic": "Normalization (1NF, 2NF, 3NF)"},
    {"subject": "DBMS", "topic": "ER Model"},
    {"subject": "DBMS", "topic": "Transactions & ACID Properties"},
    {"subject": "DBMS", "topic": "Indexing & B-Trees"},
    # Operating Systems
    {"subject": "Operating Systems", "topic": "Deadlock"},
    {"subject": "Operating Systems", "topic": "Process Scheduling"},
    {"subject": "Operating Systems", "topic": "Memory Management & Paging"},
    {"subject": "Operating Systems", "topic": "File Systems"},
    {"subject": "Operating Systems", "topic": "Semaphores & Mutex"},
    # Data Structures & Algorithms
    {"subject": "Data Structures & Algorithms", "topic": "Binary Trees"},
    {"subject": "Data Structures & Algorithms", "topic": "Dynamic Programming"},
    {"subject": "Data Structures & Algorithms", "topic": "Graphs (BFS & DFS)"},
    {"subject": "Data Structures & Algorithms", "topic": "Recursion"},
    {"subject": "Data Structures & Algorithms", "topic": "Arrays & Strings"},
    # Java
    {"subject": "Java", "topic": "OOP Concepts (Inheritance, Polymorphism)"},
    {"subject": "Java", "topic": "Collections Framework"},
    {"subject": "Java", "topic": "Exception Handling"},
    {"subject": "Java", "topic": "Multithreading"},
    {"subject": "Java", "topic": "Java 8 Features (Streams, Lambdas)"},
    # Computer Networks
    {"subject": "Computer Networks", "topic": "OSI Model"},
    {"subject": "Computer Networks", "topic": "TCP/IP & UDP"},
    {"subject": "Computer Networks", "topic": "HTTP & HTTPS"},
    {"subject": "Computer Networks", "topic": "DNS & DHCP"},
    {"subject": "Computer Networks", "topic": "Routing Algorithms"},
]


def _gemini_generate(prompt: str, timeout_ms: int = 6000) -> str:
    """Generate a plain-text response from Gemini."""
    api_key = _api_key()
    if not api_key:
        raise GeminiServiceError(
            "Gemini API key not configured.", status_code=500
        )
    model = (os.getenv("GEMINI_MODEL") or "gemini-3.6-flash").strip()
    client = _get_client(api_key, timeout_ms)
    response = client.models.generate_content(
        model=model,
        contents=[types.Content(role="user", parts=[types.Part(text=prompt)])],
        config=types.GenerateContentConfig(
            system_instruction=(
                "You are an expert academic mentor. "
                "Provide clear, student-friendly revision summaries. "
                "Structure output with emoji sections: 📚 Topic — Full AI Summary, 🔑 Core Concepts, 💡 Worked Examples, and ⚠️ Common Mistakes."
            ),
            temperature=0.35,
        ),
    )
    text = (getattr(response, "text", None) or "").strip()
    if not text:
        raise GeminiServiceError("Empty Gemini response.", status_code=502)
    return text


def _generate_structured_summary(subject: str, topic: str, timeout_ms: int = 6000) -> str:
    """Ask Gemini for a structured quick revision summary."""
    prompt = (
        f"Generate a Quick Revision / Full AI Summary for the topic '{topic}' in subject '{subject}'.\n"
        "Format strictly as follows:\n\n"
        f"📚 {topic} — Full AI Summary\n\n"
        "🔑 Core Concepts\n"
        "• [3 to 5 clear, concise bullet points covering key definitions and core mechanisms]\n\n"
        "💡 Worked Examples\n"
        "• Example: [A clear worked code snippet, SQL query, or practical walkthrough]\n"
        "• Use Case: [Real-world engineering application]\n\n"
        "⚠️ Common Mistakes\n"
        "• [Common student misconceptions or pitfalls to avoid]"
    )
    return _gemini_generate(prompt, timeout_ms=timeout_ms)


def _generate_summary(subject: str, topic: str) -> str:
    """Backward-compatible wrapper to generate a summary."""
    return _generate_structured_summary(subject, topic)


# ---------------------------------------------------------------------------
# Helper: ensure the 30-topic bank is seeded
# ---------------------------------------------------------------------------
def _ensure_library_seeded():
    """Seed library_topics with LIBRARY_TOPICS_30 if not already done."""
    seed_library_topics(LIBRARY_TOPICS_30)


# ===========================================================================
# ── EXISTING ENDPOINTS ─────────────────────────────────────────────────────
# ===========================================================================

# GET /api/v1/revision/topics  — list all topics (or seed if empty)
@revision_bp.get("/revision/topics")
def list_topics():
    topics = get_all_revision_topics()
    count = get_revision_topic_count()

    # Auto-seed if the library is empty
    if count == 0:
        _seed_library()
        topics = get_all_revision_topics()
        count = get_revision_topic_count()

    return jsonify({"success": True, "data": topics, "total": count}), 200


# GET /api/v1/revision/topics/search?q=...
@revision_bp.get("/revision/topics/search")
def search_topics():
    q = (request.args.get("q") or "").strip()
    if not q:
        return jsonify({"success": True, "data": [], "total": 0}), 200
    results = search_revision_topics(q)
    return jsonify({"success": True, "data": results, "total": len(results)}), 200


# GET /api/v1/revision/topics/count
@revision_bp.get("/revision/topics/count")
def topic_count():
    count = get_revision_topic_count()
    return jsonify({"success": True, "total": count}), 200


# POST /api/v1/revision/topics/<id>/mark-revised
@revision_bp.post("/revision/topics/<int:topic_id>/mark-revised")
def mark_revised(topic_id):
    mark_topic_revised(topic_id)
    return jsonify({"success": True}), 200


# POST /api/v1/revision/refresh
# Old endpoint: generates fresh AI summaries and appends to revision_topics
@revision_bp.post("/revision/refresh")
def refresh_topics():
    import random
    candidates = [
        {"subject": "DBMS", "topic": "B-Tree vs B+ Tree Indexing"},
        {"subject": "DBMS", "topic": "Concurrency Control & 2PL"},
        {"subject": "Operating Systems", "topic": "Virtual Memory & Thrashing"},
        {"subject": "Operating Systems", "topic": "Monitors vs Semaphores"},
        {"subject": "Data Structures & Algorithms", "topic": "Trie Data Structure"},
        {"subject": "Data Structures & Algorithms", "topic": "Disjoint Set Union (DSU)"},
        {"subject": "Java", "topic": "Garbage Collection Algorithms"},
        {"subject": "Java", "topic": "JVM Memory Model (Heap, Stack, Metaspace)"},
        {"subject": "Computer Networks", "topic": "Subnetting & CIDR"},
        {"subject": "Computer Networks", "topic": "SSL/TLS Handshake"},
    ]
    chosen = random.sample(candidates, k=min(4, len(candidates)))
    saved = []
    for t in chosen:
        try:
            summary = _generate_summary(t["subject"], t["topic"])
            row = upsert_revision_topic(t["subject"], t["topic"], summary)
            if row:
                saved.append(row)
        except GeminiServiceError as e:
            logger.warning(
                "Skipping topic '%s' due to Gemini error: %s", t["topic"], e
            )

    all_topics = get_all_revision_topics()
    return jsonify({
        "success": True,
        "added": len(saved),
        "data": all_topics,
        "total": len(all_topics),
    }), 200


# ===========================================================================
# ── REVISION LIBRARY BANK & HISTORY ENDPOINTS ──────────────────────────────
# ===========================================================================

# ---------------------------------------------------------------------------
# GET /api/v1/revision/library
# Returns the CURRENT page of 10 topics from the 30-topic permanent bank.
# Seeds the bank on first call.
# ---------------------------------------------------------------------------
@revision_bp.get("/revision/library")
def get_library_page_endpoint():
    _ensure_library_seeded()
    offset = get_current_cycle_offset()
    topics, total = get_library_page(offset, limit=10)
    pages_total = max(1, (total + 9) // 10)
    page_num = (offset // 10) % pages_total
    return jsonify({
        "success": True,
        "data": topics,
        "shown": len(topics),
        "total": total,
        "offset": offset,
        "page": page_num + 1,
        "pages_total": pages_total,
    }), 200


# ---------------------------------------------------------------------------
# POST /api/v1/revision/library/refresh
# Advances the cycle by 10 and returns the NEXT batch of 10 topics.
# No deletions — no Gemini calls.
# ---------------------------------------------------------------------------
@revision_bp.post("/revision/library/refresh")
def refresh_library():
    _ensure_library_seeded()
    new_offset = advance_cycle_offset(step=10)
    topics, total = get_library_page(new_offset, limit=10)
    pages_total = max(1, (total + 9) // 10)
    page_num = (new_offset // 10) % pages_total
    return jsonify({
        "success": True,
        "data": topics,
        "shown": len(topics),
        "total": total,
        "offset": new_offset,
        "page": page_num + 1,
        "pages_total": pages_total,
    }), 200


# ---------------------------------------------------------------------------
# GET /api/v1/revision/library/subjects
# Returns the list of distinct subjects with their topic counts.
# ---------------------------------------------------------------------------
@revision_bp.get("/revision/library/subjects")
def list_library_subjects():
    _ensure_library_seeded()
    subjects = get_library_subjects()
    return jsonify({"success": True, "data": subjects}), 200


# ---------------------------------------------------------------------------
# GET /api/v1/revision/library/subjects/<subject_name>
# Returns all topics for a given subject.
# ---------------------------------------------------------------------------
@revision_bp.get("/revision/library/subjects/<path:subject_name>")
def list_topics_by_subject(subject_name: str):
    _ensure_library_seeded()
    topics = get_library_topics_by_subject(subject_name)
    return jsonify({"success": True, "data": topics, "total": len(topics)}), 200


# ---------------------------------------------------------------------------
# POST /api/v1/revision/library/<topic_id>/refresh-summary
# POST /api/v1/revision/topics/<topic_id>/refresh-summary
# Regenerates / updates ONLY the selected topic's summary without affecting others.
# ---------------------------------------------------------------------------
@revision_bp.post("/revision/library/<int:topic_id>/refresh-summary")
@revision_bp.post("/revision/topics/<int:topic_id>/refresh-summary")
def refresh_single_topic_summary(topic_id: int):
    _ensure_library_seeded()
    topic_item = get_library_topic_by_id(topic_id)
    if not topic_item:
        return jsonify({"success": False, "error": f"Topic #{topic_id} not found"}), 404

    subject = topic_item["subject"]
    topic_name = topic_item["topic"]

    # Try generating fresh summary with Gemini if configured
    new_summary = None
    try:
        new_summary = _generate_structured_summary(subject, topic_name)
    except Exception as e:
        logger.info(
            "Gemini refresh summary unavailable (%s); using curated full AI summary for '%s'.",
            e,
            topic_name,
        )

    # Fallback to curated structured summary from LIBRARY_TOPICS_30
    if not new_summary:
        for t in LIBRARY_TOPICS_30:
            if t["topic"].lower() == topic_name.lower() or t["subject"].lower() == subject.lower():
                if t["topic"].lower() == topic_name.lower():
                    new_summary = t["summary"]
                    break
        if not new_summary:
            new_summary = topic_item["summary"]

    # Update in database for this specific topic
    update_library_topic_summary(topic_id, new_summary)

    return jsonify({
        "success": True,
        "data": {
            "id": topic_id,
            "subject": subject,
            "topic": topic_name,
            "summary": new_summary,
        },
        "message": f"Summary for '{topic_name}' updated successfully.",
    }), 200


# ---------------------------------------------------------------------------
# POST /api/v1/revision/history/save
# Body: { "subject": "...", "topic": "...", "summary": "..." }
# Saves / updates the topic in revision_history permanently.
# ---------------------------------------------------------------------------
@revision_bp.post("/revision/history/save")
def save_history():
    body = request.get_json(silent=True) or {}
    subject = (body.get("subject") or "").strip()
    topic = (body.get("topic") or "").strip()
    summary = (body.get("summary") or "").strip()
    if not subject or not topic:
        return jsonify({"success": False, "error": "subject and topic are required"}), 400
    save_to_revision_history(subject, topic, summary)
    return jsonify({"success": True}), 200


# ---------------------------------------------------------------------------
# GET /api/v1/revision/history
# Returns all topics the user has studied, ordered by most-recently revised.
# ---------------------------------------------------------------------------
@revision_bp.get("/revision/history")
def get_history():
    history = get_revision_history()
    return jsonify({
        "success": True,
        "data": history,
        "total": len(history),
    }), 200


# ---------------------------------------------------------------------------
# Helper: seed the old revision_topics table with 25 predefined topics + AI summaries
# (kept for backward-compatibility with the old /revision/topics endpoint)
# ---------------------------------------------------------------------------
def _seed_library():
    """Seed the revision library with the initial 25 topics."""
    for t in SEED_TOPICS:
        try:
            summary = _generate_summary(t["subject"], t["topic"])
        except Exception as e:
            logger.warning(
                "Could not generate summary for '%s': %s", t["topic"], e
            )
            summary = (
                f"{t['topic']} is an important concept in {t['subject']}. "
                "Study the core definitions, examples, and common pitfalls."
            )
        try:
            upsert_revision_topic(t["subject"], t["topic"], summary)
        except Exception as e:
            logger.error("Failed to seed topic '%s': %s", t["topic"], e)
