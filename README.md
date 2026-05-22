# WebSpector 🔍

> **Agentic AI-Powered Website Quality Assurance**  
> An autonomous QA tool that observes, understands, plans, executes, and audits any website using multi-provider AI (Google Gemini & Anthropic Claude) and Playwright browser automation.

---

## Table of Contents

1. [Overview](#overview)
2. [Key Features](#key-features)
3. [Technology Stack](#technology-stack)
4. [Project Structure](#project-structure)
5. [Setup Instructions](#setup-instructions)
6. [Running Locally](#running-locally)

---

## Overview

WebSpector is an **agent-first** QA system. It goes beyond simple visual scans by acting as a fully autonomous QA engineer. The agent follows a precise 4-stage pipeline:

1. **Understand (Vision)** – Navigates to your URL with Playwright, captures DOM data, console logs, network requests, and screenshots across 3 viewports (Desktop, Tablet, Mobile). The Vision tool analyzes the UI to understand the user goal.
2. **Plan (LLM)** – Analyzes the extracted elements (forms, buttons, links) and generates a tailored, context-aware test plan.
3. **Execute** – The Test Executor actively runs the planned checks (validating forms, checking accessibility, verifying links, checking broken images, and capturing JS errors).
4. **Analyze & Report** – Synthesizes all execution results, deduplicates issues, assigns exact QA categories (e.g., Accessibility, Responsiveness, Security), and generates a highly structured final JSON bug report.

---

## Key Features

- **Multi-Provider AI**: Choose between Google Gemini (optimised for speed) or Anthropic Claude (optimised for deep reasoning) at test submission. The system features strict provider isolation and fallback chains to ensure reliability.
- **Multi-Page Crawling**: Support for `single` page testing, or `limited`/`full` scope crawling to discover and automatically test internal links.
- **Multi-Viewport Testing**: Automatically tests UI layout and responsiveness across Desktop, Tablet, and Mobile viewport sizes.
- **Real-time Tracking**: Live stage-by-stage status polling (Stages 1 through 4) directly from the frontend dashboard.
- **Rich Dashboard & Reporting**: A premium, glassmorphic React UI to submit tests, view detailed bug reports (grouped by QA categories), and export professional, data-driven PDF reports.

---

## Technology Stack

| Layer       | Technology                          |
|-------------|-------------------------------------|
| Backend     | Python 3.11+ & FastAPI              |
| AI Models   | Gemini (2.5 Flash, 2.0) & Claude (Sonnet 4.6, Haiku) |
| Browser     | Playwright (Chromium, headless)     |
| Database    | PostgreSQL 15 + SQLAlchemy 2        |
| Frontend    | React 18 + Vite + Tailwind CSS + GSAP |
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
│   │   ├── master_agent.py          # Job orchestration
│   │   ├── agentic_orchestrator.py  # 4-stage agentic pipeline
│   │   └── llm_agent.py             # LLM test planning & reporting
│   ├── tools/
│   │   ├── browser_tool.py  # Playwright automation
│   │   ├── vision_tool.py   # AI screenshot analysis
│   │   └── model_router.py  # Model routing & failover logic
│   └── models/
│       └── database_models.py
├── frontend/
│   ├── src/
│   │   ├── pages/           # Dashboard, Report views
│   │   ├── components/      # UI components (BugCard, StageIndicator)
│   │   └── utils/           # PDF Generation (generateReport.js)
│   └── package.json
└── README.md
```

---

## Setup Instructions

### Prerequisites

- Python 3.11+
- Node.js 18+
- PostgreSQL 15 (or Docker)
- API Keys: Google Gemini API Key and/or Anthropic API Key

### 1. Clone & Configure

```bash
git clone <repo-url>
cd webspector

# Copy the environment template and fill in your keys
cp backend/.env.example backend/.env
# Edit backend/.env and set GEMINI_API_KEY and ANTHROPIC_API_KEY
```

### 2. Backend Setup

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

### 3. Frontend Setup

```bash
cd frontend
npm install
```

---

## Running Locally

### Start PostgreSQL
Ensure your local PostgreSQL installation is running and the `webspector` database exists.

### Start the Backend

```bash
cd backend
python app.py
# → API available at http://localhost:8000
```

### Start the Frontend

```bash
cd frontend
npm run dev
# → App available at http://localhost:3000
```
