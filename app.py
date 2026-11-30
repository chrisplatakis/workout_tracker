import streamlit as st
import db

st.set_page_config(
    menu_items={
        "About": "Developed by Chris Platakis from IA - CS - IB 2026-2027"
    }
)

st.title("Workout Tracker")

# Streamlit re-runs this whole script from top to bottom every time the user
# clicks a button or changes a widget. Ordinary local variables would reset
# each time, so anything that must survive between reruns (active user,
# in-progress session, current exercise being logged) lives in
# st.session_state instead - it's the web equivalent of the variables that
# main.py's while-loop kept alive across menu choices.
if "user_id" not in st.session_state:
    st.session_state.user_id = None
if "session_id" not in st.session_state:
    st.session_state.session_id = None
if "active_exercise_id" not in st.session_state:
    st.session_state.active_exercise_id = None
if "active_session_exercise_id" not in st.session_state:
    st.session_state.active_session_exercise_id = None
if "next_set_number" not in st.session_state:
    st.session_state.next_set_number = 1

with st.sidebar:
    st.header("User")
    users = db.list_users()
    user_names = {name: uid for uid, name in users}

    if users:
        choice = st.selectbox("Existing user", ["-- select --"] + list(user_names.keys()))
        if choice != "-- select --":
            st.session_state.user_id = user_names[choice]

    new_name = st.text_input("Or create a new user")
    if st.button("Create user") and new_name:
        try:
            st.session_state.user_id = db.add_user(new_name)
            st.rerun()
        except db.DuplicateUserError as e:
            st.error(str(e))

if st.session_state.user_id is None:
    st.info("Select or create a user in the sidebar to continue.")
    st.stop()

active_user_name = next(
    (name for uid, name in users if uid == st.session_state.user_id), "Unknown"
)
st.success(f"Active user: {active_user_name}")

tab_session, tab_history, tab_chart, tab_stats = st.tabs(["Log a session", "History", "Progress chart", "Statistics"])

with tab_session:
    if st.session_state.session_id is None:
        # st.form batches the date + notes inputs together so nothing is
        # submitted (and the script doesn't rerun) until the button is
        # clicked - without it, every keystroke would trigger a rerun.
        with st.form("start_session"):
            session_date = st.date_input("Session date")
            notes = st.text_input("Notes")
            if st.form_submit_button("Start session"):
                st.session_state.session_id = db.start_session(
                    st.session_state.user_id, str(session_date), notes
                )
                st.rerun()
    else:
        st.write(f"Session #{st.session_state.session_id} in progress")

        exercises = db.list_exercises()
        exercise_names = {name: eid for eid, name, category, muscle in exercises}

        if st.session_state.active_session_exercise_id is None:
            # No exercise "block" open yet - pick one to start logging sets for.
            # This mirrors the CLI's log_exercise(): each time you start a new
            # exercise block it creates its own session_exercise row, even if
            # the same exercise is logged again later in the same session.
            exercise_choice = st.selectbox("Exercise", list(exercise_names.keys()))
            if st.button("Start logging this exercise"):
                exercise_id = exercise_names[exercise_choice]
                st.session_state.active_exercise_id = exercise_id
                st.session_state.active_session_exercise_id = db.add_exercise_to_session(
                    st.session_state.session_id, exercise_id
                )
                st.session_state.next_set_number = 1
                st.rerun()
        else:
            exercise_name = next(
                name for name, eid in exercise_names.items()
                if eid == st.session_state.active_exercise_id
            )
            st.write(f"Logging sets for **{exercise_name}**")

            with st.form("log_set"):
                reps = st.number_input("Reps", min_value=1, step=1)
                weight = st.number_input("Weight", min_value=0.0, step=2.5)
                if st.form_submit_button(f"Log set {st.session_state.next_set_number}"):
                    db.log_set(
                        st.session_state.active_session_exercise_id,
                        st.session_state.next_set_number,
                        int(reps),
                        weight,
                    )
                    st.session_state.next_set_number += 1
                    st.rerun()

            if st.button("Done with this exercise"):
                st.session_state.active_exercise_id = None
                st.session_state.active_session_exercise_id = None
                st.rerun()

        if st.button("Finish session"):
            st.session_state.session_id = None
            st.session_state.active_exercise_id = None
            st.session_state.active_session_exercise_id = None
            st.rerun()

with tab_history:
    # Master-detail: the dataframe below is the "master" list of this user's
    # sessions (date + notes). Streamlit's dataframe row-selection (on_select)
    # turns clicking a row into an event we can read back from session_state -
    # that's what drives which session's sets show up in the "detail" table.
    sessions = db.get_sessions(st.session_state.user_id)
    if sessions:
        st.write("**Sessions** — click a row to see its sets")
        session_table = [
            {"Date": session_date, "Notes": notes or ""}
            for session_id, session_date, notes in sessions
        ]
        event = st.dataframe(
            session_table,
            hide_index=True,
            on_select="rerun",
            selection_mode="single-row",
            key="session_master_table",
        )
        selected_rows = event.selection.rows if event and event.selection else []

        if selected_rows:
            session_id, session_date, notes = sessions[selected_rows[0]]
            st.subheader(f"Sets — {session_date}")

            # Editable notes for this past session - a form so typing doesn't
            # rerun the script on every keystroke, only on "Save notes".
            with st.form(f"edit_notes_{session_id}"):
                updated_notes = st.text_input("Notes", value=notes or "")
                if st.form_submit_button("Save notes"):
                    db.update_session_notes(session_id, updated_notes)
                    st.rerun()

            set_rows = db.get_session_sets(session_id)
            if set_rows:
                detail = [
                    {"Exercise": exercise, "Set": set_num, "Reps": reps, "Weight": weight}
                    for exercise, set_num, reps, weight in set_rows
                ]
                st.dataframe(detail, hide_index=True)
            else:
                st.info("No sets logged for this session.")

            # "Finish session" (in the Log a session tab) only clears session_id
            # from session_state - the workout_session row itself is never marked
            # closed in the database. So reopening a past session just means
            # making it the active session again; the existing state machine in
            # tab_session (pick exercise -> log sets) takes it from there.
            st.divider()
            if st.session_state.session_id == session_id:
                st.info("This is your currently active session - switch to the **Log a session** tab to add more.")
            else:
                if st.button("Resume this session (add more exercises)", key="resume_session"):
                    st.session_state.session_id = session_id
                    st.session_state.active_exercise_id = None
                    st.session_state.active_session_exercise_id = None
                    st.session_state.next_set_number = 1
                    st.rerun()

            with st.expander("Delete this session"):
                st.warning(
                    f"This permanently deletes the session on {session_date} "
                    f"and all {len(set_rows)} set(s) logged in it. This cannot be undone."
                )
                if st.checkbox("Yes, I'm sure", key=f"confirm_delete_{session_id}"):
                    if st.button("Delete session", key=f"delete_session_{session_id}"):
                        db.delete_session(session_id)
                        if st.session_state.session_id == session_id:
                            st.session_state.session_id = None
                            st.session_state.active_exercise_id = None
                            st.session_state.active_session_exercise_id = None
                        st.rerun()
        else:
            st.info("Select a session above to see its sets.")
    else:
        st.info("No sessions logged yet.")

with tab_chart:
    exercises = db.list_exercises()
    exercise_names = {name: eid for eid, name, category, muscle in exercises}
    chart_choice = st.selectbox("Exercise to chart", list(exercise_names.keys()), key="chart_exercise")
    chart_exercise_id = exercise_names[chart_choice]

    rows = db.get_exercise_progress(st.session_state.user_id, chart_exercise_id)
    if rows:
        best_by_date = {}
        for session_date, set_number, reps, weight in rows:
            if session_date not in best_by_date or weight > best_by_date[session_date]:
                best_by_date[session_date] = weight
        st.bar_chart(best_by_date)
    else:
        st.info("No data for this exercise yet.")

with tab_stats:
    st.subheader("Personal bests")
    st.caption(
        "The heaviest weight ever logged for each exercise. Bodyweight exercises "
        "(no weight ever logged) show the best rep count instead."
    )
    pb_rows = db.get_max_load_per_exercise(st.session_state.user_id)
    if pb_rows:
        pb_table = [
            {
                "Exercise": exercise_name,
                "Personal best": f"{max_weight} kg" if max_weight else f"{max_reps} reps (bodyweight)",
            }
            for exercise_name, max_weight, max_reps in pb_rows
        ]
        st.dataframe(pb_table, hide_index=True)
    else:
        st.info("No sets logged yet.")

    st.divider()

    st.subheader("Statistics report")
    st.caption(
        "Total volume (reps \u00d7 weight) per exercise per session. "
        "Bodyweight exercises (no weight ever logged) show total reps instead, "
        "since a volume of 0 would be misleading."
    )

    rows = db.get_statistics(st.session_state.user_id)
    if rows:
        report_rows = []
        for session_date, exercise_name, total_reps, total_volume, max_weight in rows:
            is_bodyweight = not max_weight  # max_weight is 0 or None -> no weight ever logged
            report_rows.append({
                "Date": session_date,
                "Exercise": exercise_name,
                "Total reps": total_reps,
                "Total volume": "\u2014 (bodyweight)" if is_bodyweight else total_volume,
            })
        st.dataframe(report_rows, hide_index=True)

        # Whole-session totals: sum weighted volume across exercises that have
        # a real weight, and total reps across everything (weighted or not).
        st.divider()
        st.write("**Per-session totals**")
        session_totals = {}
        for session_date, exercise_name, total_reps, total_volume, max_weight in rows:
            totals = session_totals.setdefault(session_date, {"reps": 0, "volume": 0})
            totals["reps"] += total_reps
            if max_weight:
                totals["volume"] += total_volume
        totals_table = [
            {"Date": d, "Total reps": t["reps"], "Total volume": t["volume"]}
            for d, t in sorted(session_totals.items())
        ]
        st.dataframe(totals_table, hide_index=True)
    else:
        st.info("No sets logged yet.")
