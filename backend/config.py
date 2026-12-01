"""Central configuration. Values come from environment variables / .env (never hardcoded)."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR.parent / "frontend"
LOG_DIR = BASE_DIR / "logs"
EXPORT_DIR = BASE_DIR / "exports"
SHOT_DIR = BASE_DIR / "screenshots"


def _load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip())


_load_dotenv(BASE_DIR / ".env")
_load_dotenv(BASE_DIR / ".env.example")  # fallback so the demo works out of the box

ORANGEHRM_URL = os.getenv("ORANGEHRM_URL", "https://opensource-demo.orangehrmlive.com").rstrip("/")
DEFAULT_USERNAME = os.getenv("DEFAULT_USERNAME", "")
DEFAULT_PASSWORD = os.getenv("DEFAULT_PASSWORD", "")
IS_RENDER = os.getenv("RENDER", "").lower() == "true"
FORCE_HEADLESS = IS_RENDER or (os.name != "nt" and not os.getenv("DISPLAY"))
HEADLESS = True if FORCE_HEADLESS else os.getenv("HEADLESS", "true").lower() == "true"
TIMEOUT_MS = int(os.getenv("TIMEOUT_MS", "20000"))
MAX_EXTRACT_ROWS = int(os.getenv("MAX_EXTRACT_ROWS", "50"))
CHROME_PATH = os.getenv("CHROME_PATH") or None
PORT = int(os.getenv("PORT", "5000"))

for _d in (LOG_DIR, EXPORT_DIR, SHOT_DIR):
    _d.mkdir(parents=True, exist_ok=True)
