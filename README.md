# FOIA Records Manager

Phase I ESA tool for generating, tracking, and managing FOIA/records requests to government agencies.

## Features

- **Agency Registry** — Jurisdiction-based database of fire, health, building, environmental, and other agencies
- **Request Generation** — Auto-generates tailored records request letters/emails per agency type
- **Request Tracking** — Track status from draft through sent, follow-up, received, or no-records
- **Follow-up Scheduling** — 14-day follow-up reminders for outstanding requests
- **Records of Communication** — Export ROC table for ESA report appendix

## Quick Start

```bash
pip install -r requirements.txt
python -m flask --app app.main run --port 8001
```

Open http://localhost:8001

## Docker

```bash
docker build -t esa-foia-manager .
docker run -p 8001:8001 esa-foia-manager
```

## Data Storage

Agency registry and request data are stored as local JSON files in the `data/` directory. No external database required.
