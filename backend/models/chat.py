import json
from datetime import datetime
from pathlib import Path
from threading import Lock

_LOCK = Lock()
_STORE = Path(__file__).resolve().parent.parent / "data" / "chat_history.json"
MAX_STORED_MESSAGES = 200


def _now_timestamp():
    return datetime.now().strftime("%H:%M")


def _ensure_store():
    _STORE.parent.mkdir(parents=True, exist_ok=True)
    if not _STORE.exists():
        _STORE.write_text("[]", encoding="utf-8")


def load_history():
    with _LOCK:
        _ensure_store()
        try:
            data = json.loads(_STORE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return []
        if not isinstance(data, list):
            return []
        return data


def append_message(sender, message_text, timestamp=None):
    record = {
        "sender": sender,
        "messageText": message_text,
        "timestamp": timestamp or _now_timestamp(),
    }
    with _LOCK:
        _ensure_store()
        try:
            data = json.loads(_STORE.read_text(encoding="utf-8"))
            if not isinstance(data, list):
                data = []
        except (json.JSONDecodeError, OSError):
            data = []
        data.append(record)
        data = data[-MAX_STORED_MESSAGES:]
        _STORE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return record
