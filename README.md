# WebSpector 🔍

> **Agentic AI-Powered Website Quality Assurance**  
> An autonomous QA tool that observes, understands, and audits any website using GPT-4o vision and Playwright browser automation.

---

## Table of Contents

1. [Overview](#overview)
2. [Technology Stack](#technology-stack)
3. [Project Structure](#project-structure)
4. [Setup Instructions](#setup-instructions)
5. [Running Locally](#running-locally)
6. [API Documentation](#api-documentation)
7. [Docker Deployment](#docker-deployment)
8. [Known Limitations](#known-limitations)

---

## Overview

WebSpector is an **agent-first** QA system. A single autonomous agent:

1. **Observes** – navigates to your URL with Playwright and captures a full-page screenshot plus DOM data.
2. **Understands** – sends the screenshot to GPT-4o, which classifies the page type, layout, and interactive elements.
3. **Plans** – derives a tailored test plan based on what is actually present on the page.
4. **Inspects** – runs a second GPT-4o pass specifically looking for visual bugs.
5. **Reports** – compiles everything into a structured JSON QA report.

---

## Technology Stack

| Layer       | Technology                          |
|-------------|-------------------------------------|
| Backend     | Python 3.11 + FastAPI               |
| AI          | OpenAI GPT-4o (vision + reasoning)  |
| Browser     | Playwright (Chromium, headless)     |
| Database    | PostgreSQL 15 + SQLAlchemy 2        |
| Frontend    | React 18 + Vite + Tailwind CSS 3    |
| Deployment  | Docker + Docker Compose             |

---

## Project Structure

```
webspector/
├── backend/
│   ├── app.py               # FastAPI application & API endpoints
│   ├── config.py            # Pydantic settings (reads .env)
│   ├── database.py          # SQLAlchemy engine & session
│   ├── requirements.txt
│   ├── .env.example         # Environment variable template
│   ├── agents/
│   │   └── master_agent.py  # Orchestration agent (5-phase pipeline)
│   ├── tools/
│   │   ├── browser_tool.py  # Playwright automation
│   │   └── vision_tool.py   # GPT-4o screenshot analysis
│   ├── models/
│   │   └── database_models.py
│   └── services/
│       └── job_service.py   # DB helpers for job lifecycle
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── components/
│   │       └── UrlSubmission.jsx
│   └── package.json
├── docker-compose.yml
├── Dockerfile
└── README.md
```

---

## Setup Instructions

### Prerequisites

- Python 3.11+
- Node.js 18+
- PostgreSQL 15 (or Docker)
- An [OpenAI API key](https://platform.openai.com/api-keys) with GPT-4o access

### 1. Clone & configure

```bash
git clone <repo-url>
cd webspector

# Copy the environment template and fill in your keys
cp backend/.env.example backend/.env
# Edit backend/.env and set OPENAI_API_KEY
```

### 2. Backend setup

```bash
cd backend

# Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux

# Install Python dependencies
pip install -r requirements.txt

# Install Playwright browsers
playwright install chromium
```

### 3. Frontend setup

```bash
cd frontend
npm install
```

---

## Running Locally

### Start PostgreSQL

If you have Docker available:

```bash
docker run -d \
  --name webspector_db \
  -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_DB=webspector \
  -p 5432:5432 \
  postgres:15-alpine
```

Or use your local PostgreSQL installation and ensure the `webspector` database exists.

### Start the backend

```bash
cd backend
# Activate venv first, then:
python app.py
# → API available at http://localhost:8000
# → Interactive docs at http://localhost:8000/docs
```

### Start the frontend

```bash
cd frontend
npm run dev
# → App available at http://localhost:3000
```

---

## API Documentation

Interactive Swagger UI is available at `http://localhost:8000/docs`.

### Endpoints

| Method | Path                          | Description                                    |
|--------|-------------------------------|------------------------------------------------|
| GET    | `/`                           | Health check – confirms the API is running     |
| POST   | `/api/test/submit`            | Submit a URL for QA testing                    |
| GET    | `/api/test/{job_id}/status`   | Poll job status (PENDING/RUNNING/COMPLETED/FAILED) |
| GET    | `/api/test/{job_id}/report`   | Retrieve full JSON report (COMPLETED only)     |

### Submit a test (example)

```bash
curl -X POST http://localhost:8000/api/test/submit \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com"}'

# Response:
# {
#   "job_id": 1,
#   "status": "PENDING",
#   "message": "QA test job created. Poll /api/test/1/status for progress."
# }
```

---

## Docker Deployment

```bash
# Build and start all services
docker compose up --build

# Backend available at http://localhost:8000
# Stop everything
docker compose down
```

---

## Known Limitations & Future Work

- **Phase 1 scope**: The agent plans tests but does not yet *execute* functional tests (e.g. form submission, link clicking). Test execution is Phase 2.
- **Single-page**: Currently visits only the submitted URL. Multi-page crawling is planned for Phase 3.
- **OpenAI rate limits**: Large screenshots may hit token limits; consider compressing images for production.
- **Headless Chromium**: Some SPAs may not fully render in headless mode; consider `headless=False` for debugging.
- **PostgreSQL required**: The app expects a running Postgres instance. SQLite support could be added for local development.
