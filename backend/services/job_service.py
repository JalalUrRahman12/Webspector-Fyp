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


def create_job(db: Session, url: str) -> TestJob:
    """
    Persist a new TestJob in PENDING state.

    Args:
        db (Session): Active SQLAlchemy session.
        url (str): Target URL for the QA test.

    Returns:
        TestJob: The newly created and committed job instance.
    """
    job = TestJob(url=url, status=JobStatus.PENDING, created_at=datetime.utcnow())
    db.add(job)
    db.commit()
    db.refresh(job)
    print(f"[JobService] Created job #{job.id} for {url!r}")
    return job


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
