"""
main.py
-------
CLI layer for EduTrack. Handles login, menus, and user input only.
All business logic is delegated to models.py; all storage is delegated
to database.py. This file should never contain raw SQL.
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
            print(f"\nLogin successful. Welcome, {user['username']} ({user['role']}).")
            return user
        print("Invalid credentials. Try again.\n")
    print("Too many failed attempts. Exiting.")
    return None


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
                print(f"  {c['id']}: {c['name']}")
            class_id = input("Assign to class ID: ").strip()
            Student.create(name, int(class_id))
            print(f"Student '{name}' added.")

        elif choice == "2":
            students = Student.get_all()
            if not students:
                print("No students yet.")
            for s in students:
                print(f"  [{s['id']}] {s['name']} - Class: {s['class_name'] or 'Unassigned'}")

        elif choice == "3":
            sid = input("Student ID to update: ").strip()
            new_name = input("New name (leave blank to skip): ").strip()
            Student.update(int(sid), name=new_name or None)
            print("Student updated.")

        elif choice == "4":
            sid = input("Student ID to remove: ").strip()
            Student.delete(int(sid))
            print("Student removed.")

        elif choice == "5":
            break
        else:
            print("Invalid option.")


def manage_classes_menu():
    while True:
        print("\n--- Manage Classes ---")
        print("1. Add class")
        print("2. View all classes")
        print("3. Back to main menu")
        choice = input("Choose an option: ").strip()

        if choice == "1":
            name = input("Class name: ").strip()
            ClassRoom.create(name)
            print(f"Class '{name}' created.")
        elif choice == "2":
            for c in ClassRoom.get_all():
                print(f"  [{c['id']}] {c['name']}")
        elif choice == "3":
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
        print(f"  {c['id']}: {c['name']}")
    class_id = input("Select class ID: ").strip()
    students = Student.get_by_class(int(class_id))
    if not students:
        print("No students in this class.")
        return

    today = date.today().isoformat()
    for s in students:
        status = input(f"  {s['name']} - present/absent/late: ").strip().lower()
        if status not in ("present", "absent", "late"):
            print("    Invalid status, defaulting to 'absent'.")
            status = "absent"
        Attendance.mark(s["id"], today, status)
    print(f"Attendance saved for {today}.")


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
        print(f"Grade recorded for {student['name']}.")
    except ValueError:
        print("Invalid score.")


def view_reports_menu():
    print("\n--- View Reports ---")
    print("1. Report for one student")
    print("2. Report for a whole class")
    choice = input("Choose an option: ").strip()

    if choice == "1":
        sid = input("Student ID: ").strip()
        summary = Report.student_summary(int(sid))
        print_summary(summary)

    elif choice == "2":
        classes = ClassRoom.get_all()
        for c in classes:
            print(f"  {c['id']}: {c['name']}")
        cid = input("Select class ID: ").strip()
        summaries = Report.class_summary(int(cid))
        if not summaries:
            print("No students in this class.")
        for s in summaries:
            print_summary(s)
    else:
        print("Invalid option.")


def print_summary(summary):
    if not summary:
        print("Student not found.")
        return
    s = summary["student"]
    flag = " *** AT RISK ***" if summary["at_risk"] else ""
    print(f"\n  {s['name']} (ID {s['id']}){flag}")
    print(f"    Attendance rate : {summary['attendance_rate']}%"
          if summary["attendance_rate"] is not None else "    Attendance rate : No records")
    print(f"    Grade average   : {summary['grade_average']}"
          if summary["grade_average"] is not None else "    Grade average   : No records")
    if summary["reasons"]:
        print(f"    Reasons flagged : {', '.join(summary['reasons'])}")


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
