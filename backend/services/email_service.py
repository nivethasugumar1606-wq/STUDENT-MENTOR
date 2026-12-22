"""
Email service - sends transactional emails via Brevo SMTP.
"""
import logging
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

logger = logging.getLogger(__name__)

SMTP_HOST = "smtp-relay.brevo.com"
SMTP_PORT = 587


def _smtp_login():
    return (os.getenv("BREVO_SMTP_LOGIN") or "").strip()


def _smtp_password():
    return (os.getenv("BREVO_SMTP_PASSWORD") or "").strip()


def _from_email():
    return (os.getenv("BREVO_FROM_EMAIL") or "SIET-LMS <portalproject9@gmail.com>").strip()


def is_configured():
    return bool(_smtp_login() and _smtp_password())


def send_email(to_email, subject, html_body, text_body=None):
    login = _smtp_login()
    password = _smtp_password()
    if not login or not password:
        logger.warning("[EMAIL-STUB] Brevo SMTP not configured. to=%s subject=%s", to_email, subject)
        return False

    from_field = _from_email()
    if "<" in from_field and ">" in from_field:
        from_name = from_field.split("<")[0].strip()
        from_addr = from_field.split("<")[1].split(">")[0].strip()
    else:
        from_name = "SIET-LMS"
        from_addr = from_field

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = from_name + " <" + from_addr + ">"
    msg["To"] = to_email

    if text_body:
        msg.attach(MIMEText(text_body, "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=20) as server:
            server.starttls()
            server.login(login, password)
            server.sendmail(from_addr, [to_email], msg.as_string())
        logger.info("Brevo SMTP OK -> %s", to_email)
        return True
    except Exception as e:
        logger.exception("Brevo SMTP send failed: %s", e)
        return False


def mentor_booking_email(mentor_name, student_name, student_email,
                         interview_type, slot_label, duration_minutes,
                         meeting_link, accept_url, decline_url):
    subject = "New Mock Interview Booked with " + student_name
    html = (
        "<div style=\"font-family:Segoe UI,Arial,sans-serif;max-width:560px;margin:0 auto;color:#2b2b2b;\">"
        "<h2 style=\"color:#00504a;\">Hello " + mentor_name + ",</h2>"
        "<p>A student has booked a mock interview with you.</p>"
        "<h3 style=\"color:#00504a;font-size:15px;\">Session Details</h3>"
        "<ul style=\"line-height:1.7;\">"
        "<li><strong>Student:</strong> " + student_name + "</li>"
        "<li><strong>Email:</strong> " + student_email + "</li>"
        "<li><strong>Type:</strong> " + interview_type + "</li>"
        "<li><strong>When:</strong> " + slot_label + "</li>"
        "<li><strong>Duration:</strong> " + str(duration_minutes) + " minutes</li>"
        "</ul>"
        "<h3 style=\"color:#00504a;font-size:15px;\">Meeting Link</h3>"
        "<p><a href=\"" + meeting_link + "\" style=\"color:#0f7a5e;\">" + meeting_link + "</a></p>"
        "<h3 style=\"color:#00504a;font-size:15px;\">Your Response</h3>"
        "<p>Please confirm whether you can attend this session:</p>"
        "<p style=\"margin:24px 0;\">"
        "<a href=\"" + accept_url + "\" style=\"background:#2563eb;color:#fff;padding:12px 28px;border-radius:6px;text-decoration:none;font-weight:600;margin-right:12px;display:inline-block;\">Accept</a>"
        "<a href=\"" + decline_url + "\" style=\"background:#2563eb;color:#fff;padding:12px 28px;border-radius:6px;text-decoration:none;font-weight:600;display:inline-block;\">Decline</a>"
        "</p>"
        "<p style=\"font-size:12px;color:#9aa1a9;margin-top:32px;\">Regards,<br>SIET-LMS Portal</p>"
        "</div>"
    )
    text = (
        "Hello " + mentor_name + ",\n\n" +
        student_name + " booked a mock interview with you.\n\n" +
        "When: " + slot_label + "\nDuration: " + str(duration_minutes) + " minutes\n" +
        "Meeting: " + meeting_link + "\n\n" +
        "Accept: " + accept_url + "\nDecline: " + decline_url + "\n\n" +
        "-- SIET-LMS Portal"
    )
    return subject, html, text


def student_booking_confirmed_email(student_name, mentor_name, mentor_company,
                                    interview_type, slot_label, duration_minutes,
                                    meeting_link):
    subject = "Booking Request Sent to " + mentor_name
    html = (
        "<div style=\"font-family:Segoe UI,Arial,sans-serif;max-width:560px;margin:0 auto;color:#2b2b2b;\">"
        "<h2 style=\"color:#00504a;\">Hi " + student_name + ",</h2>"
        "<p>Your booking request has been sent to <strong>" + mentor_name + "</strong> (" + mentor_company + ").</p>"
        "<h3 style=\"color:#00504a;font-size:15px;\">Session Details</h3>"
        "<ul style=\"line-height:1.7;\">"
        "<li><strong>Type:</strong> " + interview_type + "</li>"
        "<li><strong>When:</strong> " + slot_label + "</li>"
        "<li><strong>Duration:</strong> " + str(duration_minutes) + " minutes</li>"
        "</ul>"
        "<h3 style=\"color:#00504a;font-size:15px;\">Meeting Link</h3>"
        "<p><a href=\"" + meeting_link + "\" style=\"color:#0f7a5e;\">" + meeting_link + "</a></p>"
        "<p style=\"background:#fef3c7;border-left:4px solid #d97706;padding:12px 16px;border-radius:6px;font-size:14px;\">"
        "<strong>Status: Pending</strong><br>"
        + mentor_name + " will confirm whether they can attend. You will receive an email once they respond."
        "</p>"
        "<p style=\"font-size:12px;color:#9aa1a9;margin-top:32px;\">Regards,<br>SIET-LMS Portal</p>"
        "</div>"
    )
    text = (
        "Hi " + student_name + ",\n\n" +
        "Your booking request to " + mentor_name + " (" + mentor_company + ") has been sent.\n" +
        "When: " + slot_label + "\nDuration: " + str(duration_minutes) + " minutes\n" +
        "Status: Pending\n\n-- SIET-LMS Portal"
    )
    return subject, html, text


def student_response_email(student_name, mentor_name, slot_label, new_status):
    if new_status == "accepted":
        subject = mentor_name + " accepted your booking"
        status_html = "<span style=\"color:#16a34a;font-weight:700;\">ACCEPTED</span>"
        message = "Your session is confirmed. See you there!"
    else:
        subject = mentor_name + " declined your booking"
        status_html = "<span style=\"color:#dc2626;font-weight:700;\">DECLINED</span>"
        message = "You can book another slot or try a different mentor."
    html = (
        "<div style=\"font-family:Segoe UI,Arial,sans-serif;max-width:560px;margin:0 auto;color:#2b2b2b;\">"
        "<h2 style=\"color:#00504a;\">Hi " + student_name + ",</h2>"
        "<p><strong>" + mentor_name + "</strong> responded to your booking request.</p>"
        "<p style=\"background:#f9fafb;border-radius:8px;padding:16px 20px;font-size:15px;\">"
        "<strong>When:</strong> " + slot_label + "<br>"
        "<strong>Status:</strong> " + status_html +
        "</p>"
        "<p>" + message + "</p>"
        "<p style=\"font-size:12px;color:#9aa1a9;margin-top:32px;\">Regards,<br>SIET-LMS Portal</p>"
        "</div>"
    )
    text = (
        "Hi " + student_name + ",\n\n" + mentor_name + " responded: " + new_status.upper() + "\n" +
        "When: " + slot_label + "\n\n-- SIET-LMS Portal"
    )
    return subject, html, text
