import db


def choose_or_create_user():
    # Loops until a valid choice is made, instead of silently accepting a
    # number that doesn't correspond to any real user - typing an ID that
    # doesn't exist, or garbage input, now says so clearly and asks again.
    while True:
        users = db.list_users()
        if users:
            print("\nExisting users:")
            for user_id, name in users:
                print(f"  {user_id}: {name}")
            prompt = "Enter a user ID to select, or 'n' to create a new user: "
        else:
            print("\nNo users yet.")
            prompt = "Enter 'n' to create a new user: "

        choice = input(prompt).strip()

        if choice.lower() == "n":
            name = input("Name for the new user: ").strip()
            if not name:
                print("Name cannot be empty. Please try again.")
                continue
            try:
                return db.add_user(name)
            except db.DuplicateUserError as e:
                print(e)
                continue

        if choice.isdigit():
            user_id = int(choice)
            if any(uid == user_id for uid, _ in users):
                return user_id
            print(f"No user with ID {user_id}. Please try again.")
            continue

        print("Invalid input. Enter a user ID, or 'n' to create a new user.")


def print_exercises():
    exercises = db.list_exercises()
    for exercise_id, name, category, muscle in exercises:
        print(f"  {exercise_id}: {name} ({category}, {muscle})")
    return exercises


def log_exercise(session_id):
    print_exercises()
    exercise_id = int(input("Exercise ID: "))
    session_exercise_id = db.add_exercise_to_session(session_id, exercise_id)

    set_number = 1
    while True:
        reps = input(f"Set {set_number} reps (blank to stop): ").strip()
        if not reps:
            break
        weight = float(input("Weight: "))
        db.log_set(session_exercise_id, set_number, int(reps), weight)
        set_number += 1


def show_history(user_id):
    rows = db.get_session_history(user_id)
    if not rows:
        print("No sessions logged yet.")
        return
    for session_date, exercise_name, set_number, reps, weight in rows:
        print(f"  {session_date} | {exercise_name:<22} | set {set_number}: {reps} reps @ {weight}")


def show_progress_chart(user_id):
    print_exercises()
    exercise_id = int(input("Exercise ID: "))
    rows = db.get_exercise_progress(user_id, exercise_id)
    if not rows:
        print("No data for this exercise yet.")
        return

    # Chart the best (heaviest) set of each session, since that's the
    # number that usually matters for tracking strength progress.
    best_by_date = {}
    for session_date, set_number, reps, weight in rows:
        if session_date not in best_by_date or weight > best_by_date[session_date]:
            best_by_date[session_date] = weight

    max_weight = max(best_by_date.values())
    max_bar_width = 40
    print(f"\nProgress (top set weight per session):")
    for session_date in sorted(best_by_date):
        weight = best_by_date[session_date]
        bar_length = int((weight / max_weight) * max_bar_width) if max_weight else 0
        bar = "#" * bar_length
        print(f"  {session_date} | {bar} {weight}")


def run_session(user_id):
    session_date = input("Session date (YYYY-MM-DD): ").strip()
    notes = input("Notes (optional): ").strip()
    session_id = db.start_session(user_id, session_date, notes)

    while True:
        print("\n1. Log an exercise\n2. Finish session")
        choice = input("> ").strip()
        if choice == "1":
            log_exercise(session_id)
        elif choice == "2":
            print("Session saved.")
            break
        else:
            print("Invalid choice.")


def show_max_loads(user_id):
    rows = db.get_max_load_per_exercise(user_id)
    if not rows:
        print("No sets logged yet.")
        return
    print("\nMax load per exercise:")
    for exercise_name, max_weight, max_reps in rows:
        if max_weight:
            print(f"  {exercise_name:<22} max load: {max_weight} kg")
        else:
            # Bodyweight exercise - every set was logged at 0kg, so "max load"
            # would just be 0. Report the best rep count instead.
            print(f"  {exercise_name:<22} bodyweight - max reps: {max_reps}")


def delete_session_flow(user_id):
    sessions = db.get_sessions(user_id)
    if not sessions:
        print("No sessions to delete.")
        return

    print("\nYour sessions:")
    for session_id, session_date, notes in sessions:
        note_part = f" - {notes}" if notes else ""
        print(f"  {session_id}: {session_date}{note_part}")

    choice = input("Enter the session ID to delete (blank to cancel): ").strip()
    if not choice:
        print("Cancelled.")
        return
    if not choice.isdigit() or not any(sid == int(choice) for sid, _, _ in sessions):
        print("Invalid session ID.")
        return

    session_id = int(choice)
    confirm = input(
        f"Are you sure you want to delete session {session_id}? This cannot be undone. (y/n): "
    ).strip().lower()
    if confirm == "y":
        db.delete_session(session_id)
        print("Session deleted.")
    else:
        print("Cancelled.")


def show_statistics(user_id):
    rows = db.get_statistics(user_id)
    if not rows:
        print("No sets logged yet.")
        return

    print("\nStatistics report (per exercise, per session):")
    for session_date, exercise_name, total_reps, total_volume, max_weight in rows:
        if max_weight:
            print(f"  {session_date} | {exercise_name:<22} total reps: {total_reps:<4} total volume: {total_volume}")
        else:
            # Bodyweight exercise - weight was always 0, so "total volume"
            # would just be 0 too. Show total reps only, same fallback as
            # the Streamlit Statistics tab.
            print(f"  {session_date} | {exercise_name:<22} total reps: {total_reps:<4} (bodyweight - no volume)")

    # Whole-session totals: sum reps across everything, and volume only
    # across exercises that actually have a real weight logged.
    session_totals = {}
    for session_date, exercise_name, total_reps, total_volume, max_weight in rows:
        totals = session_totals.setdefault(session_date, {"reps": 0, "volume": 0})
        totals["reps"] += total_reps
        if max_weight:
            totals["volume"] += total_volume

    print("\nPer-session totals:")
    for session_date in sorted(session_totals):
        t = session_totals[session_date]
        print(f"  {session_date} | total reps: {t['reps']:<4} total volume: {t['volume']}")


def main():
    print("=== Workout Tracker ===")
    user_id = choose_or_create_user()

    while True:
        print("\n1. Start a new session\n2. Delete a session\n3. View history"
              "\n4. View progress chart\n5. Max load per exercise\n6. Statistics report\n7. Exit")
        choice = input("> ").strip()
        if choice == "1":
            run_session(user_id)
        elif choice == "2":
            delete_session_flow(user_id)
        elif choice == "3":
            show_history(user_id)
        elif choice == "4":
            show_progress_chart(user_id)
        elif choice == "5":
            show_max_loads(user_id)
        elif choice == "6":
            show_statistics(user_id)
        elif choice == "7":
            print("Goodbye.")
            break
        else:
            print("Invalid choice.")


if __name__ == "__main__":
    main()
