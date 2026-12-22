import logging

from flask import Blueprint, jsonify, request

from database import (
    initialize_database,
    create_conversation,
    get_all_conversations,
    get_conversation,
    get_conversation_messages,
    add_message,
    update_conversation_title,
    delete_conversation,
    toggle_pin_conversation,
    search_conversations,
)
from models.chat import append_message, load_history
from services.gemini_service import GeminiServiceError, generate_ai_response

logger = logging.getLogger(__name__)

mentor_bp = Blueprint("mentor", __name__)

FRIENDLY_ERROR = "Sorry, I couldn't process your request right now. Please try again."

# Ensure the SQLite DB is ready when this module loads
initialize_database()


# ---------------------------------------------------------------------------
# Legacy flat-JSON history endpoint (kept for backward compatibility)
# ---------------------------------------------------------------------------

@mentor_bp.get("/mentor/history")
def mentor_history():
    return jsonify({"success": True, "data": load_history()}), 200


# ---------------------------------------------------------------------------
# Conversations list & creation
# ---------------------------------------------------------------------------

@mentor_bp.get("/mentor/conversations")
def list_conversations():
    """Return all conversations ordered by pinned DESC, updated_at DESC."""
    convs = get_all_conversations()
    return jsonify({"success": True, "data": convs}), 200


@mentor_bp.post("/mentor/conversations")
def new_conversation():
    """Create a new conversation and return its id."""
    payload = request.get_json(silent=True) or {}
    title = payload.get("title") or "New Chat"
    conv_id = create_conversation(title=title)
    conv = get_conversation(conv_id)
    return jsonify({"success": True, "data": conv}), 201


# ---------------------------------------------------------------------------
# Single-conversation operations
# ---------------------------------------------------------------------------

@mentor_bp.get("/mentor/conversations/<conv_id>/messages")
def conversation_messages(conv_id):
    """Return all messages for a conversation."""
    conv = get_conversation(conv_id)
    if not conv:
        return jsonify({"success": False, "error": "Conversation not found"}), 404
    messages = get_conversation_messages(conv_id)
    return jsonify({"success": True, "data": messages}), 200


@mentor_bp.put("/mentor/conversations/<conv_id>/rename")
def rename_conversation(conv_id):
    """Rename a conversation."""
    payload = request.get_json(silent=True) or {}
    title = (payload.get("title") or "").strip()
    if not title:
        return jsonify({"success": False, "error": "Title is required"}), 400
    conv = get_conversation(conv_id)
    if not conv:
        return jsonify({"success": False, "error": "Conversation not found"}), 404
    update_conversation_title(conv_id, title)
    return jsonify({"success": True}), 200


@mentor_bp.delete("/mentor/conversations/<conv_id>")
def delete_conv(conv_id):
    """Delete a conversation and all its messages."""
    conv = get_conversation(conv_id)
    if not conv:
        return jsonify({"success": False, "error": "Conversation not found"}), 404
    delete_conversation(conv_id)
    return jsonify({"success": True}), 200


@mentor_bp.post("/mentor/conversations/<conv_id>/pin")
def pin_conversation(conv_id):
    """Toggle pin/unpin for a conversation."""
    conv = get_conversation(conv_id)
    if not conv:
        return jsonify({"success": False, "error": "Conversation not found"}), 404
    new_pinned = toggle_pin_conversation(conv_id)
    return jsonify({"success": True, "pinned": new_pinned}), 200


# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------

@mentor_bp.get("/mentor/conversations/search")
def search_convs():
    """Search conversation titles."""
    q = (request.args.get("q") or "").strip()
    if not q:
        return jsonify({"success": True, "data": []}), 200
    results = search_conversations(q)
    return jsonify({"success": True, "data": results}), 200


# ---------------------------------------------------------------------------
# Chat endpoint (now conversation-aware)
# ---------------------------------------------------------------------------

@mentor_bp.post("/mentor/chat")
def mentor_chat():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({
            "success": False,
            "reply": FRIENDLY_ERROR,
            "error": "Request body must be JSON.",
        }), 400

    message = payload.get("message")
    if not isinstance(message, str) or not message.strip():
        return jsonify({
            "success": False,
            "reply": FRIENDLY_ERROR,
            "error": "Message is required.",
        }), 400

    message = message.strip()

    # Resolve conversation — create one if not provided
    conv_id = payload.get("conversation_id")
    if conv_id:
        conv = get_conversation(conv_id)
        if not conv:
            # Stale id from client; create a fresh conversation
            conv_id = create_conversation(title=message[:60])
    else:
        # No conversation id — create a new one named after the first message
        conv_id = create_conversation(title=message[:60])

    # Build chat history from DB for Gemini context
    db_messages = get_conversation_messages(conv_id)

    # Also accept an explicit history override from the client
    incoming_history = payload.get("chat_history")
    if isinstance(incoming_history, list) and incoming_history:
        chat_history = incoming_history
    else:
        chat_history = db_messages

    attachments = payload.get("attachments") or payload.get("images") or []
    if not isinstance(attachments, list):
        return jsonify({
            "success": False,
            "reply": FRIENDLY_ERROR,
            "error": "Attachments must be a list.",
        }), 400

    # Auto-title: if this is the first message, use it as the conversation title
    if len(db_messages) == 0:
        first_attachment = attachments[0] if attachments and isinstance(attachments[0], dict) else {}
        title_text = message[:60] if message else ("Attachment: " + first_attachment.get("name", "Image"))[:60]
        update_conversation_title(conv_id, title_text)

    # Persist the prompt before contacting Gemini so it is never lost if Gemini is
    # temporarily unavailable.  Returning the conversation id below lets the UI
    # retry in the same conversation instead of accidentally creating a new one.
    user_record = add_message(conv_id, "user", message)
    append_message("user", message)

    try:
        reply = generate_ai_response(
            message=message,
            chat_history=chat_history,
            student_context=payload.get("student_context"),
            attachments=attachments,
        )
    except GeminiServiceError as exc:
        logger.error("Mentor chat failed: %s", exc.log_message)
        return jsonify({
            "success": False,
            "reply": exc.public_message,
            "error": "Unable to generate AI response",
            "conversation_id": conv_id,
        }), exc.status_code
    except Exception:
        logger.exception("Unexpected mentor chat failure")
        return jsonify({
            "success": False,
            "reply": FRIENDLY_ERROR,
            "error": "Unable to generate AI response",
            "conversation_id": conv_id,
        }), 500

    ai_record = add_message(conv_id, "ai", reply)
    append_message("ai", reply)

    return jsonify({
        "success": True,
        "reply": reply,
        "conversation_id": conv_id,
        "timestamp": ai_record.get("timestamp") or user_record.get("timestamp"),
    }), 200
