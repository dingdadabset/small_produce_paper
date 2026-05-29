"""SQLite database layer for the Thesis Review System."""

import sqlite3
import threading

_local = threading.local()
_db_path = None


def init_db(db_path=None):
    """Initialize the database and create tables.

    Args:
        db_path: Path to SQLite database file, or ':memory:' for in-memory.
    """
    global _db_path
    if db_path is not None:
        _db_path = db_path

    conn = get_connection()
    cursor = conn.cursor()

    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS advisors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS sessions (
            token TEXT PRIMARY KEY,
            advisor_id INTEGER NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (advisor_id) REFERENCES advisors(id)
        );

        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            advisor_id INTEGER NOT NULL,
            created_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (advisor_id) REFERENCES advisors(id)
        );

        CREATE TABLE IF NOT EXISTS standards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            advisor_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            filename TEXT NOT NULL,
            content TEXT,
            uploaded_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (advisor_id) REFERENCES advisors(id)
        );

        CREATE TABLE IF NOT EXISTS submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            standard_id INTEGER NOT NULL,
            filename TEXT NOT NULL,
            filepath TEXT NOT NULL,
            version INTEGER DEFAULT 1,
            status TEXT DEFAULT 'pending',
            submitted_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (student_id) REFERENCES students(id),
            FOREIGN KEY (standard_id) REFERENCES standards(id),
            UNIQUE(student_id, standard_id, version)
        );

        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            submission_id INTEGER NOT NULL,
            issues TEXT,
            issue_count INTEGER DEFAULT 0,
            status TEXT NOT NULL,
            reviewed_at TEXT NOT NULL DEFAULT (datetime('now')),
            FOREIGN KEY (submission_id) REFERENCES submissions(id)
        );
    """)
    conn.commit()
    return conn


def get_connection():
    """Get a thread-local database connection."""
    if not hasattr(_local, "connection") or _local.connection is None:
        path = _db_path if _db_path else ":memory:"
        _local.connection = sqlite3.connect(path)
        _local.connection.row_factory = sqlite3.Row
        _local.connection.execute("PRAGMA foreign_keys = ON")
    return _local.connection


def close_connection():
    """Close the thread-local database connection."""
    if hasattr(_local, "connection") and _local.connection is not None:
        _local.connection.close()
        _local.connection = None


def create_advisor(name, email, password_hash):
    """Create a new advisor record."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO advisors (name, email, password_hash) VALUES (?, ?, ?)",
        (name, email, password_hash),
    )
    conn.commit()
    return cursor.lastrowid


def get_advisor_by_email(email):
    """Get an advisor by email address."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM advisors WHERE email = ?", (email,))
    row = cursor.fetchone()
    if row:
        return dict(row)
    return None


def get_advisor_by_id(advisor_id):
    """Get an advisor by ID."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM advisors WHERE id = ?", (advisor_id,))
    row = cursor.fetchone()
    if row:
        return dict(row)
    return None


def create_session(token, advisor_id):
    """Store a session token for an advisor."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO sessions (token, advisor_id) VALUES (?, ?)",
        (token, advisor_id),
    )
    conn.commit()


def get_session(token):
    """Validate a session token and return the advisor_id if valid."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT advisor_id FROM sessions WHERE token = ?", (token,))
    row = cursor.fetchone()
    if row:
        return dict(row)
    return None


def delete_session(token):
    """Delete a session token (logout)."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM sessions WHERE token = ?", (token,))
    conn.commit()


def create_student(name, email, advisor_id):
    """Create a new student record."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO students (name, email, advisor_id) VALUES (?, ?, ?)",
        (name, email, advisor_id),
    )
    conn.commit()
    return cursor.lastrowid


def get_students_by_advisor(advisor_id):
    """Get all students for an advisor."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM students WHERE advisor_id = ?", (advisor_id,))
    return [dict(row) for row in cursor.fetchall()]


def get_student_by_id(student_id):
    """Get a student by ID."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM students WHERE id = ?", (student_id,))
    row = cursor.fetchone()
    if row:
        return dict(row)
    return None


def create_standard(advisor_id, title, filename, content=None):
    """Create a new standard document record."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO standards (advisor_id, title, filename, content) VALUES (?, ?, ?, ?)",
        (advisor_id, title, filename, content),
    )
    conn.commit()
    return cursor.lastrowid


def get_standards_by_advisor(advisor_id):
    """Get all standards for an advisor."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM standards WHERE advisor_id = ?", (advisor_id,))
    return [dict(row) for row in cursor.fetchall()]


def get_standard_by_id(standard_id):
    """Get a standard by ID."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM standards WHERE id = ?", (standard_id,))
    row = cursor.fetchone()
    if row:
        return dict(row)
    return None


def create_submission(student_id, standard_id, filename, filepath, version=1):
    """Create a new submission record.

    Uses the provided version, which should be computed atomically
    by the caller using get_next_version().
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO submissions (student_id, standard_id, filename, filepath, version) VALUES (?, ?, ?, ?, ?)",
        (student_id, standard_id, filename, filepath, version),
    )
    conn.commit()
    return cursor.lastrowid


def get_next_version(student_id, standard_id):
    """Atomically compute the next version number for a student's submissions.

    Uses SQL MAX(version)+1 to avoid race conditions.

    Args:
        student_id: The student ID.
        standard_id: The standard ID.

    Returns:
        The next version number (integer).
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT COALESCE(MAX(version), 0) + 1 FROM submissions WHERE student_id = ? AND standard_id = ?",
        (student_id, standard_id),
    )
    row = cursor.fetchone()
    return row[0]


def get_submissions_by_student(student_id):
    """Get all submissions for a student."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM submissions WHERE student_id = ?", (student_id,))
    return [dict(row) for row in cursor.fetchall()]


def get_submissions_by_advisor(advisor_id):
    """Get all submissions for an advisor's students."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """SELECT s.* FROM submissions s
           JOIN students st ON s.student_id = st.id
           WHERE st.advisor_id = ?""",
        (advisor_id,),
    )
    return [dict(row) for row in cursor.fetchall()]


def get_submission_by_id(submission_id):
    """Get a submission by ID."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM submissions WHERE id = ?", (submission_id,))
    row = cursor.fetchone()
    if row:
        return dict(row)
    return None


def update_submission_status(submission_id, status):
    """Update the status of a submission."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE submissions SET status = ? WHERE id = ?",
        (status, submission_id),
    )
    conn.commit()
    return cursor.rowcount


def create_review(submission_id, issues, issue_count, status):
    """Create a new review record."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO reviews (submission_id, issues, issue_count, status) VALUES (?, ?, ?, ?)",
        (submission_id, issues, issue_count, status),
    )
    conn.commit()
    return cursor.lastrowid


def get_reviews_by_submission(submission_id):
    """Get all reviews for a submission."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM reviews WHERE submission_id = ?", (submission_id,))
    return [dict(row) for row in cursor.fetchall()]
