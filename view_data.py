"""
View Raw Data - a small text-based menu for browsing every table's
contents directly, built on top of db.get_all_rows(). Useful for checking
what's actually stored without opening a separate SQLite browser tool -
the same "query the database directly" approach used throughout testing
for this project.
"""

import db


def print_table(table_name):
    columns, rows = db.get_all_rows(table_name)
    print(f"\n--- {table_name} ---")
    if not rows:
        print("(no rows)")
        return
    print(" | ".join(columns))
    print("-" * 60)
    for row in rows:
        print(" | ".join(str(value) for value in row))
    print(f"\n({len(rows)} row(s))")


def print_menu():
    print("\n=== Workout Tracker - View Raw Data ===")
    for i, table in enumerate(db.ALLOWED_TABLES, start=1):
        print(f"{i}. {table}")
    print(f"{len(db.ALLOWED_TABLES) + 1}. Exit")


def main():
    while True:
        print_menu()
        choice = input("> ").strip()

        if not choice.isdigit():
            print("Please enter a number from the menu.")
            continue

        choice = int(choice)
        exit_option = len(db.ALLOWED_TABLES) + 1

        if choice == exit_option:
            print("Goodbye.")
            break
        elif 1 <= choice <= len(db.ALLOWED_TABLES):
            table_name = db.ALLOWED_TABLES[choice - 1]
            print_table(table_name)
        else:
            print("Invalid choice, try again.")


if __name__ == "__main__":
    main()
