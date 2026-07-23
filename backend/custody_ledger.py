"""
Local chain-of-custody ledger backed by SQLite.

Stands in for the Supabase-based "Immutable Custody Ledger" in the full
ForensiChain AI architecture: same responsibilities (SHA-256 hash on
ingest, append-only custody events, tamper detection on re-verify), just
persisted locally instead of to a managed Postgres instance. Swapping the
storage layer for Supabase later only requires replacing the sqlite3 calls
in this file — the function signatures can stay the same.
"""

import hashlib
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "custody_ledger.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS evidence_metadata (
    evidence_id     TEXT PRIMARY KEY,
    file_name       TEXT NOT NULL,
    file_size_bytes INTEGER NOT NULL,
    sha256_hash     TEXT NOT NULL,
    uploaded_at     TEXT NOT NULL,
    investigator    TEXT NOT NULL,
    description     TEXT
);

CREATE TABLE IF NOT EXISTS custody_events (
    event_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    evidence_id     TEXT NOT NULL,
    event_type      TEXT NOT NULL,
    actor           TEXT NOT NULL,
    timestamp       TEXT NOT NULL,
    hash_at_event   TEXT NOT NULL,
    hash_match      INTEGER NOT NULL,
    remarks         TEXT,
    FOREIGN KEY (evidence_id) REFERENCES evidence_metadata (evidence_id)
);
"""


def _connect() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(SCHEMA)
    return conn


def sha256_of_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _next_evidence_id(conn: sqlite3.Connection) -> str:
    cur = conn.execute("SELECT COUNT(*) FROM evidence_metadata")
    n = cur.fetchone()[0]
    return f"EVID-{n + 1:05d}"


@dataclass
class EvidenceRecord:
    evidence_id: str
    file_name: str
    sha256_hash: str
    uploaded_at: str


def register_evidence(
    file_name: str,
    data: bytes,
    investigator: str,
    description: str = "",
) -> EvidenceRecord:
    """Hash and register a new piece of evidence. Writes the 'Acquisition' custody event."""
    conn = _connect()
    try:
        evidence_id = _next_evidence_id(conn)
        file_hash = sha256_of_bytes(data)
        now = datetime.now(timezone.utc).isoformat()

        conn.execute(
            "INSERT INTO evidence_metadata "
            "(evidence_id, file_name, file_size_bytes, sha256_hash, uploaded_at, investigator, description) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (evidence_id, file_name, len(data), file_hash, now, investigator, description),
        )
        conn.execute(
            "INSERT INTO custody_events "
            "(evidence_id, event_type, actor, timestamp, hash_at_event, hash_match, remarks) "
            "VALUES (?, 'Acquisition', ?, ?, ?, 1, 'Initial registration')",
            (evidence_id, investigator, now, file_hash),
        )
        conn.commit()
        return EvidenceRecord(evidence_id, file_name, file_hash, now)
    finally:
        conn.close()


def verify_and_log_access(evidence_id: str, data: bytes, actor: str, remarks: str = "") -> bool:
    """Re-hash evidence bytes on access, log a custody event, and flag tampering if the hash changed."""
    conn = _connect()
    try:
        row = conn.execute(
            "SELECT sha256_hash FROM evidence_metadata WHERE evidence_id = ?", (evidence_id,)
        ).fetchone()
        if row is None:
            raise ValueError(f"Unknown evidence_id: {evidence_id}")
        original_hash = row[0]

        current_hash = sha256_of_bytes(data)
        hash_match = current_hash == original_hash
        now = datetime.now(timezone.utc).isoformat()

        conn.execute(
            "INSERT INTO custody_events "
            "(evidence_id, event_type, actor, timestamp, hash_at_event, hash_match, remarks) "
            "VALUES (?, 'Access', ?, ?, ?, ?, ?)",
            (evidence_id, actor, now, current_hash, int(hash_match), remarks),
        )
        conn.commit()
        return hash_match
    finally:
        conn.close()


def get_custody_trail(evidence_id: str) -> list[dict]:
    conn = _connect()
    try:
        rows = conn.execute(
            "SELECT event_id, event_type, actor, timestamp, hash_at_event, hash_match, remarks "
            "FROM custody_events WHERE evidence_id = ? ORDER BY timestamp ASC",
            (evidence_id,),
        ).fetchall()
        cols = ["event_id", "event_type", "actor", "timestamp", "hash_at_event", "hash_match", "remarks"]
        return [dict(zip(cols, r)) for r in rows]
    finally:
        conn.close()


def list_evidence() -> list[dict]:
    conn = _connect()
    try:
        rows = conn.execute(
            "SELECT evidence_id, file_name, file_size_bytes, sha256_hash, uploaded_at, investigator, description "
            "FROM evidence_metadata ORDER BY uploaded_at DESC"
        ).fetchall()
        cols = ["evidence_id", "file_name", "file_size_bytes", "sha256_hash", "uploaded_at", "investigator", "description"]
        return [dict(zip(cols, r)) for r in rows]
    finally:
        conn.close()
