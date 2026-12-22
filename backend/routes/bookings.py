"""
Bookings routes — Block D (Accept/Decline + optional mentor note)
"""
import logging
import os
import secrets
import uuid

from flask import Blueprint, jsonify, request, render_template_string

from database import (
    initialize_database,
    create_booking,
    get_booking_by_id,
    get_booking_by_token,
    update_booking_status,
    get_bookings_for_student,
    _get_db_cursor,
    _LOCK,
)
from services.email_service import (
    send_email,
    mentor_booking_email,
    student_booking_confirmed_email,
    student_response_email,
)

logger = logging.getLogger(__name__)

bookings_bp = Blueprint("bookings", __name__)

initialize_database()

BACKEND_BASE_URL = (os.getenv("BACKEND_BASE_URL") or "http://localhost:5000").rstrip("/")


def _ensure_mentor_note_column():
    with _LOCK:
        with _get_db_cursor() as cursor:
            try:
                cursor.execute("ALTER TABLE bookings ADD COLUMN mentor_note TEXT DEFAULT ''")
            except Exception:
                pass


try:
    _ensure_mentor_note_column()
except Exception:
    logger.exception("Could not add mentor_note column")


_FORM_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ title }}</title>
    <style>
        * { box-sizing: border-box; }
        body {
            font-family: 'Segoe UI', Arial, sans-serif;
            background: #f7f8fa;
            margin: 0; padding: 40px 16px;
            color: #2b2b2b;
            display: flex;
            align-items: center;
            justify-content: center;
            min-height: 100vh;
        }
        .card {
            max-width: 520px;
            width: 100%;
            margin: 0 auto;
            background: #fff;
            border-radius: 14px;
            padding: 36px 32px;
            text-align: center;
            box-shadow: 0 10px 40px rgba(0,0,0,0.08);
        }
        .icon { font-size: 52px; margin-bottom: 12px; }
        h1 { font-size: 24px; margin: 0 0 8px 0; color: {{ heading_color }}; }
        p.subtitle { font-size: 14px; color: #6b7280; line-height: 1.5; margin: 0 0 20px 0; }
        .details {
            background: #f9fafb;
            border-radius: 8px;
            padding: 16px 20px;
            text-align: left;
            margin: 18px 0;
            font-size: 13.5px;
            line-height: 1.5;
        }
        .details div { padding: 3px 0; }
        .details strong { display: inline-block; min-width: 110px; color: #374151; }
        .form-group { text-align: left; margin: 20px 0 10px 0; }
        label { display: block; font-size: 13px; font-weight: 600; color: #374151; margin-bottom: 6px; }
        textarea {
            width: 100%;
            min-height: 90px;
            padding: 12px 14px;
            border: 1px solid #d1d5db;
            border-radius: 8px;
            font-size: 14px;
            font-family: inherit;
            resize: vertical;
        }
        textarea:focus { outline: none; border-color: {{ btn_color }}; }
        .hint { font-size: 12px; color: #9ca3af; margin-top: 4px; }
        .actions { display: flex; gap: 12px; margin-top: 24px; justify-content: center; }
        .btn-submit {
            padding: 12px 28px;
            border-radius: 8px;
            font-size: 14px;
            font-weight: 700;
            cursor: pointer;
            border: none;
            background: {{ btn_color }};
            color: #fff;
            transition: opacity 0.15s;
        }
        .btn-submit:hover { opacity: 0.9; }
        .btn-skip {
            padding: 12px 20px;
            border-radius: 8px;
            font-size: 14px;
            font-weight: 600;
            cursor: pointer;
            border: 1px solid #d1d5db;
            background: #fff;
            color: #6b7280;
            text-decoration: none;
            display: inline-flex;
            align-items: center;
        }
        .btn-skip:hover { background: #f3f4f6; }
    </style>
</head>
<body>
    <div class="card">
        <div class="icon">{{ icon }}</div>
        <h1>{{ title }}</h1>
        <p class="subtitle">{{ subtitle }}</p>

        <div class="details">
            <div><strong>Student:</strong> {{ booking.student_name }}</div>
            <div><strong>Email:</strong> {{ booking.student_email }}</div>
            <div><strong>When:</strong> {{ booking.slot_label }}</div>
            <div><strong>Interview:</strong> {{ booking.interview_type }}</div>
        </div>

        <form method="POST" action="/api/v1/bookings/respond">
            <input type="hidden" name="token" value="{{ token }}">
            <input type="hidden" name="action" value="{{ action }}">
            
            <div class="form-group">
                <label for="mentor_note">Note for student (optional):</label>
                <textarea id="mentor_note" name="mentor_note" placeholder="{{ placeholder }}"></textarea>
                <div class="hint">{{ hint }}</div>
            </div>

            <div class="actions">
                <button type="submit" class="btn-submit">{{ confirm_label }}</button>
                <a href="/api/v1/bookings/respond?token={{ token }}&action={{ action }}&skip=1" class="btn-skip">Skip Note</a>
            </div>
        </form>
    </div>
</body>
</html>
"""

_CONFIRM_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>{{ title }}</title>
    <style>
        body { font-family: 'Segoe UI', Arial, sans-serif; background: #f7f8fa;
               margin: 0; padding: 40px 16px; color: #2b2b2b; }
        .card { max-width: 520px; margin: 0 auto; background: #fff;
                border-radius: 14px; padding: 40px 36px; text-align: center;
                box-shadow: 0 10px 40px rgba(0,0,0,0.08); }
        .icon { font-size: 60px; margin-bottom: 12px; }
        h1 { font-size: 24px; margin: 0 0 8px 0; color: {{ heading_color }}; }
        p { font-size: 14px; color: #6b7280; line-height: 1.6; margin: 8px 0; }
        .note-display { background: #f0fdf4; border-left: 4px solid #16a34a;
                        border-radius: 8px; padding: 14px 18px; margin: 20px 0;
                        text-align: left; font-size: 14px; font-style: italic; }
        .note-display.empty { background: #f9fafb; border-left-color: #9aa1a9;
                              color: #6b7280; }
        .details { background: #f9fafb; border-radius: 8px; padding: 16px 20px;
                   text-align: left; margin: 20px 0; font-size: 14px; }
        .details div { padding: 4px 0; }
        .details strong { display: inline-block; min-width: 110px; }
        .brand { font-size: 12px; color: #9aa1a9; margin-top: 32px; }
    </style>
</head>
<body>
    <div class="card">
        <div class="icon">{{ icon }}</div>
        <h1>{{ title }}</h1>
        <p>{{ message }}</p>
        {% if note %}
        <div class="note-display">&ldquo;{{ note }}&rdquo;</div>
        {% else %}
        <div class="note-display empty">No note was added.</div>
        {% endif %}
        <div class="details">
            <div><strong>Student:</strong> {{ booking.student_name }}</div>
            <div><strong>When:</strong> {{ booking.slot_label }}</div>
            <div><strong>Status:</strong> {{ status_display }}</div>
        </div>
        <div class="brand">SIET-LMS Portal</div>
    </div>
</body>
</html>
"""


def _render_form(title, subtitle, icon, heading_color, btn_color, token, action,
                 confirm_label, placeholder, hint, booking):
    return render_template_string(
        _FORM_TEMPLATE,
        title=title, subtitle=subtitle, icon=icon,
        heading_color=heading_color, btn_color=btn_color,
        token=token, action=action, confirm_label=confirm_label,
        placeholder=placeholder, hint=hint, booking=booking,
    )


def _render_confirm(title, message, icon, heading_color, note, booking, status_display):
    return render_template_string(
        _CONFIRM_TEMPLATE,
        title=title, message=message, icon=icon,
        heading_color=heading_color, note=note, booking=booking,
        status_display=status_display,
    )


@bookings_bp.post("/bookings")
def create_new_booking():
    payload = request.get_json(silent=True) or {}
    required = [
        "mentor_id", "mentor_name", "mentor_email",
        "student_name", "student_email",
        "interview_type", "slot_date", "slot_time", "slot_label",
    ]
    missing = [f for f in required if not payload.get(f)]
    if missing:
        return jsonify({
            "success": False,
            "message": "Missing required fields: " + ", ".join(missing),
        }), 400

    booking_id = "booking_" + uuid.uuid4().hex[:12]
    token = secrets.token_urlsafe(32)

    try:
        row = create_booking(
            booking_id=booking_id,
            token=token,
            mentor_id=payload["mentor_id"],
            mentor_name=payload["mentor_name"],
            mentor_email=payload["mentor_email"],
            student_name=payload["student_name"],
            student_email=payload["student_email"],
            interview_type=payload["interview_type"],
            slot_date=payload["slot_date"],
            slot_time=payload["slot_time"],
            slot_label=payload["slot_label"],
            duration_minutes=int(payload.get("duration_minutes") or 45),
            meeting_link=payload.get("meeting_link") or "",
        )
    except Exception:
        logger.exception("Failed to create booking")
        return jsonify({
            "success": False,
            "message": "Could not create the booking right now. Please try again.",
        }), 500

    accept_url = BACKEND_BASE_URL + "/api/v1/bookings/respond?token=" + token + "&action=accept"
    decline_url = BACKEND_BASE_URL + "/api/v1/bookings/respond?token=" + token + "&action=decline"

    try:
        m_subject, m_html, m_text = mentor_booking_email(
            mentor_name=payload["mentor_name"],
            student_name=payload["student_name"],
            student_email=payload["student_email"],
            interview_type=payload["interview_type"],
            slot_label=payload["slot_label"],
            duration_minutes=int(payload.get("duration_minutes") or 45),
            meeting_link=payload.get("meeting_link") or "",
            accept_url=accept_url,
            decline_url=decline_url,
        )
        send_email(payload["mentor_email"], m_subject, m_html, m_text)

        s_subject, s_html, s_text = student_booking_confirmed_email(
            student_name=payload["student_name"],
            mentor_name=payload["mentor_name"],
            mentor_company=payload.get("mentor_company") or "",
            interview_type=payload["interview_type"],
            slot_label=payload["slot_label"],
            duration_minutes=int(payload.get("duration_minutes") or 45),
            meeting_link=payload.get("meeting_link") or "",
        )
        send_email(payload["student_email"], s_subject, s_html, s_text)
    except Exception:
        logger.exception("Booking created but emails failed to send")

    return jsonify({
        "success": True,
        "data": {
            "booking_id": booking_id,
            "token": token,
            "accept_url": accept_url,
            "decline_url": decline_url,
            "booking": row,
        }
    }), 201


@bookings_bp.get("/bookings/respond")
def show_response_form():
    token = (request.args.get("token") or "").strip()
    action = (request.args.get("action") or "").strip().lower()
    skip = (request.args.get("skip") or "").strip()

    if not token:
        return _render_confirm("Invalid link", "This link is missing its booking token.",
                               "!", "#92400e", "", None, ""), 400
    if action not in ("accept", "decline"):
        return _render_confirm("Invalid action", "The link must specify accept or decline.",
                               "!", "#92400e", "", None, ""), 400

    booking = get_booking_by_token(token)
    if not booking:
        return _render_confirm("Booking not found", "This link may have expired or been mistyped.",
                               "X", "#991b1b", "", None, ""), 404

    if booking["status"] in ("accepted", "declined"):
        note = (booking.get("mentor_note") or "").strip()
        return _render_confirm(
            "Already recorded",
            "This booking was already " + booking["status"] + ".",
            "i", "#1e40af", note, booking, booking["status"].upper()
        ), 200

    if skip == "1":
        return _handle_response(token, action, "")

    if action == "accept":
        return _render_form(
            title="Booking Accepted",
            subtitle="You can optionally add a note for the student.",
            icon="OK", heading_color="#166534", btn_color="#16a34a",
            token=token, action=action,
            confirm_label="Confirm Accept",
            placeholder="e.g. See you there, bring your resume and laptop.",
            hint="Leave blank if you don't want to send a message.",
            booking=booking,
        ), 200
    else:
        return _render_form(
            title="Booking Declined",
            subtitle="You can suggest an alternative time for the student.",
            icon="X", heading_color="#991b1b", btn_color="#dc2626",
            token=token, action=action,
            confirm_label="Confirm Decline",
            placeholder="e.g. Can we do Monday 3 PM or Tuesday 5 PM instead?",
            hint="Optional — helps the student rebook.",
            booking=booking,
        ), 200


@bookings_bp.post("/bookings/respond")
def submit_response_form():
    token = (request.form.get("token") or "").strip()
    action = (request.form.get("action") or "").strip().lower()
    mentor_note = (request.form.get("mentor_note") or "").strip()

    if not token or action not in ("accept", "decline"):
        return _render_confirm("Invalid submission", "Missing token or action.",
                               "!", "#92400e", "", None, ""), 400

    return _handle_response(token, action, mentor_note)


def _handle_response(token, action, mentor_note):
    booking = get_booking_by_token(token)
    if not booking:
        return _render_confirm("Booking not found",
                               "This link may have expired or been mistyped.",
                               "X", "#991b1b", "", None, ""), 404

    new_status = "accepted" if action == "accept" else "declined"

    if booking["status"] in ("accepted", "declined"):
        return _render_confirm(
            "Already recorded",
            "This booking was already " + booking["status"] + ".",
            "i", "#1e40af", booking.get("mentor_note") or "",
            booking, booking["status"].upper()
        ), 200

    updated = update_booking_status(token, new_status)
    if not updated:
        return _render_confirm("Could not update",
                               "Something went wrong saving your response.",
                               "X", "#991b1b", "", booking, ""), 500

    if mentor_note:
        try:
            with _LOCK:
                with _get_db_cursor() as cursor:
                    cursor.execute(
                        "UPDATE bookings SET mentor_note = ? WHERE token = ?",
                        (mentor_note, token)
                    )
            updated["mentor_note"] = mentor_note
        except Exception:
            logger.exception("Failed to save mentor note")

    try:
        s_subject, s_html, s_text = student_response_email(
            student_name=updated["student_name"],
            mentor_name=updated["mentor_name"],
            slot_label=updated["slot_label"],
            new_status=new_status,
        )
        if mentor_note:
            safe_note = mentor_note.replace("<", "&lt;").replace(">", "&gt;")
            note_block = (
                '<div style="background:#f0fdf4;border-left:4px solid #16a34a;'
                'padding:14px 18px;border-radius:8px;margin:16px 0;font-size:14px;">'
                '<strong style="display:block;margin-bottom:6px;color:#166534;">'
                "Mentor's note:</strong>"
                '<em style="color:#2b2b2b;">"' + safe_note + '"</em>'
                '</div>'
            )
            s_html = s_html.replace("</div>", note_block + "</div>", 1)
            s_text = s_text + "\n\nMentor's note: " + mentor_note

        send_email(updated["student_email"], s_subject, s_html, s_text)
    except Exception:
        logger.exception("Booking response saved, but student notification email failed")

    if new_status == "accepted":
        return _render_confirm(
            "Booking Accepted",
            "The student has been notified that you've confirmed the session.",
            "OK", "#166534", mentor_note, updated, "ACCEPTED"
        ), 200
    else:
        return _render_confirm(
            "Booking Declined",
            "The student has been notified along with your suggestion.",
            "X", "#991b1b", mentor_note, updated, "DECLINED"
        ), 200


@bookings_bp.get("/bookings/status/<booking_id>")
def booking_status(booking_id):
    booking = get_booking_by_id(booking_id)
    if not booking:
        return jsonify({"success": False, "message": "Booking not found"}), 404
    return jsonify({"success": True, "data": booking}), 200


@bookings_bp.get("/bookings/student/<path:student_email>")
def student_bookings(student_email):
    rows = get_bookings_for_student(student_email)
    return jsonify({"success": True, "data": rows}), 200