# WebSpector Backend — Complete Documentation

## System Architecture

WebSpector uses a **two-stage agentic intelligence system** for automated website QA:

```
Stage 1: understand_page_context()  →  Stage 2: detect_visual_bugs()
   (once, desktop screenshot)              (per viewport, context-aware)
```

### Stage 1 — Page Understanding
- Analyses desktop screenshot with zero fixed categories
- Identifies page purpose, user goal, critical elements
- Output: comprehensive `page_context` dict

### Stage 2 — Bug Detection
- Receives Stage 1 context as input
- Tests mobile, tablet, desktop viewports
- Filters to confidence ≥ 70%
- Returns bugs with CSS selectors, fix suggestions, fix-time estimates

---

## Quick Start

### 1. Prerequisites

```powershell
# Python 3.10+
python --version

# Start PostgreSQL (Docker)
docker start webspector-db
# or create fresh:
docker run -d --name webspector-db -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=webspector -p 5432:5432 postgres:15
```

### 2. Installation

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate

pip install -r requirements.txt
playwright install chromium
```

### 3. Configuration

```powershell
# Copy and edit .env
copy .env.example .env
# Set GEMINI_API_KEY  — free at https://aistudio.google.com/app/apikey
```

### 4. Run

```powershell
python app.py
# → http://localhost:8000
```

---

## API

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/test/submit` | Start a new QA test |
| GET  | `/api/test/status/{id}` | Poll job status |
| GET  | `/api/test/report/{id}` | Get full report |

```bash
# Submit
curl -X POST http://localhost:8000/api/test/submit \
  -H "Content-Type: application/json" \
  -d '{"url":"https://example.com"}'
# → {"job_id": 1, "status": "queued"}

# Poll
curl http://localhost:8000/api/test/status/1
```

---

## Configuration Reference

### Vision Models

| Model | Tier | Rate Limit |
|-------|------|-----------|
| `gemini-2.5-flash` | Stable FREE | 1500/day |
| `gemini-2.5-pro` | Stable FREE | 50/day |
| `gemini-2.0-flash` | Stable FREE fallback | – |
| `gemini-3.1-pro-preview` | Preview FREE | experimental |
| `gemini-3-flash-preview` | Preview FREE | experimental |
| `gemini-3-pro-preview` | Preview FREE | experimental |
| `claude-opus-4-6` | Paid | paid |
| `claude-sonnet-4-6` | Paid | paid |
| `claude-haiku-4-5` | Paid | paid |

### Model Routing

```bash
MODEL_ROUTING=single    # Always use VISION_MODEL
MODEL_ROUTING=adaptive  # Auto-choose per task (recommended)
MODEL_ROUTING=fallback  # Try primary → FALLBACK_MODELS
```

### Recommended `.env` Configs

**Development (free, stable):**
```
VISION_MODEL=gemini-2.5-flash
MODEL_ROUTING=adaptive
ENABLE_FALLBACK=True
FALLBACK_MODELS=["gemini-2.0-flash","gemini-2.5-pro"]
```

**Demo (paid, best quality):**
```
VISION_MODEL=claude-sonnet-4-6
MODEL_ROUTING=single
ANTHROPIC_API_KEY=your-key
```

---

## Report Structure

```json
{
  "status": "completed",
  "dynamic_analysis": {
    "agentic_mode": "open_ended",
    "confidence_filtering": "≥70%"
  },
  "page_intelligence": {
    "pages_analyzed": 1,
    "page_profiles": [{
      "type": "login_page",
      "confidence": 87,
      "primary_goal": "Authenticate user",
      "business_critical": true
    }]
  },
  "issue_analysis": {
    "total_issues": 3,
    "by_severity": {"critical": 1, "major": 1, "minor": 1},
    "avg_confidence": 84.0
  },
  "developer_actionable": {
    "quick_wins": [{
      "issue": "Login button hidden on mobile",
      "fix": "Reduce .sticky-header height to 60px",
      "time": "30min",
      "selector": ".sticky-header"
    }],
    "estimated_total_fix_time": "~2.5 hours"
  },
  "executive_summary": {
    "overall_quality_score": 74,
    "critical_issues_blocking_release": 1,
    "recommended_action": "🚫 BLOCK RELEASE — Critical issues must be fixed"
  },
  "issues": {
    "critical": [...],
    "major": [...],
    "minor": [...]
  },
  "viewport_comparison": {
    "issues_by_viewport": {"mobile": 2, "tablet": 1, "desktop": 0}
  }
}
```

---

## Testing

```powershell
# Model validation (no browser)
python test_models.py

# System integration tests (no browser, fast)
python test_complete_system.py

# Full end-to-end (browser + API, ~60s)
python test_complete_system.py --full https://example.com
```

---

## Troubleshooting

| Symptom | Solution |
|---------|----------|
| `No vision models available` | Add `GEMINI_API_KEY` to `.env` |
| `429 Quota exceeded` | Wait until midnight PT, or use Claude |
| `Database connection failed` | `docker start webspector-db` |
| `Playwright browser not found` | `playwright install chromium` |

---

## Project Info

Academic project — Namal University FYP 2026
