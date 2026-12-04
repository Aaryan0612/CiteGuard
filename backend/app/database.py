from __future__ import annotations

from pathlib import Path
from typing import Generator

from sqlalchemy import (
    Boolean,
    Column,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    create_engine,
    event,
    text,
)
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, relationship, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    pass


class RunRow(Base):
    __tablename__ = "runs"

    run_id = Column(String, primary_key=True)
    label = Column(String, nullable=False)
    created_at = Column(String, nullable=False)
    completed_at = Column(String, nullable=True)
    input_mode = Column(String, nullable=False)
    raw_input = Column(Text, nullable=False)
    use_llm_extraction = Column(Boolean, nullable=False, default=False)
    prompt_version = Column(String, nullable=True)
    model_id = Column(String, nullable=True)
    providers_used_json = Column(Text, nullable=False)
    processing_time_ms = Column(Integer, nullable=False, default=0)
    run_status = Column(String, nullable=False)
    stats_json = Column(Text, nullable=False)
    decision_policy_version = Column(String, nullable=False)

    references = relationship(
        "ReferenceResultRow",
        back_populates="run",
        cascade="all, delete-orphan",
        order_by="ReferenceResultRow.ref_index",
    )
    traces = relationship(
        "ProviderTraceRow",
        back_populates="run",
        cascade="all, delete-orphan",
    )

    __table_args__ = (Index("ix_runs_created_at", "created_at"),)


class ReferenceResultRow(Base):
    __tablename__ = "reference_results"

    ref_id = Column(String, primary_key=True)
    run_id = Column(String, ForeignKey("runs.run_id", ondelete="CASCADE"), nullable=False)
    ref_index = Column(Integer, nullable=False)
    raw_text = Column(Text, nullable=False)
    parsed_json = Column(Text, nullable=False)
    status = Column(String, nullable=False)
    resolution_reason = Column(String, nullable=False)
    match_strength = Column(String, nullable=False)
    match_score = Column(Float, nullable=True)
    flags_json = Column(Text, nullable=False)
    explanation = Column(Text, nullable=False)
    field_diffs_json = Column(Text, nullable=False)
    selected_candidate_id = Column(String, nullable=True)
    corrected_citations_json = Column(Text, nullable=True)
    provider_traces_json = Column(Text, nullable=False)
    human_reviewed = Column(Boolean, nullable=False, default=False)
    human_note = Column(Text, nullable=True)

    run = relationship("RunRow", back_populates="references")
    candidates = relationship(
        "CandidateRecordRow",
        back_populates="reference",
        cascade="all, delete-orphan",
        order_by="CandidateRecordRow.match_score.desc()",
    )
    review_events = relationship(
        "ReviewEventRow",
        back_populates="reference",
        cascade="all, delete-orphan",
        order_by="ReviewEventRow.created_at",
    )

    __table_args__ = (
        Index("ix_reference_results_run_id", "run_id"),
        UniqueConstraint("run_id", "ref_index", name="uq_reference_results_run_index"),
    )


class CandidateRecordRow(Base):
    __tablename__ = "candidate_records"

    candidate_id = Column(String, primary_key=True)
    ref_id = Column(
        String, ForeignKey("reference_results.ref_id", ondelete="CASCADE"), nullable=False
    )
    provider = Column(String, nullable=False)
    source_record_id = Column(String, nullable=False)
    url = Column(String, nullable=True)
    title = Column(Text, nullable=False)
    authors_json = Column(Text, nullable=False)
    year = Column(Integer, nullable=True)
    venue = Column(Text, nullable=True)
    volume = Column(String, nullable=True)
    issue = Column(String, nullable=True)
    pages = Column(String, nullable=True)
    article_number = Column(String, nullable=True)
    doi = Column(String, nullable=True)
    arxiv_id = Column(String, nullable=True)
    publication_type = Column(String, nullable=True)
    match_score = Column(Float, nullable=False, default=0.0)
    is_retracted = Column(Boolean, nullable=True)
    update_notice = Column(Text, nullable=True)
    retrieved_at = Column(String, nullable=False)
    raw_snapshot_json = Column(Text, nullable=True)

    reference = relationship("ReferenceResultRow", back_populates="candidates")

    __table_args__ = (
        Index("ix_candidate_records_ref_id", "ref_id"),
        Index("ix_candidate_records_provider_source", "provider", "source_record_id"),
    )


class ProviderTraceRow(Base):
    __tablename__ = "provider_traces"

    trace_id = Column(String, primary_key=True)
    run_id = Column(String, ForeignKey("runs.run_id", ondelete="CASCADE"), nullable=False)
    ref_id = Column(
        String, ForeignKey("reference_results.ref_id", ondelete="CASCADE"), nullable=True
    )
    provider = Column(String, nullable=False)
    status = Column(String, nullable=False)
    http_status = Column(Integer, nullable=True)
    query_summary = Column(Text, nullable=False)
    latency_ms = Column(Integer, nullable=False, default=0)
    cached = Column(Boolean, nullable=False, default=False)
    error_message = Column(Text, nullable=True)
    retrieved_count = Column(Integer, nullable=False, default=0)
    checked_at = Column(String, nullable=False)

    run = relationship("RunRow", back_populates="traces")


class ProviderCacheRow(Base):
    __tablename__ = "provider_cache"

    cache_key = Column(String, primary_key=True)
    provider = Column(String, nullable=False)
    response_json = Column(Text, nullable=False)
    fetched_at = Column(String, nullable=False)
    expires_at = Column(String, nullable=False)

    __table_args__ = (Index("ix_provider_cache_expires_at", "expires_at"),)


class ReviewEventRow(Base):
    __tablename__ = "review_events"

    review_event_id = Column(String, primary_key=True)
    ref_id = Column(
        String, ForeignKey("reference_results.ref_id", ondelete="CASCADE"), nullable=False
    )
    selected_candidate_id = Column(String, nullable=True)
    human_note = Column(Text, nullable=True)
    action = Column(String, nullable=False)
    created_at = Column(String, nullable=False)

    reference = relationship("ReferenceResultRow", back_populates="review_events")


def _configure_sqlite(engine: Engine) -> None:
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON;")
        cursor.execute("PRAGMA journal_mode=WAL;")
        cursor.execute("PRAGMA busy_timeout=5000;")
        cursor.close()


def create_db_engine(database_url: str | None = None) -> Engine:
    url = database_url or get_settings().resolved_database_url
    if url.startswith("sqlite:///"):
        db_file = url[len("sqlite:///") :]
        if db_file and db_file != ":memory:":
            Path(db_file).parent.mkdir(parents=True, exist_ok=True)
        engine = create_engine(
            url,
            connect_args={"check_same_thread": False},
            future=True,
        )
        _configure_sqlite(engine)
        return engine
    return create_engine(url, future=True)


_engine: Engine | None = None
_SessionLocal: sessionmaker[Session] | None = None


def _ensure_candidate_biblio_columns(engine: Engine) -> None:
    """Idempotently add bibliographic locator columns to existing SQLite candidate_records tables."""
    with engine.begin() as conn:
        cols = {
            row[1]
            for row in conn.execute(text("PRAGMA table_info(candidate_records)")).fetchall()
        }
        for col_name in ("volume", "issue", "pages", "article_number"):
            if col_name not in cols:
                conn.execute(text(f"ALTER TABLE candidate_records ADD COLUMN {col_name} TEXT"))


def init_db(database_url: str | None = None) -> Engine:
    global _engine, _SessionLocal
    engine = create_db_engine(database_url)
    Base.metadata.create_all(bind=engine)
    if engine.dialect.name == "sqlite":
        _ensure_candidate_biblio_columns(engine)
    _engine = engine
    _SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
    return engine


def get_session_factory() -> sessionmaker[Session]:
    global _SessionLocal
    if _SessionLocal is None:
        init_db()
    assert _SessionLocal is not None
    return _SessionLocal


def get_db() -> Generator[Session, None, None]:
    session_factory = get_session_factory()
    db = session_factory()
    try:
        yield db
    finally:
        db.close()


def check_db_health() -> bool:
    try:
        session_factory = get_session_factory()
        with session_factory() as session:
            session.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
