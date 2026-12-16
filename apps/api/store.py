"""SQLAlchemy 2 Core storage for users, sessions, saved matters, feedback, ingestion runs, and DPDP audit logs."""

from __future__ import annotations

import hashlib
import hmac
import secrets
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Integer,
    LargeBinary,
    MetaData,
    String,
    Table,
    Text,
    create_engine,
    delete,
    desc,
    insert,
    select,
    update,
)
from sqlalchemy.engine import Engine

api_metadata = MetaData()

api_users = Table(
    "api_users",
    api_metadata,
    Column("username", String(80), primary_key=True),
    Column("email", String(160), nullable=False),
    Column("password_hash", LargeBinary, nullable=False),
    Column("password_salt", LargeBinary, nullable=False),
    Column("role", String(16), nullable=False, default="user"),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

case_sessions = Table(
    "case_sessions",
    api_metadata,
    Column("session_id", String(36), primary_key=True),
    Column("owner", String(80), nullable=False, index=True),
    Column("title", String(200), nullable=False),
    Column("agent_role", String(32), nullable=False, default="legal_research"),
    Column("language", String(8), nullable=False, default="en"),
    Column("messages", JSON, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
)

saved_matters = Table(
    "saved_matters",
    api_metadata,
    Column("matter_id", String(36), primary_key=True),
    Column("owner", String(80), nullable=False, index=True),
    Column("title", String(200), nullable=False),
    Column("category", String(64), nullable=False),
    Column("notes", Text, nullable=False, default=""),
    Column("citations", JSON, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

feedback_items = Table(
    "feedback_items",
    api_metadata,
    Column("feedback_id", String(36), primary_key=True),
    Column("owner", String(80), nullable=False),
    Column("query", Text, nullable=False),
    Column("answer_excerpt", Text, nullable=False, default=""),
    Column("rating", String(8), nullable=False),
    Column("comment", Text, nullable=False, default=""),
    Column("promoted_to_eval", Boolean, nullable=False, default=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

ingestion_runs = Table(
    "ingestion_runs",
    api_metadata,
    Column("run_id", String(36), primary_key=True),
    Column("corpus_version", String(64), nullable=False),
    Column("docs_processed", Integer, nullable=False),
    Column("chunks_indexed", Integer, nullable=False),
    Column("status", String(24), nullable=False),
    Column("started_at", DateTime(timezone=True), nullable=False),
    Column("finished_at", DateTime(timezone=True), nullable=False),
)

audit_logs = Table(
    "audit_logs",
    api_metadata,
    Column("log_id", String(36), primary_key=True),
    Column("actor", String(80), nullable=False),
    Column("action", String(64), nullable=False),
    Column("resource", String(128), nullable=False),
    Column("ip_address", String(64), nullable=False, default=""),
    Column("created_at", DateTime(timezone=True), nullable=False),
)


def _now() -> datetime:
    return datetime.now(UTC)


def _hash_password(password: str, salt: bytes) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120_000)


class PlatformStore:
    def __init__(self, database_url: str) -> None:
        url = database_url.replace("postgres://", "postgresql://", 1)
        if url.startswith("sqlite:///"):
            db_path = Path(url.replace("sqlite:///", "", 1))
            db_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            self.engine: Engine = create_engine(url, future=True)
            api_metadata.create_all(self.engine)
            self._seed_initial_ingestion_run()
        except Exception:
            fallback_path = Path("data/processed/nyayaai_v2.db")
            fallback_path.parent.mkdir(parents=True, exist_ok=True)
            self.engine = create_engine(f"sqlite:///{fallback_path.as_posix()}", future=True)
            api_metadata.create_all(self.engine)
            self._seed_initial_ingestion_run()

    def _seed_initial_ingestion_run(self) -> None:
        with self.engine.begin() as conn:
            existing = conn.execute(select(ingestion_runs.c.run_id).limit(1)).first()
            if existing is None:
                now = _now()
                conn.execute(
                    insert(ingestion_runs).values(
                        run_id=str(uuid.uuid4()),
                        corpus_version="2024.07-bns-v1",
                        docs_processed=56,
                        chunks_indexed=56,
                        status="completed",
                        started_at=now,
                        finished_at=now,
                    )
                )

    def create_user(self, username: str, email: str, password: str, role: str = "user") -> dict[str, Any]:
        salt = secrets.token_bytes(16)
        pw_hash = _hash_password(password, salt)
        now = _now()
        with self.engine.begin() as conn:
            exists = conn.execute(select(api_users.c.username).where(api_users.c.username == username)).first()
            if exists:
                raise ValueError("Username already exists")
            conn.execute(
                insert(api_users).values(
                    username=username,
                    email=email,
                    password_hash=pw_hash,
                    password_salt=salt,
                    role=role,
                    created_at=now,
                )
            )
        return {"username": username, "email": email, "role": role, "created_at": now.isoformat()}

    def authenticate_user(self, username: str, password: str) -> dict[str, Any] | None:
        with self.engine.connect() as conn:
            row = conn.execute(select(api_users).where(api_users.c.username == username)).mappings().first()
            if row is None:
                return None
            expected = _hash_password(password, row["password_salt"])
            if not hmac.compare_digest(expected, row["password_hash"]):
                return None
            return {"username": row["username"], "email": row["email"], "role": row["role"]}

    def log_audit(self, actor: str, action: str, resource: str, ip_address: str = "") -> None:
        with self.engine.begin() as conn:
            conn.execute(
                insert(audit_logs).values(
                    log_id=str(uuid.uuid4()),
                    actor=actor,
                    action=action,
                    resource=resource,
                    ip_address=ip_address,
                    created_at=_now(),
                )
            )

    def save_session(
        self, owner: str, title: str, agent_role: str, language: str, messages: list[dict[str, Any]], session_id: str | None = None
    ) -> dict[str, Any]:
        sid = session_id or str(uuid.uuid4())
        now = _now()
        with self.engine.begin() as conn:
            existing = conn.execute(select(case_sessions.c.session_id).where(case_sessions.c.session_id == sid)).first()
            if existing:
                conn.execute(
                    update(case_sessions)
                    .where(case_sessions.c.session_id == sid, case_sessions.c.owner == owner)
                    .values(title=title, agent_role=agent_role, language=language, messages=messages, updated_at=now)
                )
            else:
                conn.execute(
                    insert(case_sessions).values(
                        session_id=sid,
                        owner=owner,
                        title=title,
                        agent_role=agent_role,
                        language=language,
                        messages=messages,
                        created_at=now,
                        updated_at=now,
                    )
                )
        return {"session_id": sid, "owner": owner, "title": title, "agent_role": agent_role, "language": language, "updated_at": now.isoformat()}

    def list_sessions(self, owner: str) -> list[dict[str, Any]]:
        with self.engine.connect() as conn:
            rows = conn.execute(
                select(case_sessions).where(case_sessions.c.owner == owner).order_by(desc(case_sessions.c.updated_at)).limit(50)
            ).mappings().all()
            return [
                {
                    "session_id": r["session_id"],
                    "title": r["title"],
                    "agent_role": r["agent_role"],
                    "language": r["language"],
                    "message_count": len(r["messages"] or []),
                    "messages": r["messages"],
                    "updated_at": r["updated_at"].isoformat() if r["updated_at"] else "",
                }
                for r in rows
            ]

    def create_matter(self, owner: str, title: str, category: str, notes: str, citations: list[str]) -> dict[str, Any]:
        mid = str(uuid.uuid4())
        now = _now()
        with self.engine.begin() as conn:
            conn.execute(
                insert(saved_matters).values(
                    matter_id=mid,
                    owner=owner,
                    title=title,
                    category=category,
                    notes=notes,
                    citations=citations,
                    created_at=now,
                )
            )
        return {"matter_id": mid, "title": title, "category": category, "notes": notes, "citations": citations, "created_at": now.isoformat()}

    def list_matters(self, owner: str) -> list[dict[str, Any]]:
        with self.engine.connect() as conn:
            rows = conn.execute(
                select(saved_matters).where(saved_matters.c.owner == owner).order_by(desc(saved_matters.c.created_at))
            ).mappings().all()
            return [
                {
                    "matter_id": r["matter_id"],
                    "title": r["title"],
                    "category": r["category"],
                    "notes": r["notes"],
                    "citations": r["citations"],
                    "created_at": r["created_at"].isoformat() if r["created_at"] else "",
                }
                for r in rows
            ]

    def add_feedback(self, owner: str, query: str, answer_excerpt: str, rating: str, comment: str = "") -> dict[str, Any]:
        fid = str(uuid.uuid4())
        now = _now()
        with self.engine.begin() as conn:
            conn.execute(
                insert(feedback_items).values(
                    feedback_id=fid,
                    owner=owner,
                    query=query,
                    answer_excerpt=answer_excerpt[:400],
                    rating=rating,
                    comment=comment,
                    promoted_to_eval=False,
                    created_at=now,
                )
            )
        return {"feedback_id": fid, "rating": rating, "comment": comment, "promoted_to_eval": False, "created_at": now.isoformat()}

    def list_feedback(self, limit: int = 50) -> list[dict[str, Any]]:
        with self.engine.connect() as conn:
            rows = conn.execute(
                select(feedback_items).order_by(desc(feedback_items.c.created_at)).limit(limit)
            ).mappings().all()
            return [
                {
                    "feedback_id": r["feedback_id"],
                    "owner": r["owner"],
                    "query": r["query"],
                    "answer_excerpt": r["answer_excerpt"],
                    "rating": r["rating"],
                    "comment": r["comment"],
                    "promoted_to_eval": r["promoted_to_eval"],
                    "created_at": r["created_at"].isoformat() if r["created_at"] else "",
                }
                for r in rows
            ]

    def mark_feedback_promoted(self, feedback_id: str) -> dict[str, Any] | None:
        with self.engine.begin() as conn:
            row = conn.execute(select(feedback_items).where(feedback_items.c.feedback_id == feedback_id)).mappings().first()
            if row is None:
                return None
            conn.execute(
                update(feedback_items).where(feedback_items.c.feedback_id == feedback_id).values(promoted_to_eval=True)
            )
            return dict(row)

    def record_ingestion_run(self, corpus_version: str, docs_processed: int, chunks_indexed: int, status: str = "completed") -> dict[str, Any]:
        rid = str(uuid.uuid4())
        now = _now()
        with self.engine.begin() as conn:
            conn.execute(
                insert(ingestion_runs).values(
                    run_id=rid,
                    corpus_version=corpus_version,
                    docs_processed=docs_processed,
                    chunks_indexed=chunks_indexed,
                    status=status,
                    started_at=now,
                    finished_at=now,
                )
            )
        return {"run_id": rid, "corpus_version": corpus_version, "docs_processed": docs_processed, "chunks_indexed": chunks_indexed, "status": status}

    def list_ingestion_runs(self, limit: int = 20) -> list[dict[str, Any]]:
        with self.engine.connect() as conn:
            rows = conn.execute(
                select(ingestion_runs).order_by(desc(ingestion_runs.c.finished_at)).limit(limit)
            ).mappings().all()
            return [
                {
                    "run_id": r["run_id"],
                    "corpus_version": r["corpus_version"],
                    "docs_processed": r["docs_processed"],
                    "chunks_indexed": r["chunks_indexed"],
                    "status": r["status"],
                    "finished_at": r["finished_at"].isoformat() if r["finished_at"] else "",
                }
                for r in rows
            ]

    def export_user_data(self, owner: str) -> dict[str, Any]:
        return {
            "owner": owner,
            "sessions": self.list_sessions(owner),
            "saved_matters": self.list_matters(owner),
        }

    def erase_user_data(self, owner: str) -> dict[str, int]:
        with self.engine.begin() as conn:
            s_del = conn.execute(delete(case_sessions).where(case_sessions.c.owner == owner)).rowcount
            m_del = conn.execute(delete(saved_matters).where(saved_matters.c.owner == owner)).rowcount
        return {"sessions_deleted": int(s_del or 0), "matters_deleted": int(m_del or 0)}
