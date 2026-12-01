"""Flask API + static hosting for the dashboard.

Run:  python app.py   ->  http://localhost:5000
"""
import re
import threading

from flask import Flask, abort, jsonify, request, send_from_directory

import config
from automation import demo_bot, orangehrm_bot
from automation.run_state import Run
from logger import get_logger

app = Flask(__name__, static_folder=str(config.FRONTEND_DIR), static_url_path="")
log = get_logger()
RUNS: dict[str, Run] = {}
ID_RE = re.compile(r"^[A-Za-z0-9]{1,10}$")  # OrangeHRM limits Employee Id to 10 chars
NAME_RE = re.compile(r"^[A-Za-z][A-Za-z .'-]{0,29}$")


@app.after_request
def cors(resp):  # lets the frontend be hosted separately (set API_BASE in frontend/js/config.js)
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
    resp.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return resp


def validate(payload: dict):
    errors = {}
    username = (payload.get("username") or "").strip()
    password = payload.get("password") or ""
    first = (payload.get("first_name") or "").strip()
    last = (payload.get("last_name") or "").strip()
    emp_id = (payload.get("employee_id") or "").strip()
    if not username: errors["username"] = "Username is required"
    if not password: errors["password"] = "Password is required"
    if not NAME_RE.match(first): errors["first_name"] = "Enter a valid first name (letters only, max 30)"
    if not NAME_RE.match(last): errors["last_name"] = "Enter a valid last name (letters only, max 30)"
    if not ID_RE.match(emp_id): errors["employee_id"] = "1-10 letters/digits (OrangeHRM limit)"
    return errors, {"username": username, "password": password}, \
        {"first_name": first, "last_name": last, "employee_id": emp_id}


@app.get("/")
def index():
    return send_from_directory(config.FRONTEND_DIR, "index.html")


@app.get("/api/health")
def health():
    return jsonify({"status": "ok", "render": config.IS_RENDER})


@app.get("/api/config")
def get_config():
    return jsonify({
        "default_username": config.DEFAULT_USERNAME,
        "default_password": config.DEFAULT_PASSWORD,
        "target_url": config.ORANGEHRM_URL,
        "headless": config.HEADLESS,
        "force_headless": config.FORCE_HEADLESS,
    })


@app.post("/api/run")
def start_run():
    payload = request.get_json(silent=True) or {}
    errors, creds, emp = validate(payload)
    if errors:
        return jsonify({"error": "Validation failed", "fields": errors}), 400
    mode = "demo" if payload.get("mode") == "demo" else "live"
    headless = True if config.FORCE_HEADLESS else bool(payload.get("headless", config.HEADLESS))
    run = Run(mode, creds["username"], emp)
    RUNS[run.id] = run
    bot = demo_bot if mode == "demo" else orangehrm_bot

    def worker():
        run.status = "running"
        run.log(f"Run started in {mode.upper()} mode")
        try:
            bot.execute(run, creds, emp, headless)
        except Exception as exc:  # noqa: BLE001 - last-resort guard so the UI never hangs
            log.exception("Unexpected automation error")
            run.finish(False, f"Unexpected error: {exc}")

    threading.Thread(target=worker, daemon=True).start()
    return jsonify({"run_id": run.id}), 202


@app.get("/api/run/<run_id>")
def get_run(run_id):
    run = RUNS.get(run_id) or abort(404)
    return jsonify(run.to_dict())


@app.get("/api/runs")
def list_runs():
    items = sorted(RUNS.values(), key=lambda r: r.started_at, reverse=True)[:20]
    return jsonify([r.to_dict(include_logs=False) for r in items])


@app.get("/api/download/<path:name>")
def download(name):
    return send_from_directory(config.EXPORT_DIR, name, as_attachment=True)


@app.get("/api/screenshots/<path:name>")
def screenshot(name):
    return send_from_directory(config.SHOT_DIR, name)


@app.get("/api/log")
def raw_log():
    log_file = config.LOG_DIR / "automation.log"
    if not log_file.exists():
        return ("", 200, {"Content-Type": "text/plain; charset=utf-8"})
    return send_from_directory(config.LOG_DIR, "automation.log", mimetype="text/plain")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=config.PORT, debug=False, threaded=True)
