import sqlite3
import os

# Tables allowed for the generic "view raw data" tool. SQL placeholders (?)
# only work for values, never for table/column names, so table names can't
# be parameterised the normal way - instead we check the requested name
# against this fixed list before ever putting it in a query string. Since
# the name is guaranteed to be one of these five, building the query with
# an f-string here is safe (same idea as the placeholder rule elsewhere in
# this file, just applied to identifiers instead of values).
ALLOWED_TABLES = ["users", "exercise", "workout_session", "session_exercise", "sets"]


# Absolute path, anchored to this file's own folder - a relative path here
# would silently create/open a DIFFERENT (and empty) workout_tracker.db
# depending on which directory a script happens to be launched from
# (this actually happened while testing login_page.py from a subfolder).
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "workout_tracker.db")

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    # SQLite ignores FOREIGN KEY constraints by default (unlike MySQL/Postgres) -
    # this pragma must be set on every connection or bad references (e.g. a
    # session_exercise pointing at a non-existent exercise_id) get inserted silently.
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

class DuplicateUserError(ValueError):
    """Raised when add_user() is asked to create a name that already exists."""
    pass


def add_user(name):
    conn = get_connection()
    try:
        cur = conn.execute("INSERT INTO users (name) VALUES (?)", (name,))
        conn.commit()
        user_id = cur.lastrowid
        return user_id
    except sqlite3.IntegrityError:
        # Raised by the UNIQUE index on users.name (see schema.sql) when a
        # name that already exists is inserted again - re-raised as a
        # friendlier, app-specific error so app.py can show a clear message
        # instead of an unhandled database exception reaching the user.
        raise DuplicateUserError(f'A user named "{name}" already exists.')
    finally:
        conn.close()

def list_users():
    conn = get_connection()
    rows = conn.execute("SELECT user_id, name FROM users").fetchall()
    conn.close()
    return rows

def list_exercises():
    conn = get_connection()
    rows = conn.execute(
        "SELECT exercise_id, exercise_name, category, muscle_group FROM exercise"
    ).fetchall()
    conn.close()
    return rows

def start_session(user_id, session_date, notes=""):
    conn = get_connection()
    cur = conn.execute(
        "INSERT INTO workout_session (user_id, session_date, notes) VALUES (?, ?, ?)",
        (user_id, session_date, notes)
    )
    conn.commit()
    session_id = cur.lastrowid
    conn.close()
    return session_id

def add_exercise_to_session(session_id, exercise_id):
    conn = get_connection()
    cur = conn.execute(
        "INSERT INTO session_exercise (session_id, exercise_id) VALUES (?, ?)",
        (session_id, exercise_id)
    )
    conn.commit()
    session_exercise_id = cur.lastrowid
    conn.close()
    return session_exercise_id

def log_set(session_exercise_id, set_number, reps, weight):
    conn = get_connection()
    conn.execute(
        "INSERT INTO sets (session_exercise_id, set_number, reps, weight) VALUES (?, ?, ?, ?)",
        (session_exercise_id, set_number, reps, weight)
    )
    conn.commit()
    conn.close()

def get_sessions(user_id):
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT session_id, session_date, notes
        FROM workout_session
        WHERE user_id = ?
        ORDER BY session_date DESC, session_id DESC
        """,
        (user_id,)
    ).fetchall()
    conn.close()
    return rows

def get_session_sets(session_id):
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT e.exercise_name, s.set_number, s.reps, s.weight
        FROM session_exercise se
        JOIN exercise e ON e.exercise_id = se.exercise_id
        JOIN sets s ON s.session_exercise_id = se.session_exercise_id
        WHERE se.session_id = ?
        ORDER BY se.session_exercise_id, s.set_number
        """,
        (session_id,)
    ).fetchall()
    conn.close()
    return rows

def update_session_notes(session_id, notes):
    conn = get_connection()
    conn.execute(
        "UPDATE workout_session SET notes = ? WHERE session_id = ?",
        (notes, session_id)
    )
    conn.commit()
    conn.close()

def delete_set(set_id):
    conn = get_connection()
    conn.execute("DELETE FROM sets WHERE set_id = ?", (set_id,))
    conn.commit()
    conn.close()

def delete_session(session_id):
    conn = get_connection()
    # No ON DELETE CASCADE in schema.sql, so children have to go first -
    # sets reference session_exercise, which references workout_session.
    conn.execute(
        """
        DELETE FROM sets
        WHERE session_exercise_id IN (
            SELECT session_exercise_id FROM session_exercise WHERE session_id = ?
        )
        """,
        (session_id,)
    )
    conn.execute("DELETE FROM session_exercise WHERE session_id = ?", (session_id,))
    conn.execute("DELETE FROM workout_session WHERE session_id = ?", (session_id,))
    conn.commit()
    conn.close()

def get_session_history(user_id):
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT ws.session_date, e.exercise_name, s.set_number, s.reps, s.weight
        FROM workout_session ws
        JOIN session_exercise se ON se.session_id = ws.session_id
        JOIN exercise e ON e.exercise_id = se.exercise_id
        JOIN sets s ON s.session_exercise_id = se.session_exercise_id
        WHERE ws.user_id = ?
        ORDER BY ws.session_date, se.session_exercise_id, s.set_number
        """,
        (user_id,)
    ).fetchall()
    conn.close()
    return rows

def get_exercise_progress(user_id, exercise_id):
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT ws.session_date, s.set_number, s.reps, s.weight
        FROM workout_session ws
        JOIN session_exercise se ON se.session_id = ws.session_id
        JOIN sets s ON s.session_exercise_id = se.session_exercise_id
        WHERE ws.user_id = ? AND se.exercise_id = ?
        ORDER BY ws.session_date, s.set_number
        """,
        (user_id, exercise_id)
    ).fetchall()
    conn.close()
    return rows


def get_max_load_per_exercise(user_id):
    # Personal best per exercise: the heaviest weight ever logged, across
    # every session, for each exercise this user has actually performed.
    # max_reps is returned alongside for bodyweight exercises (Push-Up,
    # Pull-Up, Plank, ...) where weight is always 0 and "max load" would be
    # a meaningless 0kg - same bodyweight-fallback idea as the Statistics tab.
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT e.exercise_name,
               MAX(s.weight) AS max_weight,
               MAX(s.reps) AS max_reps
        FROM workout_session ws
        JOIN session_exercise se ON se.session_id = ws.session_id
        JOIN exercise e ON e.exercise_id = se.exercise_id
        JOIN sets s ON s.session_exercise_id = se.session_exercise_id
        WHERE ws.user_id = ?
        GROUP BY e.exercise_id
        ORDER BY e.exercise_name
        """,
        (user_id,)
    ).fetchall()
    conn.close()
    return rows

def get_statistics(user_id):
    # Aggregates each exercise-within-a-session block into totals for the
    # statistics report. total_volume = SUM(reps * weight); for bodyweight
    # exercises (no weight ever logged, e.g. push-ups) that sum is always 0,
    # which would be a misleading "0 volume" rather than genuinely no data -
    # max_weight is returned alongside so the caller can detect that case
    # and fall back to reporting total_reps instead.
    conn = get_connection()
    rows = conn.execute(
        """
        SELECT ws.session_date,
               e.exercise_name,
               SUM(s.reps) AS total_reps,
               SUM(s.reps * s.weight) AS total_volume,
               MAX(s.weight) AS max_weight
        FROM workout_session ws
        JOIN session_exercise se ON se.session_id = ws.session_id
        JOIN exercise e ON e.exercise_id = se.exercise_id
        JOIN sets s ON s.session_exercise_id = se.session_exercise_id
        WHERE ws.user_id = ?
        GROUP BY se.session_exercise_id
        ORDER BY ws.session_date, e.exercise_name
        """,
        (user_id,)
    ).fetchall()
    conn.close()
    return rows


def get_all_rows(table_name):
    if table_name not in ALLOWED_TABLES:
        raise ValueError(f"Unknown table: {table_name}")
    conn = get_connection()
    cursor = conn.execute(f"SELECT * FROM {table_name}")
    columns = [description[0] for description in cursor.description]
    rows = cursor.fetchall()
    conn.close()
    return columns, rows
