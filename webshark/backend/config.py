from __future__ import annotations

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = BASE_DIR / "backend"
FRONTEND_DIR = BASE_DIR / "frontend"
SESSIONS_DIR = BACKEND_DIR / "sessions"
DATABASE_PATH = BACKEND_DIR / "webshark.db"
TSHARK_PATH = Path(r"C:\Program Files\Wireshark\tshark.exe")
VISIBLE_PACKET_LIMIT = 1000
CLIENT_BUFFER_LIMIT = 5000
SUMMARY_BROADCAST_INTERVAL = 25
PDF_PACKET_PREVIEW_LIMIT = 100
DEFAULT_SESSION_NAME = "Capture Session"
PROTOCOL_ORDER = ["TCP", "UDP", "DNS", "HTTP", "TLS", "ARP", "ICMP", "OTHER"]
MAX_SESSION_NAME_LENGTH = 80
MAX_CAPTURE_FILTER_LENGTH = 240
MAX_DISPLAY_FILTER_LENGTH = 120
MAX_IMPORT_FILE_SIZE = 5 * 1024 * 1024


def ensure_directories() -> None:
    SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
