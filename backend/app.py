"""
WebSpector FastAPI Application
================================
Main application entry point. Defines all HTTP endpoints, background task
runner, and application lifecycle hooks.
"""

import os
import sys
import asyncio
import traceback
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Optional, Literal

# Fix for Playwright NotImplementedError on Windows
if sys.platform == 'win32':
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from fastapi import FastAPI, BackgroundTasks, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, HttpUrl
from sqlalchemy.orm import Session

from database import init_db, get_db
from models.database_models import JobStatus
from services.job_service import create_job, get_job, mark_running, mark_completed, mark_failed
from agents.master_agent import WebSpectorAgent


# ---------------------------------------------------------------------------
# Lifespan (replaces deprecated @app.on_event)
# ---------------------------------------------------------------------------

print("=" * 80)
print("[EMERGENCY] app.py module loaded successfully")
print("=" * 80)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown logic."""
    print("[App] Initialising database ...")
    init_db()
    print("[App] WebSpector API ready [OK]")
    yield
    print("[App] Shutting down.")


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------

app = FastAPI(
    title="WebSpector API",
    description=(
        "Agentic AI-powered website quality assurance platform. "
        "Submit any URL and receive a fully autonomous QA report powered "
        "by Playwright browser automation and GPT-4o vision analysis."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# CORS – allow all origins in development; tighten in production
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from starlette.requests import Request
from starlette.responses import Response

@app.middleware("http")
async def catch_exceptions_middleware(request: Request, call_next):
    try:
        return await call_next(request)
    except Exception as e:
        import traceback
        with open("error_log.txt", "a", encoding="utf-8") as f:
            f.write(f"EXCEPTION ON {request.url.path}:\n")
            f.write(traceback.format_exc() + "\n")
        raise


# ---------------------------------------------------------------------------
# Pydantic request / response schemas
# ---------------------------------------------------------------------------

class TestSubmission(BaseModel):
    """Request body for submitting a URL for QA testing."""
    url: HttpUrl
    mode: Literal["fast_visual", "agentic_complete"] = "fast_visual"


class TestResponse(BaseModel):
    """Response returned immediately after a test job is accepted."""
    job_id: int
    status: str
    mode: str
    message: str


class JobStatusResponse(BaseModel):
    """Full status response for a test job."""
    job_id: int
    url: str
    status: str
    created_at: datetime
    completed_at: Optional[datetime] = None
    report_data: Optional[dict] = None
    error_message: Optional[str] = None


# ---------------------------------------------------------------------------
# Background task
# ---------------------------------------------------------------------------

def run_test(job_id: int, url: str, mode: str = "fast_visual") -> None:
    """
    Execute WebSpector QA agent in a background thread.
    """
    print(f"[BackgroundTask] ===== STARTING JOB #{job_id} =====")
    print(f"[BackgroundTask] URL: {url}, Mode: {mode}")

    # Import here to avoid circular imports at module load time
    from database import SessionLocal

    db = SessionLocal()
    try:
        job = get_job(db, job_id)
        if not job:
            print(f"[BackgroundTask] Job #{job_id} not found in DB.")
            return

        mark_running(db, job)

        agent = WebSpectorAgent()
        report = agent.test_website(url, mode=mode)

        mark_completed(db, job, report)

    except Exception as exc:
        print(f"[BackgroundTask] EXCEPTION: {exc}")
        import traceback
        traceback.print_exc()
        
        error_msg = f"{type(exc).__name__}: {exc}\n{traceback.format_exc()}"
        print(f"[BackgroundTask] Job #{job_id} FAILED: {error_msg}")
        try:
            job = get_job(db, job_id)
            if job:
                mark_failed(db, job, str(exc) or type(exc).__name__)
        except Exception as inner_exc:
            print(f"[BackgroundTask] Could not persist failure state: {inner_exc}")
    finally:
        db.close()


# ---------------------------------------------------------------------------
# API Endpoints
# ---------------------------------------------------------------------------

@app.get("/", tags=["Health"])
def health_check() -> dict:
    """
    Health check endpoint.

    Returns basic service information and confirms the API is running.
    """
    return {
        "service": "WebSpector API",
        "version": "1.0.0",
        "status": "healthy",
        "description": "Agentic AI-powered website QA tool",
        "docs": "/docs",
    }


@app.post("/api/test/submit", response_model=TestResponse, status_code=202, tags=["Testing"])
def submit_test(
    submission: TestSubmission,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
) -> TestResponse:
    print(f"[API] ===== SUBMIT TEST CALLED =====")
    print(f"[API] URL: {submission.url}")
    print(f"[API] Mode: {submission.mode}")
    
    try:
        url_str = str(submission.url)
        mode    = submission.mode
        job     = create_job(db, url_str)
        print(f"[API] Job created: #{job.id}")
        
        background_tasks.add_task(run_test, job.id, url_str, mode)
        print(f"[API] Background task added for job #{job.id}")

        mode_desc = (
            "Fast visual scan (~2 min)"
            if mode == "fast_visual"
            else "Comprehensive agentic QA (10–15 min)"
        )

        return TestResponse(
            job_id=job.id,
            status="PENDING",
            mode=mode,
            message=(
                f"QA test job created. Mode: {mode} — {mode_desc}. "
                f"Poll /api/test/{job.id}/status for progress."
            ),
        )
    except Exception as e:
        print(f"[API] ERROR in submit_test: {e}")
        import traceback
        traceback.print_exc()
        raise


@app.get("/api/test/{job_id}/status", response_model=JobStatusResponse, tags=["Testing"])
def get_job_status(job_id: int, db: Session = Depends(get_db)) -> JobStatusResponse:
    """
    Get the current status of a test job.
    """
    job = get_job(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job #{job_id} not found.")

    return JobStatusResponse(
        job_id=job.id,
        url=job.url,
        status=job.status.value,
        created_at=job.created_at,
        completed_at=job.completed_at,
        report_data=job.report_data if job.status == JobStatus.COMPLETED else None,
        error_message=job.error_message,
    )


@app.get("/api/test/{job_id}/report", tags=["Testing"])
def get_full_report(job_id: int, db: Session = Depends(get_db)) -> dict:
    """
    Retrieve the complete QA report for a finished test job.
    """
    job = get_job(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job #{job_id} not found.")

    if job.status != JobStatus.COMPLETED:
        raise HTTPException(
            status_code=400,
            detail=f"Report not yet available. Current status: {job.status.value}",
        )

    return {
        "job_id": job.id,
        "url": job.url,
        "completed_at": job.completed_at.isoformat() if job.completed_at else None,
        "report": job.report_data,
    }


# ---------------------------------------------------------------------------
# Dev entrypoint
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import uvicorn
    from config import config

    uvicorn.run(
        "app:app",
        host=config.HOST,
        port=config.PORT,
        reload=config.DEBUG,
    )
