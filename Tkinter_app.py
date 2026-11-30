"""
Tkinter prototype - kept as simple as possible, same spirit as main.py:
plain functions, no classes, no frame/controller machinery. One Tk window
is created once; each "screen" is just a function that clears the window
and draws new widgets into it - the GUI equivalent of main.py's menu loop
calling one function per screen.

Reuses the SAME db.py data-access layer as app.py and main.py. If this
works without touching db.py at all, it's live proof of the three-layer
design claim in the IA - the interface can change without the database
code changing.

Run with: python3 Tkinter_app.py (from inside the workout_tracker folder)
"""

import tkinter as tk
from tkinter import messagebox
from datetime import datetime

import db


def clear_window(root):
    for widget in root.winfo_children():
        widget.destroy()


# ---------- Page 1: Login / Create User ----------
def show_login_screen(root):
    clear_window(root)
    root.title("Workout Tracker - Login")

    tk.Label(root, text="Workout Tracker", font=("Helvetica", 18, "bold")).pack(pady=(20, 5))
    tk.Label(root, text="Select your profile or create a new one").pack(pady=(0, 15))

    users = db.list_users()  # [(user_id, name), ...] - same call main.py and app.py use

    tk.Label(root, text="Existing users:").pack(anchor="w", padx=20)
    listbox = tk.Listbox(root, height=8, exportselection=False)
    listbox.pack(fill="x", padx=20, pady=(0, 10))
    for user_id, name in users:
        listbox.insert(tk.END, name)

    def login():
        selection = listbox.curselection()
        if not selection:
            messagebox.showwarning("No user selected", "Select a user from the list first.")
            return
        user_id, name = users[selection[0]]
        show_main_menu_screen(root, user_id, name)

    tk.Button(root, text="Login as selected user", command=login).pack(pady=(0, 20))

    tk.Label(root, text="Or create a new user:").pack(anchor="w", padx=20)
    name_entry = tk.Entry(root)
    name_entry.pack(fill="x", padx=20, pady=(0, 10))

    def create_user():
        name = name_entry.get().strip()
        if not name:
            # Same validation as the Streamlit "Create user" button.
            messagebox.showwarning("Missing name", "Please type a name before creating a user.")
            return
        try:
            db.add_user(name)
        except db.DuplicateUserError as e:
            messagebox.showwarning("Duplicate name", str(e))
            return
        show_login_screen(root)  # redraw with the new user in the list

    tk.Button(root, text="Create user", command=create_user).pack()


# ---------- Page 2: Main Menu ----------
def show_main_menu_screen(root, user_id, user_name):
    clear_window(root)
    root.title(f"Workout Tracker - {user_name}")

    tk.Label(root, text=f"Welcome, {user_name}", font=("Helvetica", 16, "bold")).pack(pady=(20, 15))

    # Same set of options as main.py's numbered menu, one button each.
    tk.Button(
        root, text="Start a new session", width=25,
        command=lambda: show_start_session_screen(root, user_id, user_name),
    ).pack(pady=5)
    tk.Button(
        root, text="View history", width=25,
        command=lambda: show_history_screen(root, user_id, user_name),
    ).pack(pady=5)
    tk.Button(
        root, text="View sessions", width=25,
        command=lambda: show_sessions_screen(root, user_id, user_name),
    ).pack(pady=5)
    tk.Button(
        root, text="Progress chart", width=25,
        command=lambda: show_progress_chart_screen(root, user_id, user_name),
    ).pack(pady=5)
    tk.Button(
        root, text="Statistics report", width=25,
        command=lambda: show_statistics_screen(root, user_id, user_name),
    ).pack(pady=5)
    tk.Button(
        root, text="Log out", width=25,
        command=lambda: show_login_screen(root),
    ).pack(pady=(20, 5))


# ---------- Page 3: Start Session ----------
def show_start_session_screen(root, user_id, user_name):
    clear_window(root)
    root.title(f"Workout Tracker - {user_name}")

    tk.Label(root, text=f"Welcome, {user_name}", font=("Helvetica", 16, "bold")).pack(pady=(20, 10))

    tk.Label(root, text="Session date (YYYY-MM-DD):").pack(anchor="w", padx=20)
    date_entry = tk.Entry(root)
    date_entry.pack(fill="x", padx=20, pady=(0, 10))

    tk.Label(root, text="Notes (optional):").pack(anchor="w", padx=20)
    notes_entry = tk.Entry(root)
    notes_entry.pack(fill="x", padx=20, pady=(0, 10))

    def start_session():
        session_date = date_entry.get().strip()
        if not session_date:
            # Same idea as main.py's run_session() - a blank date isn't valid.
            messagebox.showwarning("Missing date", "Please enter a session date.")
            return
        try:
            # main.py never checked this, but the GUI has room to catch a
            # typo before it reaches the database - same spirit as the
            # reps/weight checks in show_log_sets_screen below.
            datetime.strptime(session_date, "%Y-%m-%d")
        except ValueError:
            messagebox.showwarning(
                "Invalid date",
                "Please enter the date as YYYY-MM-DD, e.g. 2026-09-10.",
            )
            return
        notes = notes_entry.get().strip()
        session_id = db.start_session(user_id, session_date, notes)
        show_log_exercise_screen(root, user_id, user_name, session_id)

    tk.Button(root, text="Start session", command=start_session).pack(pady=10)
    tk.Button(root, text="Back", command=lambda: show_main_menu_screen(root, user_id, user_name)).pack()


# ---------- Page 4: Pick an Exercise to Log ----------
def show_log_exercise_screen(root, user_id, user_name, session_id):
    clear_window(root)
    root.title(f"Workout Tracker - Session #{session_id}")

    tk.Label(root, text="Log an exercise", font=("Helvetica", 16, "bold")).pack(pady=(20, 10))
    tk.Label(root, text="Pick an exercise for this session:").pack(anchor="w", padx=20)

    exercises = db.list_exercises()  # [(exercise_id, name, category, muscle_group), ...]

    listbox = tk.Listbox(root, height=8, exportselection=False)
    listbox.pack(fill="x", padx=20, pady=(0, 10))
    for exercise_id, name, category, muscle in exercises:
        listbox.insert(tk.END, f"{name} ({category}, {muscle})")

    def log_this_exercise():
        selection = listbox.curselection()
        if not selection:
            messagebox.showwarning("No exercise selected", "Select an exercise from the list first.")
            return
        exercise_id, name, category, muscle = exercises[selection[0]]
        session_exercise_id = db.add_exercise_to_session(session_id, exercise_id)
        show_log_sets_screen(root, user_id, user_name, session_id, session_exercise_id, name)

    tk.Button(root, text="Log this exercise", command=log_this_exercise).pack(pady=(0, 20))
    tk.Button(
        root, text="Finish session",
        command=lambda: show_main_menu_screen(root, user_id, user_name),
    ).pack()


# ---------- Page 5: Log Sets for the Chosen Exercise ----------
def show_log_sets_screen(root, user_id, user_name, session_id, session_exercise_id, exercise_name):
    clear_window(root)
    root.title(f"Workout Tracker - {exercise_name}")

    # A mutable container so the nested log_set() function below can update
    # the counter - plain closures can't reassign a plain int in main.py
    # would just use set_number += 1 in its while loop.
    set_number = [1]

    tk.Label(root, text=exercise_name, font=("Helvetica", 16, "bold")).pack(pady=(20, 10))
    set_label = tk.Label(root, text=f"Set {set_number[0]}")
    set_label.pack(pady=(0, 5))

    tk.Label(root, text="Reps:").pack(anchor="w", padx=20)
    reps_entry = tk.Entry(root)
    reps_entry.pack(fill="x", padx=20, pady=(0, 10))

    tk.Label(root, text="Weight:").pack(anchor="w", padx=20)
    weight_entry = tk.Entry(root)
    weight_entry.pack(fill="x", padx=20, pady=(0, 10))

    def log_set():
        reps = reps_entry.get().strip()
        weight = weight_entry.get().strip()
        if not reps or not weight:
            messagebox.showwarning("Missing values", "Please enter both reps and weight.")
            return
        try:
            reps = int(reps)
            weight = float(weight)
        except ValueError:
            messagebox.showwarning("Invalid values", "Reps must be a whole number and weight a number.")
            return
        if reps <= 0:
            messagebox.showwarning("Invalid values", "Reps must be a positive whole number.")
            return
        if weight < 0:
            messagebox.showwarning("Invalid values", "Weight cannot be negative.")
            return

        db.log_set(session_exercise_id, set_number[0], reps, weight)
        set_number[0] += 1
        set_label.config(text=f"Set {set_number[0]}")
        # Keep the button label in sync with the set counter ("Log set 2",
        # etc.) - mirrors the same incrementing idea used in the Streamlit
        # version's "Log set 1 -> Log set 2" button.
        log_button.config(text=f"Log set {set_number[0]}")
        reps_entry.delete(0, tk.END)
        weight_entry.delete(0, tk.END)

    log_button = tk.Button(root, text="Log set 1", command=log_set)
    log_button.pack(pady=10)

    tk.Button(
        root,
        text="Done with this exercise",
        command=lambda: show_log_exercise_screen(root, user_id, user_name, session_id),
    ).pack(pady=(20, 5))
    tk.Button(
        root, text="Finish session",
        command=lambda: show_main_menu_screen(root, user_id, user_name),
    ).pack()


# ---------- Shared helper: a scrollable read-only report screen ----------
def show_text_report(root, window_title, heading, lines, on_back):
    clear_window(root)
    root.title(window_title)

    tk.Label(root, text=heading, font=("Helvetica", 16, "bold")).pack(pady=(20, 10))

    text_frame = tk.Frame(root)
    text_frame.pack(fill="both", expand=True, padx=20, pady=(0, 10))

    scrollbar = tk.Scrollbar(text_frame)
    scrollbar.pack(side="right", fill="y")

    text_widget = tk.Text(text_frame, wrap="none", font=("Courier", 10), yscrollcommand=scrollbar.set)
    text_widget.pack(side="left", fill="both", expand=True)
    scrollbar.config(command=text_widget.yview)

    text_widget.insert("1.0", "\n".join(lines) if lines else "No data yet.")
    text_widget.config(state="disabled")  # read-only, like a printed report

    tk.Button(root, text="Back", command=on_back).pack(pady=(0, 15))


# ---------- Page 6: View Sessions ----------
def show_sessions_screen(root, user_id, user_name):
    sessions = db.get_sessions(user_id)  # [(session_id, session_date, notes), ...]

    if not sessions:
        lines = ["No sessions yet."]
    else:
        # Same format as main.py's delete_session_flow() session listing.
        lines = []
        for session_id, session_date, notes in sessions:
            note_part = f" - {notes}" if notes else ""
            lines.append(f"{session_id}: {session_date}{note_part}")

    show_text_report(
        root,
        "Workout Tracker - Sessions",
        "Your sessions",
        lines,
        lambda: show_main_menu_screen(root, user_id, user_name),
    )


# ---------- Page 6b: View History ----------
def show_history_screen(root, user_id, user_name):
    rows = db.get_session_history(user_id)  # [(session_date, exercise_name, set_number, reps, weight), ...]

    if not rows:
        lines = ["No sessions logged yet."]
    else:
        # Same format as main.py's show_history().
        lines = [
            f"{session_date} | {exercise_name:<22} | set {set_number}: {reps} reps @ {weight}"
            for session_date, exercise_name, set_number, reps, weight in rows
        ]

    show_text_report(
        root,
        "Workout Tracker - History",
        "Session history",
        lines,
        lambda: show_main_menu_screen(root, user_id, user_name),
    )


# ---------- Page 7: Progress Chart - Pick an Exercise ----------
def show_progress_chart_screen(root, user_id, user_name):
    clear_window(root)
    root.title("Workout Tracker - Progress chart")

    tk.Label(root, text="Progress chart", font=("Helvetica", 16, "bold")).pack(pady=(20, 10))
    tk.Label(root, text="Pick an exercise:").pack(anchor="w", padx=20)

    exercises = db.list_exercises()

    listbox = tk.Listbox(root, height=8, exportselection=False)
    listbox.pack(fill="x", padx=20, pady=(0, 10))
    for exercise_id, name, category, muscle in exercises:
        listbox.insert(tk.END, f"{name} ({category}, {muscle})")

    def show_chart():
        selection = listbox.curselection()
        if not selection:
            messagebox.showwarning("No exercise selected", "Select an exercise from the list first.")
            return
        exercise_id, name, category, muscle = exercises[selection[0]]
        show_progress_chart_result_screen(root, user_id, user_name, exercise_id, name)

    tk.Button(root, text="Show progress", command=show_chart).pack(pady=(0, 20))
    tk.Button(
        root, text="Back",
        command=lambda: show_main_menu_screen(root, user_id, user_name),
    ).pack()


# ---------- Page 8: Progress Chart - Result ----------
def show_progress_chart_result_screen(root, user_id, user_name, exercise_id, exercise_name):
    rows = db.get_exercise_progress(user_id, exercise_id)  # [(session_date, set_number, reps, weight), ...]

    # Same "best (heaviest) set per session" logic as main.py's show_progress_chart().
    best_by_date = {}
    for session_date, set_number, reps, weight in rows:
        if session_date not in best_by_date or weight > best_by_date[session_date]:
            best_by_date[session_date] = weight

    if not best_by_date:
        lines = ["No data for this exercise yet."]
    else:
        max_weight = max(best_by_date.values())
        max_bar_width = 40
        lines = []
        for session_date in sorted(best_by_date):
            weight = best_by_date[session_date]
            bar_length = int((weight / max_weight) * max_bar_width) if max_weight else 0
            bar = "#" * bar_length
            lines.append(f"{session_date} | {bar} {weight}")

    show_text_report(
        root,
        f"Workout Tracker - {exercise_name} progress",
        f"{exercise_name} - top set weight per session",
        lines,
        lambda: show_progress_chart_screen(root, user_id, user_name),
    )


# ---------- Page 9: Statistics Report ----------
def show_statistics_screen(root, user_id, user_name):
    rows = db.get_statistics(user_id)  # [(session_date, exercise_name, total_reps, total_volume, max_weight), ...]

    if not rows:
        lines = ["No sets logged yet."]
    else:
        # Same two sections as main.py's show_statistics(): per exercise per
        # session, then whole-session totals.
        lines = ["Statistics report (per exercise, per session):"]
        for session_date, exercise_name, total_reps, total_volume, max_weight in rows:
            if max_weight:
                lines.append(
                    f"  {session_date} | {exercise_name:<22} total reps: {total_reps:<4} total volume: {total_volume}"
                )
            else:
                # Bodyweight exercise - weight was always 0, so "total volume"
                # would just be 0 too. Show total reps only.
                lines.append(
                    f"  {session_date} | {exercise_name:<22} total reps: {total_reps:<4} (bodyweight - no volume)"
                )

        session_totals = {}
        for session_date, exercise_name, total_reps, total_volume, max_weight in rows:
            totals = session_totals.setdefault(session_date, {"reps": 0, "volume": 0})
            totals["reps"] += total_reps
            if max_weight:
                totals["volume"] += total_volume

        lines.append("")
        lines.append("Per-session totals:")
        for session_date in sorted(session_totals):
            t = session_totals[session_date]
            lines.append(f"  {session_date} | total reps: {t['reps']:<4} total volume: {t['volume']}")

    show_text_report(
        root,
        "Workout Tracker - Statistics",
        "Statistics report",
        lines,
        lambda: show_main_menu_screen(root, user_id, user_name),
    )


if __name__ == "__main__":
    root = tk.Tk()
    root.geometry("480x520")
    root.resizable(True, True)
    show_login_screen(root)
    root.mainloop()
