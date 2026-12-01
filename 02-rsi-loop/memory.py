
"""Transactional SQLite memory and an explicit local human approval gate."""

from contextlib import closing, contextmanager
import hashlib
import json
from pathlib import Path
import re
import sqlite3

from ..providers import ChoiceModel, MockModel
from .contracts import canonical, checked
from .roles import Architect, Builder, Evaluator, Improver, Reviewer


class GateError(ValueError):
    pass


class ImprovementLoop:
    def __init__(self, path: Path, model: ChoiceModel | None = None):
        self.path = path
        self.model = model if model is not None else MockModel()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.transaction() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS policy (
                singleton INTEGER PRIMARY KEY CHECK(singleton=1), name TEXT NOT NULL, revision INTEGER NOT NULL
            )""")
            db.execute("INSERT OR IGNORE INTO policy VALUES (1, 'broad', 0)")
            db.execute("CREATE TABLE IF NOT EXISTS runs (id INTEGER PRIMARY KEY, payload TEXT NOT NULL)")
            db.execute("""CREATE TABLE IF NOT EXISTS proposals (
                digest TEXT PRIMARY KEY, payload TEXT NOT NULL, approved_by TEXT, applied INTEGER NOT NULL DEFAULT 0
            )""")

    @contextmanager
    def transaction(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            yield db

    @staticmethod
    def _policy(db: sqlite3.Connection) -> dict:
        name, revision = db.execute("SELECT name, revision FROM policy WHERE singleton=1").fetchone()
        return {"name": name, "revision": revision}

    def loop_a(self) -> dict:
        with self.transaction() as db:
            policy = self._policy(db)
            plan = Architect().plan(policy["name"], policy["revision"])
            candidate = Builder().build(plan)
            review = Reviewer().review(candidate, plan)
            evaluation = Evaluator().compare(candidate) if review["accepted"] else None
            run = {"plan": plan, "candidate": candidate, "review": review, "evaluation": evaluation}
            run_id = db.execute("INSERT INTO runs(payload) VALUES (?)", (canonical(run),)).lastrowid
        return {"run_id": run_id, **run}

    def propose(self) -> dict:
        with self.transaction() as db:
            row = db.execute("SELECT id, payload FROM runs ORDER BY id DESC LIMIT 1").fetchone()
            if row is None:
                raise GateError("Run Loop A before requesting an improvement.")
            run = json.loads(row[1])
            policy = self._policy(db)
            if run["plan"]["policy_revision"] != policy["revision"]:
                raise GateError("Run Loop A with the current policy first.")
            if run["evaluation"] is None:
                raise GateError("Review must pass before requesting an improvement.")
        proposal = Improver().propose(row[0], run, self.model)
        if proposal is None:
            raise GateError("No supported process change meets the proposal criteria.")
        payload = canonical(proposal)
        digest = hashlib.sha256(payload.encode()).hexdigest()
        with self.transaction() as db:
            self._require_current(db, proposal)
            db.execute("INSERT OR IGNORE INTO proposals(digest, payload) VALUES (?, ?)", (digest, payload))
            approved_by, applied = db.execute(
                "SELECT approved_by, applied FROM proposals WHERE digest=?", (digest,)
            ).fetchone()
        return {"digest": digest, "status": "applied" if applied else "approved" if approved_by else "pending", **proposal}

    @staticmethod
    def _load(db: sqlite3.Connection, digest: str) -> tuple[dict, str | None, bool]:
        row = db.execute("SELECT payload, approved_by, applied FROM proposals WHERE digest=?", (digest,)).fetchone()
        if row is None or hashlib.sha256(row[0].encode()).hexdigest() != digest:
            raise GateError("Proposal digest does not match persistent memory.")
        return checked("proposal", json.loads(row[0])), row[1], bool(row[2])

    def _require_current(self, db: sqlite3.Connection, proposal: dict) -> None:
        if self._policy(db) != {"name": proposal["from_policy"], "revision": proposal["from_revision"]}:
            raise GateError("Proposal is stale. Generate a new comparison.")

    def approve(self, digest: str, reviewer: str) -> dict:
        reviewer = reviewer.strip()
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ._-]{0,79}", reviewer):
            raise GateError("Provide a local reviewer name.")
        with self.transaction() as db:
            proposal, approved, applied = self._load(db, digest)
            if applied or (approved is not None and approved != reviewer):
                raise GateError("Proposal already has a recorded decision.")
            self._require_current(db, proposal)
            db.execute("UPDATE proposals SET approved_by=? WHERE digest=?", (reviewer, digest))
        return {"digest": digest, "approved_by": reviewer, "status": "approved"}

    def apply(self, digest: str) -> dict:
        with self.transaction() as db:
            proposal, approved, applied = self._load(db, digest)
            if applied:
                raise GateError("Proposal has already been applied.")
            if approved is None:
                raise GateError("Explicit human approval is required.")
            self._require_current(db, proposal)
            db.execute("UPDATE policy SET name=?, revision=revision+1 WHERE singleton=1", (proposal["to_policy"],))
            db.execute("UPDATE proposals SET applied=1 WHERE digest=?", (digest,))
            return {"digest": digest, "status": "applied", "policy": self._policy(db)}

    def status(self) -> dict:
        with self.transaction() as db:
            return {
                "policy": self._policy(db),
                "runs": db.execute("SELECT COUNT(*) FROM runs").fetchone()[0],
                "proposals": [
                    {"digest": digest, "approved_by": reviewer, "applied": bool(applied)}
                    for digest, reviewer, applied in db.execute(
                        "SELECT digest, approved_by, applied FROM proposals ORDER BY rowid"
                    )
                ],
            }
