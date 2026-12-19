"""Persistência local com consultas parametrizadas e trilha sem o relato bruto."""

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


class Storage:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with self.connect() as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS cases (id TEXT PRIMARY KEY, created TEXT NOT NULL, status TEXT NOT NULL, payload TEXT NOT NULL)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS events (seq INTEGER PRIMARY KEY, case_id TEXT NOT NULL, created TEXT NOT NULL, stage TEXT NOT NULL, detail TEXT NOT NULL)"
            )

    def connect(self):
        return sqlite3.connect(self.path, timeout=30)

    def save(self, case_id: str, state: dict):
        """Uma retomada atualiza o atendimento, sem duplicar registros."""
        with self.connect() as db:
            db.execute(
                "INSERT INTO cases VALUES (?, ?, ?, ?) ON CONFLICT(id) DO UPDATE SET status=excluded.status, payload=excluded.payload",
                (
                    case_id,
                    datetime.now(timezone.utc).isoformat(),
                    state.get("status", "pendente"),
                    json.dumps(state, ensure_ascii=False),
                ),
            )

    def event(self, case_id: str, stage: str, detail: str):
        """Registro apenas metadados técnicos, nunca prompt, chave ou texto livre do atendimento."""
        with self.connect() as db:
            db.execute(
                "INSERT INTO events(case_id, created, stage, detail) VALUES (?, ?, ?, ?)",
                (case_id, datetime.now(timezone.utc).isoformat(), stage, detail),
            )

    def get(self, case_id: str) -> dict:
        with self.connect() as db:
            row = db.execute("SELECT payload FROM cases WHERE id=?", (case_id,)).fetchone()
        if row is None:
            raise KeyError("Atendimento não encontrado.")
        return json.loads(row[0])

    def list_cases(self) -> list[dict]:
        with self.connect() as db:
            rows = db.execute(
                "SELECT id, created, status FROM cases ORDER BY created DESC"
            ).fetchall()
        return [dict(zip(["id", "created", "status"], row, strict=True)) for row in rows]

    def events(self, case_id: str) -> list[dict]:
        with self.connect() as db:
            rows = db.execute(
                "SELECT created, stage, detail FROM events WHERE case_id=? ORDER BY seq", (case_id,)
            ).fetchall()
        return [dict(zip(["created", "stage", "detail"], row, strict=True)) for row in rows]
