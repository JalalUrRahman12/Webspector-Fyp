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
from pydantic import BaseModel, HttpUrl, Field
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
    
    print("[App] Cleaning up orphaned jobs...")
    try:
        from database import SessionLocal
        from models.database_models import TestJob, JobStatus
        db = SessionLocal()
        orphans = db.query(TestJob).filter(
            TestJob.status.in_([JobStatus.PENDING, JobStatus.RUNNING])
        ).all()
        for job in orphans:
            job.status = JobStatus.FAILED
            job.error_message = "Test failed: Server restarted while job was running"
            job.completed_at = datetime.utcnow()
        db.commit()
        db.close()
        if orphans:
            print(f"[App] Cleaned up {len(orphans)} orphaned jobs.")
        else:
            print("[App] No orphaned jobs found.")
    except Exception as e:
        print(f"[App] Orphan cleanup failed: {e}")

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
        "by Playwright browser automation and multi-model AI vision analysis."
    ),
    version="2.0.0",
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

import httpx
from fastapi import Header

SUPABASE_URL = os.getenv("VITE_SUPABASE_URL", os.getenv("SUPABASE_URL", ""))
SUPABASE_ANON_KEY = os.getenv("VITE_SUPABASE_ANON_KEY", os.getenv("SUPABASE_ANON_KEY", ""))

async def get_current_user(
  authorization: str = Header(default=None)
):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
          status_code=401, detail="Authentication required"
        )
    
    token = authorization.split(" ")[1]
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{SUPABASE_URL}/auth/v1/user",
                headers={
                    "Authorization": f"Bearer {token}",
                    "apikey": SUPABASE_ANON_KEY
                },
                timeout=5.0
            )
        
        if response.status_code != 200:
            raise HTTPException(
              status_code=401, detail="Invalid or expired token"
            )
        
        return response.json()
    
    except httpx.TimeoutException:
        raise HTTPException(
          status_code=503, detail="Auth service unavailable"
        )

# Optional user dependency for endpoints that work
# both authenticated and unauthenticated:
async def get_optional_user(
  authorization: str = Header(default=None)
):
    if not authorization:
        return None
    try:
        return await get_current_user(authorization)
    except:
        return None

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
    """
    Request body for submitting a URL for QA testing.

    page_scope controls how many pages are tested:
      - "single"  = test only the submitted URL (default)
      - "limited" = test main URL + up to max_pages discovered pages
      - "full"    = test main URL + ALL discoverable internal pages (high cost)

    max_pages is respected only when page_scope = "limited".
    Range: 2–10 inclusive. Default 5 means main + 4 discovered pages.
    """
    url: HttpUrl
    mode: Literal["fast_visual", "agentic_complete"] = "agentic_complete"
    page_scope: Literal["single", "limited", "full"] = "single"
    max_pages: int = Field(default=5, ge=2, le=10)
    ai_provider: Optional[str] = None


class TestResponse(BaseModel):
    """Response returned immediately after a test job is accepted."""
    job_id: int
    status: str
    mode: str
    page_scope: str
    ai_provider: str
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
    current_stage: int = 1


# Global memory to track real-time agent stage without DB migrations
ACTIVE_JOB_STAGES: dict[int, int] = {}

# ---------------------------------------------------------------------------
# Background task
# ---------------------------------------------------------------------------

def run_test(
    job_id: int,
    url: str,
    mode: str = "agentic_complete",
    page_scope: str = "single",
    max_pages: int = 5,
    provider: str = "gemini",
) -> None:
    """
    Execute WebSpector QA agent in a background thread.

    Routes to single-page or multi-page testing based on page_scope.
    """
    print(f"[BackgroundTask] ===== STARTING JOB #{job_id} =====")
    print(f"[BackgroundTask] URL: {url}, Mode: {mode}, Scope: {page_scope}, MaxPages: {max_pages}")
    print(f"[Test] Using provider: {provider}")

    # Import here to avoid circular imports at module load time
    from database import SessionLocal

    db = SessionLocal()
    try:
        job = get_job(db, job_id)
        if not job:
            print(f"[BackgroundTask] Job #{job_id} not found in DB.")
            return

        mark_running(db, job)

        agent = WebSpectorAgent(provider=provider)
        
        # Real-time progress callback
        def set_stage(stage: int):
            ACTIVE_JOB_STAGES[job_id] = stage

        if page_scope == "single":
            # Existing single-page pipeline
            from services import job_service
            report = agent.test_website(
                url, mode=mode, update_stage=set_stage, job_id=job_id, job_service=job_service
            )

        elif page_scope == "limited":
            # Multi-page with user-specified cap
            from services import job_service
            report = agent.test_website_multi(
                url, max_pages=max_pages, update_stage=set_stage, job_id=job_id, job_service=job_service
            )

        elif page_scope == "full":
            # Full site crawl — high limit means "discover all"
            from services import job_service
            print("[MultiPage] WARNING: Full site mode selected.")
            print("[MultiPage] This may use significant API credits.")
            print("[MultiPage] Estimated cost: $0.01-0.10 per page.")
            report = agent.test_website_multi(
                url, max_pages=50, update_stage=set_stage, job_id=job_id, job_service=job_service
            )

        else:
            # Unknown scope — safe fallback to single
            from services import job_service
            print(f"[BackgroundTask] Unknown page_scope '{page_scope}' — defaulting to single")
            report = agent.test_website(
                url, mode=mode, update_stage=set_stage, job_id=job_id, job_service=job_service
            )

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
        ACTIVE_JOB_STAGES.pop(job_id, None)
        db.close()


# ---------------------------------------------------------------------------
# API Endpoints
# ---------------------------------------------------------------------------

@app.get("/", tags=["Health"])
def root() -> dict:
    """Root redirect — points to health."""
    return {
        "service": "WebSpector API",
        "version": "2.0.0",
        "docs": "/docs",
        "health": "/api/health",
    }


@app.get("/api/health", tags=["Health"])
def health_check() -> dict:
    """
    Health check endpoint.
    Returns service info including active AI provider and available features.
    """
    from config import config
    return {
        "service": "WebSpector API",
        "version": "2.0.0",
        "status": "healthy",
        "description": "Agentic AI-powered website QA tool",
        "ai_provider": config.ACTIVE_AI_PROVIDER,
        "vision_model": config.VISION_MODEL,
        "features": {
            "page_scope": ["single", "limited", "full"],
            "modes": ["fast_visual", "agentic_complete"],
        },
        "docs": "/docs",
    }


@app.post("/api/test/submit", response_model=TestResponse, status_code=202, tags=["Testing"])
def submit_test(
    submission: TestSubmission,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
) -> TestResponse:
    """
    Submit a URL for QA testing.

    Choose page_scope to control coverage:
      - "single"  → 1 page (fast)
      - "limited" → main + up to max_pages discovered pages
      - "full"    → main + ALL internal pages (expensive!)
    """
    from config import config

    print(f"[API] ===== SUBMIT TEST CALLED =====")
    print(f"[API] URL: {submission.url}")
    print(f"[API] Mode: {submission.mode}, Scope: {submission.page_scope}, MaxPages: {submission.max_pages}")

    try:
        url_str    = str(submission.url)
        mode       = submission.mode
        page_scope = submission.page_scope
        max_pages  = submission.max_pages
        user_id    = current_user.get("id")

        # Use user-selected provider, fallback to ACTIVE_AI_PROVIDER if missing or invalid
        provider = submission.ai_provider if submission.ai_provider in ["gemini", "anthropic"] else config.ACTIVE_AI_PROVIDER

        job = create_job(db, url_str, user_id=user_id)
        print(f"[API] Job created: #{job.id} for user: {user_id}")

        background_tasks.add_task(
            run_test, job.id, url_str, mode, page_scope, max_pages, provider
        )
        print(f"[API] Background task added for job #{job.id} with provider: {provider}")

        scope_desc = {
            "single":  "Single page only",
            "limited": f"Main + up to {max_pages} pages",
            "full":    "Full site crawl (all pages)",
        }.get(page_scope, page_scope)

        mode_desc = (
            "Fast visual scan (~2 min)"
            if mode == "fast_visual"
            else "Comprehensive agentic QA (10–15 min per page)"
        )

        return TestResponse(
            job_id=job.id,
            status="PENDING",
            mode=mode,
            page_scope=page_scope,
            ai_provider=config.ACTIVE_AI_PROVIDER,
            message=(
                f"QA test job #{job.id} created. "
                f"Mode: {mode} — {mode_desc}. "
                f"Scope: {scope_desc}. "
                f"Provider: {provider.upper()}. "
                f"Poll /api/test/{job.id}/status for progress."
            ),
        )
    except Exception as e:
        print(f"[API] ERROR in submit_test: {e}")
        import traceback
        traceback.print_exc()
        raise


@app.get("/api/tests", tags=["Testing"])
def get_user_tests(
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
) -> list:
    from services.job_service import get_jobs_by_user
    user_id = current_user.get("id")
    # Using existing SQLAlchemy DB session pattern
    jobs = get_jobs_by_user(db, user_id, limit=50)
    
    # We serialize since get_jobs_by_user returns SQLAlchemy objects
    return [
        {
            "id": j.id,
            "url": j.url,
            "status": j.status.value,
            "created_at": j.created_at.isoformat(),
            "completed_at": j.completed_at.isoformat() if j.completed_at else None,
            "bugs_count": j.report_data.get("summary", {}).get("bugs_found", len(j.report_data.get("bugs_found", []))) if j.report_data else 0,
            "pages_tested": j.report_data.get("summary", {}).get("pages_tested", 1) if j.report_data else 1,
            "ai_provider": "gemini", # Default since it's just meta
        } for j in jobs
    ]


@app.post("/api/test/{job_id}/cancel", tags=["Testing"])
async def cancel_test(
    job_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Mark a job as FAILED/cancelled by user."""
    job = get_job(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    # Only allow cancelling own jobs
    if job.user_id != current_user.get("id"):
        raise HTTPException(status_code=403, detail="Forbidden")
    
    # Only cancel if not already done
    if job.status in (JobStatus.COMPLETED, JobStatus.FAILED):
        return {"message": "Job already finished"}
    
    mark_failed(db, job, "Cancelled by user")
    return {"message": "Job cancelled", "job_id": job_id}


@app.get("/api/test/{job_id}/status", response_model=JobStatusResponse, tags=["Testing"])
def get_job_status(job_id: int, db: Session = Depends(get_db)) -> JobStatusResponse:
    """
    Get the current status of a test job.
    """
    job = get_job(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job #{job_id} not found.")

    current_stage = job.current_stage or 0
    if current_stage == 0 and job.status in (JobStatus.PENDING, JobStatus.RUNNING):
        current_stage = ACTIVE_JOB_STAGES.get(job_id, 1)

    return JobStatusResponse(
        job_id=job.id,
        url=job.url,
        status=job.status.value,
        created_at=job.created_at,
        completed_at=job.completed_at,
        report_data=job.report_data if job.status == JobStatus.COMPLETED else None,
        error_message=job.error_message,
        current_stage=current_stage,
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


@app.get("/api/models", tags=["Configuration"])
def get_available_models() -> dict:
    """
    Return the full model catalogue.
    Used by the frontend model picker to show all available Gemini + Claude models.
    """
    from tools.model_router import router
    from config import config
    return {
        "active_provider": config.ACTIVE_AI_PROVIDER,
        "active_vision_model": config.VISION_MODEL,
        "models": router.get_all_models_for_frontend(),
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
