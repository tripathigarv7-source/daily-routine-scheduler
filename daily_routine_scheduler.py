"""
Daily Routine & Task Scheduler
Course  : Computational Thinking and Programming (2026CSAE100)
Project : Python Project - Milestone 2 (Final Implementation)

A console application that lets a user build a daily schedule, prevents
time-slot conflicts, tracks completion and stores everything in a CSV file
so that data is not lost between sessions.

Data model : list of dictionaries
    {"id": int, "task": str, "start": int, "end": int, "status": str}
    start/end are stored as minutes since midnight (e.g. 09:30 -> 570),
    which makes overlap checks simple integer comparisons.
"""

import csv
import os
from datetime import datetime

DATA_FILE = "daily_routine.csv"
FIELDS = ["id", "task", "start", "end", "status"]
PENDING = "Pending"
COMPLETED = "Completed"
LINE = "=" * 40


# ------------------------------------------------------------------ #
# Time helpers
# ------------------------------------------------------------------ #
def parse_time(text):
    """Convert 'HH:MM' (24 hour) to minutes since midnight.
    Raises ValueError for any invalid time."""
    parsed = datetime.strptime(text.strip(), "%H:%M")
    return parsed.hour * 60 + parsed.minute


def format_time(minutes):
    """Convert minutes since midnight back to 'HH:MM'."""
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def format_hours(minutes):
    """Convert a duration in minutes to a compact hours string."""
    hours = minutes / 60
    return f"{hours:.1f}".rstrip("0").rstrip(".") if hours % 1 else f"{int(hours)}"


# ------------------------------------------------------------------ #
# File handling
# ------------------------------------------------------------------ #
def load_data(filename=DATA_FILE):
    """Load tasks from a CSV file. Returns an empty list if the file
    does not exist or is damaged (exception handling)."""
    tasks = []
    if not os.path.exists(filename):
        return tasks
    try:
        with open(filename, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                tasks.append({
                    "id": int(row["id"]),
                    "task": row["task"],
                    "start": int(row["start"]),
                    "end": int(row["end"]),
                    "status": row["status"],
                })
    except (OSError, KeyError, ValueError):
        print("[WARNING] Saved file could not be read completely. "
              "Starting with the tasks that were loaded.")
    return tasks


def save_data(tasks, filename=DATA_FILE):
    """Write all tasks to the CSV file."""
    try:
        with open(filename, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(tasks)
        return True
    except OSError as err:
        print(f"[ERROR] Could not save data: {err}")
        return False


# ------------------------------------------------------------------ #
# Core logic
# ------------------------------------------------------------------ #
def check_conflict(tasks, new_start, new_end, ignore_id=None):
    """Return the first task that overlaps the proposed slot, else None.
    Overlap rule: new_start < existing_end AND new_end > existing_start."""
    for t in tasks:
        if t["id"] == ignore_id:
            continue
        if new_start < t["end"] and new_end > t["start"]:
            return t
    return None


def find_all_conflicts(tasks):
    """Return every pair of tasks whose time slots overlap."""
    ordered = sorted(tasks, key=lambda t: t["start"])
    pairs = []
    for i in range(len(ordered)):
        for j in range(i + 1, len(ordered)):
            if ordered[j]["start"] < ordered[i]["end"]:
                pairs.append((ordered[i], ordered[j]))
    return pairs


def next_id(tasks):
    return max((t["id"] for t in tasks), default=0) + 1


def productivity_score(tasks):
    """(Completed tasks / Total tasks) * 100. Returns 0 for an empty list."""
    if not tasks:
        return 0.0
    done = sum(1 for t in tasks if t["status"] == COMPLETED)
    return done / len(tasks) * 100


# ------------------------------------------------------------------ #
# Menu actions
# ------------------------------------------------------------------ #
def read_time(prompt):
    """Keep asking until the user enters a valid HH:MM value."""
    while True:
        try:
            return parse_time(input(prompt))
        except ValueError:
            print("[ERROR] Invalid time. Please use 24-hour HH:MM format "
                  "(e.g. 08:30 or 14:45).")


def add_task(tasks):
    name = input("\nEnter task name: ").strip()
    if not name:
        print("[ERROR] Task name cannot be empty.")
        return
    start = read_time("Enter start time (HH:MM in 24hr): ")
    end = read_time("Enter end time (HH:MM in 24hr): ")
    if end <= start:
        print("\n[ERROR] End time must be later than start time.")
        return
    clash = check_conflict(tasks, start, end)
    if clash:
        print("\n[ALERT] SCHEDULING CONFLICT DETECTED!")
        print(f"The task '{name}' ({format_time(start)} - {format_time(end)}) "
              "overlaps with:")
        print(f"-> '{clash['task']}' ({format_time(clash['start'])} - "
              f"{format_time(clash['end'])})")
        print("\nTask not added. Please select a different time slot.")
        return
    tasks.append({"id": next_id(tasks), "task": name, "start": start,
                  "end": end, "status": PENDING})
    print(f"[SUCCESS] Task '{name}' added to your schedule.")


def view_schedule(tasks):
    print("\n--- DAILY SCHEDULE (Chronological) ---")
    if not tasks:
        print("No tasks scheduled for today.")
        return
    print(f"{'ID':<4}{'Time':<15}{'Task':<40}{'Status'}")
    print("-" * 70)
    for t in sorted(tasks, key=lambda x: x["start"]):
        slot = f"{format_time(t['start'])} - {format_time(t['end'])}"
        name = t["task"] if len(t["task"]) <= 38 else t["task"][:35] + "..."
        print(f"{t['id']:<4}{slot:<15}{name:<40}{t['status']}")


def mark_complete(tasks):
    if not tasks:
        print("\nNo tasks scheduled for today.")
        return
    view_schedule(tasks)
    try:
        task_id = int(input("\nEnter the ID of the task to mark complete: "))
    except ValueError:
        print("[ERROR] Please enter a numeric task ID.")
        return
    for t in tasks:
        if t["id"] == task_id:
            if t["status"] == COMPLETED:
                print(f"Task '{t['task']}' is already completed.")
            else:
                t["status"] = COMPLETED
                print(f"[SUCCESS] Task '{t['task']}' marked as completed.")
            return
    print(f"[ERROR] No task found with ID {task_id}.")


def delete_task(tasks):
    if not tasks:
        print("\nNo tasks scheduled for today.")
        return
    view_schedule(tasks)
    try:
        task_id = int(input("\nEnter the ID of the task to delete: "))
    except ValueError:
        print("[ERROR] Please enter a numeric task ID.")
        return
    for t in tasks:
        if t["id"] == task_id:
            tasks.remove(t)
            print(f"[SUCCESS] Task '{t['task']}' deleted.")
            return
    print(f"[ERROR] No task found with ID {task_id}.")


def check_conflicts_report(tasks):
    print("\n--- CONFLICT CHECK ---")
    pairs = find_all_conflicts(tasks)
    if not pairs:
        print("No overlaps found. Your schedule is conflict-free.")
        return
    for a, b in pairs:
        print(f"[CONFLICT] '{a['task']}' ({format_time(a['start'])}-"
              f"{format_time(a['end'])}) overlaps '{b['task']}' "
              f"({format_time(b['start'])}-{format_time(b['end'])})")


def summary_report(tasks):
    print("\n--- DAILY ROUTINE SUMMARY ---")
    if not tasks:
        print("No tasks scheduled for today.")
        print("Score: 0%")
        return
    total_minutes = sum(t["end"] - t["start"] for t in tasks)
    done = sum(1 for t in tasks if t["status"] == COMPLETED)
    print(f"Total Tasks Scheduled: {len(tasks)}")
    print(f"Completed: {done} | Pending: {len(tasks) - done}")
    print(f"Total Active Hours: {format_hours(total_minutes)} hours")
    print("\nSCHEDULE (Sorted by Time):")
    for t in sorted(tasks, key=lambda x: x["start"]):
        mark = "x" if t["status"] == COMPLETED else " "
        print(f"[{format_time(t['start'])} - {format_time(t['end'])}] "
              f"[{mark}] {t['task']}")
    score = productivity_score(tasks)
    print(f"\nProductivity Score: {score:.0f}%")
    if score >= 80:
        print("Analysis: Excellent! You are completing almost everything.")
    elif score >= 50:
        print("Analysis: Good progress. Try to finish the pending tasks.")
    else:
        print("Analysis: Many tasks are pending. Focus on completing them.")
    if find_all_conflicts(tasks):
        print("Warning: Some tasks overlap. Use option 4 to review them.")
    else:
        print("No overlaps found.")


# ------------------------------------------------------------------ #
# Main program
# ------------------------------------------------------------------ #
def show_menu():
    print("\n" + LINE)
    print("      DAILY ROUTINE MANAGER v1.0")
    print(LINE)
    print("1. Add a Routine Task")
    print("2. View Daily Schedule")
    print("3. Mark Task as Completed")
    print("4. Check for Time Conflicts")
    print("5. Generate Summary Report")
    print("6. Delete a Task")
    print("7. Save and Exit")
    print("-" * 40)


def main():
    tasks = load_data()
    print("Welcome to the Daily Routine & Task Scheduler!")
    if tasks:
        print(f"Loaded {len(tasks)} task(s) from '{DATA_FILE}'.")
    actions = {"1": add_task, "2": view_schedule, "3": mark_complete,
               "4": check_conflicts_report, "5": summary_report,
               "6": delete_task}
    while True:
        show_menu()
        try:
            choice = input("Select an option (1-7): ").strip()
        except (EOFError, KeyboardInterrupt):
            choice = "7"
        if choice in actions:
            actions[choice](tasks)
        elif choice == "7":
            if save_data(tasks):
                print(f"\nData successfully saved to '{DATA_FILE}'. Goodbye!")
            break
        else:
            print("[ERROR] Invalid option. Please enter a number from 1 to 7.")


if __name__ == "__main__":
    main()
