CREATE TABLE users (
    user_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL UNIQUE
);

CREATE TABLE exercise (
    exercise_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    exercise_name   TEXT NOT NULL,
    category        TEXT,
    muscle_group    TEXT
);

CREATE TABLE workout_session (
    session_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         INTEGER NOT NULL,
    session_date    TEXT NOT NULL,
    notes           TEXT,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE TABLE session_exercise (
    session_exercise_id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id          INTEGER NOT NULL,
    exercise_id         INTEGER NOT NULL,
    FOREIGN KEY (session_id) REFERENCES workout_session(session_id),
    FOREIGN KEY (exercise_id) REFERENCES exercise(exercise_id)
);

CREATE TABLE sets (
    set_id              INTEGER PRIMARY KEY AUTOINCREMENT,
    session_exercise_id INTEGER NOT NULL,
    set_number          INTEGER NOT NULL,
    reps                INTEGER,
    weight              REAL,
    FOREIGN KEY (session_exercise_id) REFERENCES session_exercise(session_exercise_id)
);
