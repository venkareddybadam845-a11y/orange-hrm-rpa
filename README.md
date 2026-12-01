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

## Deploy the dashboard to Vercel

Import this repository into Vercel with the repository root as the project root.
The included `vercel.json` selects the `frontend/` directory as the static output,
so no build command or Node.js dependencies are required. The deployed dashboard
uses its in-browser demo when the Flask API is unavailable.

Vercel's static hosting does not run the Playwright automation in `backend/`.
To use Live mode, host the Flask backend on a service that supports long-running
browser automation, then set `API_BASE` in `frontend/js/config.js` to that
backend's HTTPS origin and redeploy the frontend.

## Flow
Open site -> login (dashboard credentials) -> PIM -> add employee -> verify via search -> extract list -> logout.
Each step's status and timestamped logs stream to the dashboard; results are exported to `backend/exports/*.csv|xlsx`
and the full log is in `backend/logs/automation.log`.

Demo credentials (from the brief) are supplied via `.env`, not source code. Passwords are never stored or logged.
