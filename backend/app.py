import gzip
import logging
import os
import threading

from flask import Flask, jsonify, request, send_from_directory, Response
from flask_cors import CORS
from dotenv import load_dotenv

from routes.mentor import mentor_bp
from routes.revision_library import revision_bp
from routes.interview import interview_bp
from routes.news import news_bp
from routes.bookings import bookings_bp
from services.gemini_service import is_configured, prewarm_interview_questions

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))
load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)

app = Flask(__name__)
@app.route('/debug-routes')
def debug_routes():
    routes = []
    for rule in app.url_map.iter_rules():
        routes.append(str(rule))
    return "<br>".join(routes)


# Serve the HTML file directly from Flask to avoid CORS issues


FRONTEND_DIR = os.getenv(
    "FRONTEND_DIR",
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)

_HTML_CACHE_LOCK = threading.RLock()
_HTML_CACHE = {"key": None, "raw": None, "gzip": None}


def _load_html_cached(path):
    st = os.stat(path)
    key = (path, st.st_mtime_ns, st.st_size)
    with _HTML_CACHE_LOCK:
        if _HTML_CACHE["key"] == key and _HTML_CACHE["raw"] is not None:
            return _HTML_CACHE["raw"], _HTML_CACHE["gzip"]
        with open(path, 'rb') as f:
            raw_bytes = f.read()
        gz_bytes = gzip.compress(raw_bytes, compresslevel=5)
        _HTML_CACHE["key"] = key
        _HTML_CACHE["raw"] = raw_bytes
        _HTML_CACHE["gzip"] = gz_bytes
        return raw_bytes, gz_bytes


@app.route('/favicon.ico')
def favicon():
    return Response(status=204)


@app.route('/')
@app.route('/siet_lms.html')
def serve_html():
    try:
        candidate_dirs = [
            FRONTEND_DIR,
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            os.path.dirname(os.path.abspath(__file__)),
            r"C:\Projects\StudentMentorProject"
        ]
        for d in candidate_dirs:
            candidate_path = os.path.join(d, 'siet_lms.html')
            if os.path.exists(candidate_path):
                raw_bytes, gz_bytes = _load_html_cached(candidate_path)
                accept_enc = request.headers.get('Accept-Encoding', '')
                if 'gzip' in accept_enc:
                    resp = Response(gz_bytes, mimetype='text/html')
                    resp.headers['Content-Encoding'] = 'gzip'
                    resp.headers['Vary'] = 'Accept-Encoding'
                else:
                    resp = Response(raw_bytes, mimetype='text/html')
                resp.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
                resp.headers['Pragma'] = 'no-cache'
                resp.headers['Expires'] = '0'
                return resp
        return f"Error: siet_lms.html not found in candidate paths: {candidate_dirs}", 404
    except Exception as e:
        return f"Error loading page: {e}", 500


# ---- InternHub (merged project B) static frontend, shown inside the main page ----
INTERNHUB_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "internhub")

@app.route('/internhub/')
@app.route('/internhub/<path:filename>')
def serve_internhub(filename='index.html'):
    if filename.startswith('_') or '/_' in filename:
        return "Not found", 404
    return send_from_directory(INTERNHUB_DIR, filename)


# flask_cors handles CORS headers AND OPTIONS preflight requests for every
# route registered below — no extra before_request hook is needed on top of
# this (a duplicate hand-written one used to live here, but it referenced
# `request` without importing it, which crashed EVERY request to this server
# with a 500 error, not just preflight ones).
CORS(
    app,
    resources={r"/*": {"origins": "*"}},
    methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "Accept"],
    expose_headers=["Content-Type"],
    supports_credentials=False,
    max_age=3600
)
# CORS preflight handler - THIS IS CRITICAL
# CORS preflight handler - MUST BE DEFINED BEFORE OTHER ROUTES
@app.before_request
def handle_preflight():
    if request.method == "OPTIONS":
        response = app.make_default_options_response()
        return response

# Add CORS headers to EVERY response (including errors)
@app.after_request
def add_cors_headers(response):
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, PUT, DELETE, OPTIONS'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization, Accept'
    response.headers['Access-Control-Max-Age'] = '3600'
    return response
app.register_blueprint(mentor_bp, url_prefix="/api/v1")
app.register_blueprint(revision_bp, url_prefix="/api/v1")
app.register_blueprint(interview_bp, url_prefix="/api/v1")
app.register_blueprint(news_bp, url_prefix="/api/v1")
app.register_blueprint(bookings_bp, url_prefix="/api/v1")
# Manual registration to ensure final-feedback route exists

from routes.interview import final_feedback, hr_evaluate
app.add_url_rule(
    '/api/v1/interview/final-feedback',
    'final_feedback_manual',
    final_feedback,
    methods=['POST', 'OPTIONS']
)
app.add_url_rule(
    '/api/v1/interview/hr-evaluate',
    'hr_evaluate_manual',
    hr_evaluate,
    methods=['POST', 'OPTIONS']
)

STUDENT_PROFILE = {
    "name": "Netra",
    "skills": ["Java", "Data Structures", "SQL", "Git", "Full Stack", "Python", "OOP"],
}


@app.get("/api/v1/health")
def health():
    return jsonify({
        "success": True,
        "message": "Backend is running",
        "gemini_configured": is_configured(),
    }), 200


@app.get("/api/v1/auth/profile")
def auth_profile():
    return jsonify({"success": True, "data": STUDENT_PROFILE}), 200


@app.get("/api/v1/internships")
def internships():
    # Empty list keeps the frontend's built-in internship catalog.
    return jsonify({"success": True, "data": []}), 200


MENTORS_CATALOG = [
    {
        "id": "mentor_001",
        "name": "Nivetha Sugumar",
        "company": "Amazon",
        "role": "SDE-2",
        "expertise": ["DSA", "System Design"],
        "rating": 4.9,
        "interviews_completed": 89,
        "next_available": "Tomorrow 5:00 PM",
        "initials": "NS",
        "email": "nivethasugumar1606@gmail.com",
        "weeklySchedule": {
            "tue": ["17:00", "17:30", "18:00"],
            "wed": ["17:00", "17:30", "18:00"],
            "sat": ["10:00", "11:00", "14:00", "15:00"],
            "sun": ["10:00", "11:00"]
        }
    },
    {
        "id": "mentor_002",
        "name": "Netra V",
        "company": "Google",
        "role": "SWE",
        "expertise": ["Python", "ML", "Algorithms"],
        "rating": 5.0,
        "interviews_completed": 65,
        "next_available": "Today 4:00 PM",
        "initials": "NV",
        "email": "netrav3283@gmail.com",
        "weeklySchedule": {
            "mon": ["16:00", "16:30", "17:00", "17:30"],
            "wed": ["16:00", "16:30", "17:00"],
            "fri": ["16:00", "17:00", "18:00"]
        }
    },
    {
        "id": "mentor_004",
        "name": "Nethra P",
        "company": "Zoho",
        "role": "Senior Developer",
        "expertise": ["Java", "Backend", "HR"],
        "rating": 4.9,
        "interviews_completed": 45,
        "next_available": "Tomorrow 3:00 PM",
        "initials": "NP",
        "email": "nethrap603@gmail.com",
        "weeklySchedule": {
            "tue": ["15:00", "15:30", "16:00", "16:30"],
            "thu": ["15:00", "15:30", "16:00", "16:30"],
            "sat": ["11:00", "11:30", "12:00"]
        }
    }
]


@app.get("/api/v1/mentors")
def mentors_endpoint():
    return jsonify(MENTORS_CATALOG), 200


if __name__ == "__main__":
    if not is_configured():
        logger.warning("GEMINI_API_KEY is not set. Add it to backend/.env")
    else:
        prewarm_interview_questions()
    port = int(os.getenv("PORT", 5000))
    threads = int(os.getenv("SERVER_THREADS", 64))
    try:
        from waitress import serve
        logger.info(
            "Starting Waitress production server on http://0.0.0.0:%d (threads=%d, connection_limit=1000)",
            port, threads
        )
        serve(
            app,
            host="0.0.0.0",
            port=port,
            threads=threads,
            connection_limit=1000,
            backlog=2048,
            channel_timeout=60,
        )
    except ImportError:
        logger.warning("waitress not installed; falling back to Flask dev server")
        logger.info(f"Starting server on http://127.0.0.1:{port}")
        app.run(host="0.0.0.0", port=port, debug=False, threaded=True)
