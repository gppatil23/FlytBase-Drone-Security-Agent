# AeroSentinel — Drone Security Analyst Prototype

A focused prototype for the FlytBase Agentic AI Engineer assessment. It processes **simulated text-described frames** plus telemetry, creates a frame-level SQLite index, tracks events across a timeline, and raises explainable security alerts.

## What is implemented

- Simulated frame and telemetry ingestion.
- Optional Gemini-assisted semantic interpretation using the Google Gen AI Python SDK.
- Transparent rule-based fallback when no Gemini key is configured or the API call fails.
- SQLite frame-by-frame index searchable by object, activity, description and location.
- Explainable alerts for after-hours person-at-gate activity and repeated person sightings near the gate (possible loitering).
- Dashboard, frame explorer, alert centre and evidence-grounded follow-up questions.
- Unit tests for the alert rules.

> Important limitation: the supplied data is synthetic text, not actual video pixels. Gemini interprets the supplied descriptions; this prototype does not claim to perform computer-vision detection from raw footage.

## 1. Requirements

- Python 3.11 or 3.12
- Optional Gemini API key from Google AI Studio

## 2. Run on Windows

Open PowerShell in this project directory:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks activation, run this once for the current terminal:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Start the dashboard:

```powershell
streamlit run app.py
```

The app seeds a synthetic demo timeline the first time it runs. Use **Re-run demo simulation** in the sidebar to reset and replay it.

## 3. Enable Gemini

Set an environment variable in PowerShell before starting Streamlit:

```powershell
$env:GEMINI_API_KEY="YOUR_GEMINI_API_KEY"
$env:GEMINI_MODEL="gemini-3.8-flash"
streamlit run app.py
```

Never paste your API key into source code or commit it to GitHub. The app will use a local rule-based fallback if the key is absent or the API call fails.

## 4. Run tests

```powershell
python -m pytest -q
```

## 5. Deploy on Streamlit Community Cloud

1. Push this folder to a GitHub repository.
2. Go to https://share.streamlit.io/ and create an app from that repository.
3. Set the main file path to `app.py`.
4. In Advanced settings → Secrets, add:

```toml
GEMINI_API_KEY = "YOUR_GEMINI_API_KEY"
GEMINI_MODEL = "gemini-3.8-flash"
```

5. Deploy and test the public app URL in a private/incognito browser window.

The local SQLite database is suitable for this prototype. For production scale, replace it with managed storage and object storage for video, partition indexes by property/time, and use a queue/stream for ingestion.

## Architecture

```text
Simulated frame descriptions ──┐
                               ├─> AI semantic analysis ─> event/context manager
Simulated telemetry ──────────┘                              │
                                                            ├─> SQLite frame index
                                                            └─> deterministic alert rules
                                                                       │
                                                                       v
                                                        Streamlit dashboard + Q&A
```

## Design assumptions

- Each input record represents one sampled video frame plus telemetry at that time.
- The prototype treats `main gate` as a monitored restricted location.
- After-hours is defined as 22:00–05:00 for the demonstration only.
- Possible loitering is raised when a person is described at the gate in at least two frames within ten minutes.
- Alerts are decision-support messages and must be reviewed by a human.
