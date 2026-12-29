"""SQLite data layer for StudyFlow."""
from __future__ import annotations
import os
import sqlite3
from contextlib import contextmanager
from datetime import date
from pathlib import Path

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS subjects (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 name TEXT NOT NULL UNIQUE,
 color TEXT NOT NULL DEFAULT '#64748b',
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS tasks (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 title TEXT NOT NULL,
 subject_id INTEGER REFERENCES subjects(id) ON DELETE SET NULL,
 due_date TEXT,
 priority TEXT NOT NULL DEFAULT 'normal' CHECK(priority IN ('low','normal','high')),
 completed INTEGER NOT NULL DEFAULT 0 CHECK(completed IN (0,1)),
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS exams (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 title TEXT NOT NULL,
 subject_id INTEGER REFERENCES subjects(id) ON DELETE SET NULL,
 exam_date TEXT NOT NULL,
 notes TEXT,
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS study_sessions (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 subject_id INTEGER REFERENCES subjects(id) ON DELETE SET NULL,
 minutes INTEGER NOT NULL CHECK(minutes BETWEEN 1 AND 1440),
 note TEXT NOT NULL DEFAULT '',
 studied_on TEXT NOT NULL,
 created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
"""

def database_path() -> Path:
    configured = os.environ.get("STUDYFLOW_DB")
    return Path(configured).expanduser() if configured else Path.home()/".studyflow"/"studyflow.db"

class StudyFlowDB:
    def __init__(self, path: str | Path | None = None):
        self.path = Path(path) if path else database_path()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript(SCHEMA)

    @contextmanager
    def connect(self):
        """Yield a configured connection and always close it after use."""
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys=ON")
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def valid_date(value: str | None, required: bool = False):
        if not value:
            if required:
                raise ValueError("A date is required.")
            return None
        try:
            return date.fromisoformat(value).isoformat()
        except (TypeError, ValueError):
            raise ValueError("Use a valid date in YYYY-MM-DD format.") from None

    def dashboard(self):
        with self.connect() as db:
            subjects=[dict(r) for r in db.execute("SELECT * FROM subjects ORDER BY name COLLATE NOCASE")]
            tasks=[dict(r) for r in db.execute("""
                SELECT t.*,s.name AS subject_name FROM tasks t
                LEFT JOIN subjects s ON s.id=t.subject_id
                ORDER BY t.completed, t.due_date IS NULL, t.due_date, t.created_at DESC
            """)]
            exams=[dict(r) for r in db.execute("""
                SELECT e.*,s.name AS subject_name FROM exams e
                LEFT JOIN subjects s ON s.id=e.subject_id ORDER BY e.exam_date
            """)]
            sessions=[dict(r) for r in db.execute("""
                SELECT ss.*,s.name AS subject_name FROM study_sessions ss
                LEFT JOIN subjects s ON s.id=ss.subject_id
                ORDER BY ss.studied_on DESC,ss.id DESC LIMIT 12
            """)]
            totals=dict(db.execute("""
                SELECT COUNT(*) AS total,
                COALESCE(SUM(completed=0),0) AS pending,
                COALESCE(SUM(completed=1),0) AS completed FROM tasks
            """).fetchone())
            minutes=db.execute("SELECT COALESCE(SUM(minutes),0) FROM study_sessions").fetchone()[0]
        return {"subjects":subjects,"tasks":tasks,"exams":exams,"sessions":sessions,
                "task_totals":totals,"study_minutes":minutes}

    def add_subject(self,name,color="#64748b"):
        name=(name or "").strip()
        if not name or len(name)>80:
            raise ValueError("Subject name must be between 1 and 80 characters.")
        if not (isinstance(color,str) and len(color)==7 and color[0]=="#" and
                all(c in "0123456789abcdefABCDEF" for c in color[1:])):
            raise ValueError("Choose a valid hex colour.")
        with self.connect() as db:
            cur=db.execute("INSERT INTO subjects(name,color) VALUES(?,?)",(name,color))
            return cur.lastrowid

    def add_task(self,title,subject_id=None,due_date=None,priority="normal"):
        title=(title or "").strip()
        if not title or len(title)>160:
            raise ValueError("Task title must be between 1 and 160 characters.")
        if priority not in {"low","normal","high"}:
            raise ValueError("Priority must be low, normal or high.")
        due_date=self.valid_date(due_date)
        with self.connect() as db:
            cur=db.execute("INSERT INTO tasks(title,subject_id,due_date,priority) VALUES(?,?,?,?)",
                           (title,subject_id or None,due_date,priority))
            return cur.lastrowid

    def complete_task(self,task_id,completed=True):
        with self.connect() as db:
            cur=db.execute("UPDATE tasks SET completed=? WHERE id=?",(int(bool(completed)),task_id))
            return cur.rowcount>0

    def delete_task(self,task_id):
        with self.connect() as db:
            cur=db.execute("DELETE FROM tasks WHERE id=?",(task_id,))
            return cur.rowcount>0

    def add_exam(self,title,exam_date,subject_id=None,notes=""):
        title=(title or "").strip()
        if not title or len(title)>160:
            raise ValueError("Exam title must be between 1 and 160 characters.")
        exam_date=self.valid_date(exam_date,True)
        with self.connect() as db:
            cur=db.execute("INSERT INTO exams(title,subject_id,exam_date,notes) VALUES(?,?,?,?)",
                           (title,subject_id or None,exam_date,(notes or "").strip()[:1000]))
            return cur.lastrowid

    def add_session(self,minutes,subject_id=None,note="",studied_on=None):
        try:
            minutes=int(minutes)
        except (TypeError,ValueError):
            raise ValueError("Study duration must be a whole number of minutes.") from None
        if not 1<=minutes<=1440:
            raise ValueError("Study duration must be between 1 and 1440 minutes.")
        studied_on=self.valid_date(studied_on or date.today().isoformat(),True)
        with self.connect() as db:
            cur=db.execute("INSERT INTO study_sessions(subject_id,minutes,note,studied_on) VALUES(?,?,?,?)",
                           (subject_id or None,minutes,(note or "").strip()[:500],studied_on))
            return cur.lastrowid
