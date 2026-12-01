# Dashboard-Driven OrangeHRM Automation (RPA Assignment)

```
orangehrm-rpa/
├── backend/                 Flask API + Playwright automation
│   ├── app.py               REST API, validation, static hosting
│   ├── config.py            env/.env config (no hardcoded credentials)
│   ├── logger.py            file + console logging
│   ├── requirements.txt
│   ├── .env.example
│   ├── automation/
│   │   ├── orangehrm_bot.py LIVE bot (Playwright, explicit waits, exception handling)
│   │   ├── demo_bot.py      simulated bot (offline demo)
│   │   ├── run_state.py     step/log tracking per run
│   │   └── exporter.py      CSV + Excel export
│   ├── logs/ exports/ screenshots/   (screenshots/ includes before/after dashboard images)
└── frontend/                HTML / CSS / JS dashboard
    ├── index.html  css/styles.css  js/{config,api,app,mock}.js
```

## Run
```bash
cd backend
pip install -r requirements.txt
playwright install chromium
cp .env.example .env        # edit if needed
python app.py               # open http://localhost:5000
```
Choose **Live** to automate https://opensource-demo.orangehrmlive.com (needs internet) or **Demo** for a simulated run.
To host the frontend separately, set `API_BASE` in `frontend/js/config.js`.

## Deploy on Render
This repo includes `Dockerfile`, `.dockerignore`, and `render.yaml` so both **Demo** and **Live** (headless Chromium via Playwright) modes work on Render:

1. Push the `orangehrm-rpa/` directory to GitHub (or set **Root Directory** to `orangehrm-rpa` in Render if pushing the outer folder).
2. In Render, choose **New + -> Blueprint** (uses `render.yaml` automatically) or **New + -> Web Service** with **Docker** runtime.
3. Health check path: `/api/health`.
4. Note: Gunicorn runs with `--workers 1 --threads 8` so in-memory `RUNS` state stays shared across polling requests.

## Flow
Open site -> login (dashboard credentials) -> PIM -> add employee -> verify via search -> extract list -> logout.
Each step's status and timestamped logs stream to the dashboard; results are exported to `backend/exports/*.csv|xlsx`
and the full log is in `backend/logs/automation.log`.

Demo credentials (from the brief) are supplied via `.env`, not source code. Passwords are never stored or logged.
