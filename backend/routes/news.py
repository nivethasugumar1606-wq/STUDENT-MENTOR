import io
import logging
import threading
import time
import urllib.parse
import urllib.request

from flask import Blueprint, jsonify, request, Response

from services.news_service import news_service

logger = logging.getLogger(__name__)
news_bp = Blueprint("news", __name__)
_REFRESH_LOCK = threading.Lock()
_LAST_MANUAL_REFRESH = 0.0
_MANUAL_REFRESH_COOLDOWN_SEC = 30.0


def init_news_scheduler():
    """Initializes the background 10-minute scheduler for Tech News."""
    news_service.start_scheduler()


# Ensure scheduler begins as soon as blueprint is loaded
try:
    init_news_scheduler()
except Exception as err:
    logger.warning("Auto-init of TechNews scheduler failed: %s", err)


@news_bp.get("/news/tech")
def get_tech_news():
    """Returns the top 5 curated technology articles and 10-minute countdown timing metadata."""
    state = news_service.get_news_state()
    return jsonify(state), 200


@news_bp.route("/news/refresh", methods=["GET", "POST"])
def force_refresh_news():
    """Allows manual/admin refresh trigger of technology news (cooldown-protected for concurrency)."""
    global _LAST_MANUAL_REFRESH
    try:
        should_refresh = False
        now = time.monotonic()
        with _REFRESH_LOCK:
            if now - _LAST_MANUAL_REFRESH >= _MANUAL_REFRESH_COOLDOWN_SEC:
                _LAST_MANUAL_REFRESH = now
                should_refresh = True
        if should_refresh:
            news_service.refresh_news()
        state = news_service.get_news_state()
        return jsonify(state), 200
    except Exception as e:
        logger.error("Manual news refresh failed: %s", e)
        return jsonify({"success": False, "error": str(e)}), 500


@news_bp.get("/news/image-proxy")
def proxy_news_image():
    """CORS-safe image proxy so jsPDF in browser can embed news images without canvas taint."""
    image_url = (request.args.get("url") or "").strip()
    if not image_url:
        return jsonify({"error": "Missing url parameter"}), 400

    parsed = urllib.parse.urlparse(image_url)
    if parsed.scheme not in ("http", "https"):
        return jsonify({"error": "Invalid URL scheme"}), 400

    try:
        req = urllib.request.Request(
            image_url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8"
            }
        )
        with urllib.request.urlopen(req, timeout=8) as response:
            content_type = response.headers.get("Content-Type") or "image/jpeg"
            data = response.read()

            # Only return image types
            if not content_type.startswith("image/"):
                content_type = "image/jpeg"

            res = Response(data, mimetype=content_type)
            res.headers["Access-Control-Allow-Origin"] = "*"
            res.headers["Cache-Control"] = "public, max-age=86400"
            return res
    except Exception as e:
        logger.debug("Failed to proxy image '%s': %s", image_url, e)
        return jsonify({"error": "Unable to fetch image", "details": str(e)}), 404