"""
WebSpector Database Models
===========================
Defines the SQLAlchemy ORM models used throughout the application.
"""

import enum
from datetime import datetime

from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    Enum as SAEnum,
)
from sqlalchemy.dialects.postgresql import JSON

from database import Base


class JobStatus(str, enum.Enum):
    """
    Lifecycle states for a WebSpector test job.

    - PENDING   : Job has been created but the agent hasn't started yet.
    - RUNNING   : Agent is actively testing the website.
    - COMPLETED : Agent finished successfully; report_data is populated.
    - FAILED    : An unrecoverable error occurred; error_message is populated.
    """

    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class TestJob(Base):
    """
    Represents a single website QA test job submitted by a user.

    Each row tracks the full lifecycle of an autonomous test run, from
    submission through completion (or failure), and stores the resulting
    report as JSON for later retrieval.
    """

    __tablename__ = "test_jobs"

    # ------------------------------------------------------------------
    # Primary key
    # ------------------------------------------------------------------
    id: int = Column(Integer, primary_key=True, autoincrement=True, index=True)

    # ------------------------------------------------------------------
    # Target (and Owner)
    # ------------------------------------------------------------------
    url: str = Column(String(2048), nullable=False, doc="Target website URL")
    user_id: str = Column(String, nullable=True, index=True, doc="Supabase user ID if authenticated")

    # ------------------------------------------------------------------
    # Status tracking
    # ------------------------------------------------------------------
    status: JobStatus = Column(
        SAEnum(JobStatus, name="job_status_enum"),
        nullable=False,
        default=JobStatus.PENDING,
        doc="Current lifecycle state of the job",
    )

    # ------------------------------------------------------------------
    # Timestamps
    # ------------------------------------------------------------------
    created_at: datetime = Column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        doc="UTC timestamp when the job was created",
    )
    completed_at: datetime = Column(
        DateTime,
        nullable=True,
        doc="UTC timestamp when the job reached a terminal state",
    )

    # ------------------------------------------------------------------
    # Results
    # ------------------------------------------------------------------
    report_data: dict = Column(
        JSON,
        nullable=True,
        doc="Full QA report produced by the agent (only present when COMPLETED)",
    )
    error_message: str = Column(
        Text,
        nullable=True,
        doc="Human-readable error description (only present when FAILED)",
    )
    current_stage: int = Column(
        Integer,
        nullable=True,
        default=0,
        doc="Current running stage (1-4)",
    )

    def __repr__(self) -> str:
        return f"<TestJob id={self.id} url={self.url!r} status={self.status}>"
