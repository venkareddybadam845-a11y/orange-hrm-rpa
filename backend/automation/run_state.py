"""Run state shared by the live bot, the demo bot and the API. Thread-safe enough for polling."""
import threading
import time
import uuid
from contextlib import contextmanager
from datetime import datetime

from logger import get_logger

STEPS = [
    ("open", "Open OrangeHRM"),
    ("login", "Login"),
    ("pim", "Navigate to PIM"),
    ("add", "Add employee"),
    ("verify", "Verify creation"),
    ("extract", "Extract employee list"),
    ("logout", "Logout"),
]


class AutomationError(Exception):
    """Expected, user-presentable automation failure."""


def now() -> str:
    return datetime.now().strftime("%H:%M:%S")


class Run:
    def __init__(self, mode: str, username: str, employee: dict):
        self.id = uuid.uuid4().hex[:8]
        self.mode = mode
        self.username = username  # password is never stored
        self.employee = employee
        self.status = "queued"  # queued | running | success | failed
        self.error = None
        self.verified = False
        self.employees = []
        self.logs = []
        self.files = {}
        self.screenshots = []
        self.started_at = time.time()
        self.finished_at = None
        self.steps = [{"key": k, "label": l, "status": "pending", "message": ""} for k, l in STEPS]
        self._lock = threading.Lock()
        self._log = get_logger()

    # ---- logging -------------------------------------------------
    def log(self, msg: str, level: str = "INFO") -> None:
        with self._lock:
            self.logs.append({"ts": now(), "level": level, "msg": msg})
        getattr(self._log, level.lower(), self._log.info)(f"[{self.id}] {msg}")

    # ---- step helpers --------------------------------------------
    def _set(self, key: str, status: str, message: str = "") -> None:
        with self._lock:
            for s in self.steps:
                if s["key"] == key:
                    s["status"], s["message"] = status, message

    @contextmanager
    def step(self, key: str, start_msg: str):
        """Mark a step running, log it, and mark done/failed automatically."""
        self._set(key, "running", start_msg)
        self.log(start_msg)
        try:
            yield lambda m: self._set(key, "running", m)
        except Exception as exc:  # noqa: BLE001 - re-raised below
            msg = str(exc) or exc.__class__.__name__
            self._set(key, "failed", msg)
            self.log(f"{key}: FAILED - {msg}", "ERROR")
            raise
        else:
            with self._lock:
                msg = next(s["message"] for s in self.steps if s["key"] == key)
            self._set(key, "done", msg)
            self.log(f"{key}: done - {msg}")

    def finish(self, ok: bool, error: str | None = None) -> None:
        self.status = "success" if ok else "failed"
        self.error = error
        self.finished_at = time.time()
        self.log("Automation completed successfully" if ok else f"Automation failed: {error}", "INFO" if ok else "ERROR")

    # ---- serialisation -------------------------------------------
    def to_dict(self, include_logs: bool = True) -> dict:
        with self._lock:
            d = {
                "id": self.id, "mode": self.mode, "status": self.status, "error": self.error,
                "username": self.username, "employee": self.employee, "verified": self.verified,
                "employees": self.employees, "steps": [dict(s) for s in self.steps],
                "files": self.files, "screenshots": self.screenshots,
                "started_at": self.started_at, "finished_at": self.finished_at,
            }
            if include_logs:
                d["logs"] = list(self.logs)
        return d
