"""
main.py
-------
CLI layer for EduTrack. Handles login, menus, and user input only.
All business logic is delegated to models.py; all storage is delegated
to database.py. This file should never contain raw SQL.

Note: string formatting uses .format() instead of f-strings throughout,
so this runs on Python 3.4+ (f-strings require 3.6+).
"""

from datetime import date
from database import initialize_database
from models import User, ClassRoom, Student, Attendance, Grade, Report


def pause():
    input("\nPress Enter to continue...")


def login():
    print("=" * 40)
    print("   Welcome to EduTrack")
    print("=" * 40)
    print("(Demo logins -> teacher: admin/admin123 | student: student/student123)\n")
    for _ in range(3):
        username = input("Username: ").strip()
        password = input("Password: ").strip()
        user = User.authenticate(username, password)
        if user:
            print("\nLogin successful. Welcome, {} ({}).".format(user["username"], user["role"]))
            return user
        print("Invalid credentials. Try again.\n")
    print("Too many failed attempts. Exiting.")
    return None


def read_int(prompt):
    """Read an integer from the user, re-prompting on bad input instead of crashing."""
    while True:
        raw = input(prompt).strip()
        if raw.lstrip("-").isdigit():
            return int(raw)
        print("  Please enter a valid whole number.")


# ---------------------- Teacher/Admin menus ----------------------

def manage_students_menu():
    while True:
        print("\n--- Manage Students ---")
        print("1. Add student")
        print("2. View all students")
        print("3. Update student")
        print("4. Remove student")
        print("5. Back to main menu")
        choice = input("Choose an option: ").strip()

        if choice == "1":
            name = input("Student name: ").strip()
            classes = ClassRoom.get_all()
            if not classes:
                print("No classes exist yet. Create a class first.")
                continue
            for c in classes:
                print("  {}: {}".format(c["id"], c["name"]))
            class_id = read_int("Assign to class ID: ")
            new_id, message = Student.create(name, class_id)
            print(message)

        elif choice == "2":
            students = Student.get_all()
            if not students:
                print("No students yet.")
            for s in students:
                print("  [{}] {} - Class: {}".format(s["id"], s["name"], s["class_name"] or "Unassigned"))

        elif choice == "3":
            sid = read_int("Student ID to update: ")
            new_name = input("New name (leave blank to skip): ").strip()
            success, message = Student.update(sid, name=new_name or None)
            print(message)

        elif choice == "4":
            sid = read_int("Student ID to remove: ")
            confirm = input("Are you sure you want to remove student {}? (y/n): ".format(sid)).strip().lower()
            if confirm == "y":
                success, message = Student.delete(sid)
                print(message)
            else:
                print("Cancelled.")

        elif choice == "5":
            break
        else:
            print("Invalid option.")


def manage_classes_menu():
    while True:
        print("\n--- Manage Classes ---")
        print("1. Add class")
        print("2. View all classes")
        print("3. Rename class")
        print("4. Delete class")
        print("5. Back to main menu")
        choice = input("Choose an option: ").strip()

        if choice == "1":
            name = input("Class name: ").strip()
            ClassRoom.create(name)
            print("Class '{}' created.".format(name))
        elif choice == "2":
            for c in ClassRoom.get_all():
                print("  [{}] {}".format(c["id"], c["name"]))
        elif choice == "3":
            cid = read_int("Class ID to rename: ")
            new_name = input("New class name: ").strip()
            if ClassRoom.rename(cid, new_name):
                print("Class renamed.")
        elif choice == "4":
            cid = read_int("Class ID to delete: ")
            confirm = input("Students in this class will become Unassigned. Continue? (y/n): ").strip().lower()
            if confirm == "y" and ClassRoom.delete(cid):
                print("Class deleted.")
            elif confirm != "y":
                print("Cancelled.")
        elif choice == "5":
            break
        else:
            print("Invalid option.")


def mark_attendance_menu():
    print("\n--- Mark Attendance ---")
    classes = ClassRoom.get_all()
    if not classes:
        print("No classes exist yet.")
        return
    for c in classes:
        print("  {}: {}".format(c["id"], c["name"]))
    class_id = input("Select class ID: ").strip()
    students = Student.get_by_class(int(class_id))
    if not students:
        print("No students in this class.")
        return

    today = date.today().isoformat()
    for s in students:
        status = input("  {} - present/absent/late: ".format(s["name"])).strip().lower()
        if status not in ("present", "absent", "late"):
            print("    Invalid status, defaulting to 'absent'.")
            status = "absent"
        Attendance.mark(s["id"], today, status)
    print("Attendance saved for {}.".format(today))


def record_grades_menu():
    print("\n--- Record Grades ---")
    sid = input("Student ID: ").strip()
    student = Student.find_by_id(int(sid))
    if not student:
        print("Student not found.")
        return
    subject = input("Subject: ").strip()
    score = input("Score (0-100): ").strip()
    today = date.today().isoformat()
    try:
        Grade.record(int(sid), subject, float(score), today)
        print("Grade recorded for {}.".format(student["name"]))
    except ValueError:
        print("Invalid score.")


def view_reports_menu():
    print("\n--- View Reports ---")
    print("1. Report for one student")
    print("2. Report for a whole class")
    print("3. Attendance trend for one student (multi-week)")
    choice = input("Choose an option: ").strip()

    if choice == "1":
        sid = input("Student ID: ").strip()
        summary = Report.student_summary(int(sid))
        print_summary(summary)

    elif choice == "2":
        classes = ClassRoom.get_all()
        for c in classes:
            print("  {}: {}".format(c["id"], c["name"]))
        cid = input("Select class ID: ").strip()
        summaries = Report.class_summary(int(cid))
        if not summaries:
            print("No students in this class.")
        for s in summaries:
            print_summary(s)

    elif choice == "3":
        sid = input("Student ID: ").strip()
        days = input("How many days back? (leave blank for 28): ").strip()
        days = int(days) if days.isdigit() else 28
        trend = Report.attendance_trend(int(sid), days=days)
        print_trend(trend)

    else:
        print("Invalid option.")


def print_summary(summary):
    if not summary:
        print("Student not found.")
        return
    s = summary["student"]
    flag = " *** AT RISK ***" if summary["at_risk"] else ""
    print("\n  {} (ID {}){}".format(s["name"], s["id"], flag))
    if summary["attendance_rate"] is not None:
        print("    Attendance rate : {}%".format(summary["attendance_rate"]))
    else:
        print("    Attendance rate : No records")
    if summary["grade_average"] is not None:
        print("    Grade average   : {}".format(summary["grade_average"]))
    else:
        print("    Grade average   : No records")
    print("    Risk level      : {}".format(summary.get("risk_level", "stable")))
    if summary["reasons"]:
        print("    Reasons flagged : {}".format(", ".join(summary["reasons"])))


def print_trend(trend):
    if not trend:
        print("Student not found.")
        return

    s = trend["student"]
    print("\n  Attendance trend for {} (ID {})".format(s["name"], s["id"]))

    weeks = trend["weeks"]
    if not weeks:
        print("    No attendance records in this period.")
        return

    print("    {:<12} {:<12} {:>7} {:>7} {:>7} {:>7}".format(
        "Week of", "Week end", "Present", "Absent", "Late", "Rate"))
    for w in weeks:
        print("    {:<12} {:<12} {:>7} {:>7} {:>7} {:>6}%".format(
            w["week_start"], w["week_end"], w["present"], w["absent"], w["late"], w["rate"]))

    if trend["direction"]:
        arrow = {"improving": "up", "declining": "down", "stable": "flat"}[trend["direction"]]
        print("    Overall trend   : {} ({}{} pts vs first half of period)".format(
            trend["direction"], "+" if trend["delta"] >= 0 else "", trend["delta"]))
    else:
        print("    Overall trend   : not enough records yet to tell")

    if trend["streak_status"]:
        print("    Current streak  : {} x {}".format(trend["streak_status"], trend["streak_count"]))


def teacher_main_menu(user):
    while True:
        print("\n========== MAIN MENU (Teacher) ==========")
        print("1. Manage Students")
        print("2. Manage Classes")
        print("3. Mark Attendance")
        print("4. Record Grades")
        print("5. View Reports")
        print("6. Log out / Exit")
        choice = input("Choose an option: ").strip()

        if choice == "1":
            manage_students_menu()
        elif choice == "2":
            manage_classes_menu()
        elif choice == "3":
            mark_attendance_menu()
        elif choice == "4":
            record_grades_menu()
        elif choice == "5":
            view_reports_menu()
        elif choice == "6":
            print("Logging out. Goodbye!")
            break
        else:
            print("Invalid option.")


# ---------------------- Student (view-only) menu ----------------------

def student_main_menu(user):
    """
    Read-only role: a student can only look up their own report by
    student ID (in a fuller version this would be tied to the user
    account directly - kept simple here for the prototype).
    """
    while True:
        print("\n========== MAIN MENU (Student view) ==========")
        print("1. View my report (enter your student ID)")
        print("2. Log out / Exit")
        choice = input("Choose an option: ").strip()

        if choice == "1":
            sid = input("Your student ID: ").strip()
            try:
                summary = Report.student_summary(int(sid))
                print_summary(summary)
            except ValueError:
                print("Invalid ID.")
        elif choice == "2":
            print("Logging out. Goodbye!")
            break
        else:
            print("Invalid option.")


def main():
    initialize_database()
    user = login()
    if not user:
        return
    if user["role"] == "teacher":
        teacher_main_menu(user)
    else:
        student_main_menu(user)


if __name__ == "__main__":
    main()
