"""
WebSpector Job Service
=======================
Background job management utilities.  Provides thin helper functions
that wrap database operations so that the FastAPI route handlers remain
clean and testable.
"""

from datetime import datetime
from sqlalchemy.orm import Session

from models.database_models import TestJob, JobStatus


def create_job(db: Session, url: str, user_id: str = None) -> TestJob:
    """
    Persist a new TestJob in PENDING state.

    Args:
        db (Session): Active SQLAlchemy session.
        url (str): Target URL for the QA test.
        user_id (str, optional): The ID of the user submitting the job.

    Returns:
        TestJob: The newly created and committed job instance.
    """
    job = TestJob(url=url, status=JobStatus.PENDING, created_at=datetime.utcnow(), user_id=user_id)
    db.add(job)
    db.commit()
    db.refresh(job)
    print(f"[JobService] Created job #{job.id} for {url!r}")
    return job

def get_jobs_by_user(db: Session, user_id: str, limit: int = 50) -> list[TestJob]:
    """
    Retrieve all test jobs associated with a specific user ID.
    
    Args:
        db (Session): Active SQLAlchemy session.
        user_id (str): The ID of the user.
        limit (int): The max number of jobs to fetch.
        
    Returns:
        list[TestJob]: A list of jobs submitted by the user.
    """
    if not user_id:
        return []
    jobs = db.query(TestJob)\
        .filter(
            TestJob.user_id == user_id  # strict match only
        )\
        .order_by(TestJob.created_at.desc())\
        .limit(limit)\
        .all()
    
    # Auto-cleanup zombie jobs that crashed in the background thread 
    # to prevent them from showing as "RUNNING" forever in the frontend UI.
    cleaned = False
    now = datetime.utcnow()
    for j in jobs:
        if j.status in (JobStatus.PENDING, JobStatus.RUNNING):
            if (now - j.created_at).total_seconds() > 1200: # 20 minutes
                j.status = JobStatus.FAILED
                j.error_message = "Test failed unexpectedly (timeout)."
                j.completed_at = now
                cleaned = True
    
    if cleaned:
        db.commit()

    return jobs


def get_job(db: Session, job_id: int) -> TestJob | None:
    """
    Retrieve a single TestJob by primary key.

    Args:
        db (Session): Active SQLAlchemy session.
        job_id (int): Job primary key.

    Returns:
        TestJob | None: The matching job, or None if not found.
    """
    return db.query(TestJob).filter(TestJob.id == job_id).first()


def mark_running(db: Session, job: TestJob) -> TestJob:
    """
    Transition *job* to RUNNING state and persist.

    Args:
        db (Session): Active SQLAlchemy session.
        job (TestJob): Job to update.

    Returns:
        TestJob: Updated job.
    """
    job.status = JobStatus.RUNNING
    db.commit()
    db.refresh(job)
    print(f"[JobService] Job #{job.id} → RUNNING")
    return job


def mark_completed(db: Session, job: TestJob, report: dict) -> TestJob:
    """
    Transition *job* to COMPLETED state, attach the report, and persist.

    Args:
        db (Session): Active SQLAlchemy session.
        job (TestJob): Job to update.
        report (dict): QA report produced by the agent.

    Returns:
        TestJob: Updated job.
    """
    job.status = JobStatus.COMPLETED
    job.report_data = report
    job.completed_at = datetime.utcnow()
    db.commit()
    db.refresh(job)
    print(f"[JobService] Job #{job.id} → COMPLETED")
    return job


def mark_failed(db: Session, job: TestJob, error: str) -> TestJob:
    """
    Transition *job* to FAILED state, attach the error message, and persist.

    Args:
        db (Session): Active SQLAlchemy session.
        job (TestJob): Job to update.
        error (str): Human-readable error description.

    Returns:
        TestJob: Updated job.
    """
    job.status = JobStatus.FAILED
    job.error_message = error
    job.completed_at = datetime.utcnow()
    db.commit()
    db.refresh(job)
    print(f"[JobService] Job #{job.id} → FAILED: {error}")
    return job


def update_stage(job_id: int, stage: int):
    """Update current running stage (1-4)."""
    try:
        from database import SessionLocal
        db = SessionLocal()
        job = db.query(TestJob).filter(TestJob.id == job_id).first()
        if job:
            job.current_stage = stage
            db.commit()
        db.close()
    except Exception as e:
        print(f"[JobService] Stage update error: {e}")
