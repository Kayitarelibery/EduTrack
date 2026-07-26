"""
models.py
---------
Application logic layer for EduTrack.

Each class below wraps CRUD operations for one entity/table. main.py
(the CLI layer) calls these methods; these methods talk to the database
through database.get_connection(). This keeps the menu code, the business
logic, and the database access cleanly separated.

Note: string formatting uses .format() instead of f-strings throughout,
so this runs on Python 3.4+ (f-strings require 3.6+).
"""

from datetime import date, datetime, timedelta
from collections import OrderedDict

from database import get_connection


class User:
    """Handles authentication."""

    @staticmethod
    def authenticate(username, password):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "SELECT id, username, role FROM users WHERE username = ? AND password = ?",
            (username, password),
        )
        row = cur.fetchone()
        conn.close()
        return dict(row) if row else None


class ClassRoom:
    """CRUD for classes/subjects."""

    @staticmethod
    def create(name):
        conn = get_connection()
        cur = conn.cursor()
        try:
            cur.execute("INSERT INTO classes (name) VALUES (?)", (name,))
            conn.commit()
            return cur.lastrowid
        except Exception as e:
            print("Could not create class: {}".format(e))
            return None
        finally:
            conn.close()

    @staticmethod
    def get_all():
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM classes ORDER BY name")
        rows = [dict(r) for r in cur.fetchall()]
        conn.close()
        return rows

    @staticmethod
    def find_by_id(class_id):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM classes WHERE id = ?", (class_id,))
        row = cur.fetchone()
        conn.close()
        return dict(row) if row else None

    @staticmethod
    def rename(class_id, new_name):
        """Rename a class. Returns True on success, False if name is taken or class doesn't exist."""
        conn = get_connection()
        cur = conn.cursor()
        try:
            existing = ClassRoom.find_by_id(class_id)
            if not existing:
                print("Class not found.")
                return False
            cur.execute("UPDATE classes SET name = ? WHERE id = ?", (new_name, class_id))
            conn.commit()
            return True
        except Exception as e:
            print("Could not rename class: {}".format(e))
            return False
        finally:
            conn.close()

    @staticmethod
    def delete(class_id):
        """
        Delete a class. Students in this class have their class_id set to
        NULL automatically (ON DELETE SET NULL FK), so no students are lost.
        Returns True on success, False if the class doesn't exist.
        """
        conn = get_connection()
        cur = conn.cursor()
        try:
            existing = ClassRoom.find_by_id(class_id)
            if not existing:
                print("Class not found.")
                return False
            cur.execute("DELETE FROM classes WHERE id = ?", (class_id,))
            conn.commit()
            return True
        except Exception as e:
            print("Could not delete class: {}".format(e))
            return False
        finally:
            conn.close()


class Student:
    """
    CRUD for students.

    Improvements in this version (Member 1 - student management polish):
      - name validation (no blank/whitespace-only names)
      - duplicate-name checking (case-insensitive), so the same student
        can't accidentally be added twice
      - class_id validation (must refer to a real class if provided)
      - clear, specific error messages returned to the caller instead of
        silent failures or raw DB exceptions
      - create()/update()/delete() now all return a (success, message)
        tuple so main.py can show the user exactly what happened
    """

    @staticmethod
    def _name_exists(name, exclude_id=None):
        """Case-insensitive duplicate-name check. Optionally excludes one student id (used by update)."""
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT id FROM students WHERE LOWER(name) = LOWER(?)", (name,))
        rows = cur.fetchall()
        conn.close()
        for row in rows:
            if exclude_id is None or row["id"] != exclude_id:
                return True
        return False

    @staticmethod
    def create(name, class_id):
        """
        Add a new student.
        Returns (student_id, message) on success, (None, error_message) on failure.
        """
        if name is None or not name.strip():
            return None, "Student name cannot be empty."
        name = name.strip()

        if Student._name_exists(name):
            return None, "A student named '{}' already exists. Use a different name " \
                          "or update the existing record instead.".format(name)

        if class_id is not None and ClassRoom.find_by_id(class_id) is None:
            return None, "Class ID {} does not exist.".format(class_id)

        conn = get_connection()
        cur = conn.cursor()
        try:
            cur.execute("INSERT INTO students (name, class_id) VALUES (?, ?)", (name, class_id))
            conn.commit()
            new_id = cur.lastrowid
            return new_id, "Student '{}' added with ID {}.".format(name, new_id)
        except Exception as e:
            return None, "Could not add student: {}".format(e)
        finally:
            conn.close()

    @staticmethod
    def get_all():
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT students.id, students.name, classes.name AS class_name, students.class_id
            FROM students
            LEFT JOIN classes ON students.class_id = classes.id
            ORDER BY students.name
        """)
        rows = [dict(r) for r in cur.fetchall()]
        conn.close()
        return rows

    @staticmethod
    def get_by_class(class_id):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM students WHERE class_id = ? ORDER BY name", (class_id,))
        rows = [dict(r) for r in cur.fetchall()]
        conn.close()
        return rows

    @staticmethod
    def find_by_id(student_id):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM students WHERE id = ?", (student_id,))
        row = cur.fetchone()
        conn.close()
        return dict(row) if row else None

    @staticmethod
    def update(student_id, name=None, class_id=None):
        """
        Update a student's name and/or class.
        Returns (True, message) on success, (False, error_message) on failure.
        """
        existing = Student.find_by_id(student_id)
        if not existing:
            return False, "Student ID {} not found.".format(student_id)

        if name is not None:
            if not name.strip():
                return False, "New name cannot be empty."
            name = name.strip()
            if Student._name_exists(name, exclude_id=student_id):
                return False, "Another student is already named '{}'. Choose a different name.".format(name)

        if class_id is not None and ClassRoom.find_by_id(class_id) is None:
            return False, "Class ID {} does not exist.".format(class_id)

        conn = get_connection()
        cur = conn.cursor()
        try:
            if name is not None:
                cur.execute("UPDATE students SET name = ? WHERE id = ?", (name, student_id))
            if class_id is not None:
                cur.execute("UPDATE students SET class_id = ? WHERE id = ?", (class_id, student_id))
            conn.commit()
            return True, "Student ID {} updated.".format(student_id)
        except Exception as e:
            return False, "Could not update student: {}".format(e)
        finally:
            conn.close()

    @staticmethod
    def delete(student_id):
        """
        Delete a student. Returns (True, message) on success,
        (False, error_message) if the student doesn't exist.
        """
        existing = Student.find_by_id(student_id)
        if not existing:
            return False, "Student ID {} not found.".format(student_id)

        conn = get_connection()
        cur = conn.cursor()
        try:
            cur.execute("DELETE FROM students WHERE id = ?", (student_id,))
            conn.commit()
            return True, "Student '{}' (ID {}) removed.".format(existing["name"], student_id)
        except Exception as e:
            return False, "Could not remove student: {}".format(e)
        finally:
            conn.close()


class Attendance:
    """CRUD for attendance records."""

    @staticmethod
    def mark(student_id, date, status):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO attendance (student_id, date, status) VALUES (?, ?, ?)",
            (student_id, date, status),
        )
        conn.commit()
        conn.close()

    @staticmethod
    def get_for_student(student_id):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "SELECT * FROM attendance WHERE student_id = ? ORDER BY date DESC", (student_id,)
        )
        rows = [dict(r) for r in cur.fetchall()]
        conn.close()
        return rows

    @staticmethod
    def attendance_rate(student_id):
        """Returns the percentage of 'present' or 'late' records out of all records."""
        records = Attendance.get_for_student(student_id)
        if not records:
            return None
        present = sum(1 for r in records if r["status"] in ("present", "late"))
        return round((present / len(records)) * 100, 1)

    # ---------------- Trend reporting (multi-day view) ----------------
    # These additions let the app show more than a single overall rate:
    # they break attendance into a week-by-week timeline, say whether the
    # trend is improving/declining, and surface the student's current
    # consecutive present/absent/late streak.

    @staticmethod
    def get_recent(student_id, days=30):
        """Return attendance records for a student from the last `days` days, oldest first."""
        conn = get_connection()
        cur = conn.cursor()
        cutoff = (date.today() - timedelta(days=days)).isoformat()
        cur.execute(
            "SELECT * FROM attendance WHERE student_id = ? AND date >= ? ORDER BY date ASC",
            (student_id, cutoff),
        )
        rows = [dict(r) for r in cur.fetchall()]
        conn.close()
        return rows

    @staticmethod
    def weekly_breakdown(student_id, days=28):
        """
        Group recent attendance into calendar weeks (Mon-Sun) and compute the
        attendance rate for each week, oldest week first.

        Returns a list of dicts, one per week that has at least one record:
            {week_start, week_end, present, absent, late, total, rate}
        """
        records = Attendance.get_recent(student_id, days)
        weeks = OrderedDict()

        for r in records:
            d = datetime.strptime(r["date"], "%Y-%m-%d").date()
            week_start = d - timedelta(days=d.weekday())  # Monday of that week
            key = week_start.isoformat()
            if key not in weeks:
                weeks[key] = {"week_start": key, "present": 0, "absent": 0, "late": 0, "total": 0}
            weeks[key][r["status"]] += 1
            weeks[key]["total"] += 1

        breakdown = []
        for key, data in weeks.items():
            present_or_late = data["present"] + data["late"]
            data["rate"] = round((present_or_late / data["total"]) * 100, 1) if data["total"] else None
            week_start_date = datetime.strptime(key, "%Y-%m-%d").date()
            data["week_end"] = (week_start_date + timedelta(days=6)).isoformat()
            breakdown.append(data)
        return breakdown

    @staticmethod
    def trend_direction(student_id, days=28):
        """
        Compare the attendance rate in the first half of the period to the
        second half to describe whether attendance is improving, declining,
        or stable over time.

        Returns (direction, delta):
            direction is 'improving', 'declining', 'stable', or None if there
            isn't enough data yet (fewer than 4 records in the window).
            delta is the percentage-point change, second half minus first half.
        """
        records = Attendance.get_recent(student_id, days)
        if len(records) < 4:
            return None, None

        midpoint = len(records) // 2
        first_half, second_half = records[:midpoint], records[midpoint:]

        def rate(recs):
            present = sum(1 for r in recs if r["status"] in ("present", "late"))
            return (present / len(recs)) * 100 if recs else 0.0

        delta = round(rate(second_half) - rate(first_half), 1)
        if delta > 5:
            direction = "improving"
        elif delta < -5:
            direction = "declining"
        else:
            direction = "stable"
        return direction, delta

    @staticmethod
    def current_streak(student_id):
        """
        Returns (status, count) describing the student's current run of
        consecutive identical statuses, based on the most recent records.
        E.g. ('absent', 3) means the last 3 recorded days were all absences.
        Returns (None, 0) if there are no records.
        """
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "SELECT status FROM attendance WHERE student_id = ? ORDER BY date DESC",
            (student_id,),
        )
        rows = cur.fetchall()
        conn.close()
        if not rows:
            return None, 0

        streak_status = rows[0]["status"]
        count = 0
        for row in rows:
            if row["status"] != streak_status:
                break
            count += 1
        return streak_status, count


class Grade:
    """CRUD for grade/assessment records."""

    @staticmethod
    def record(student_id, subject, score, date):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO grades (student_id, subject, score, date) VALUES (?, ?, ?, ?)",
            (student_id, subject, score, date),
        )
        conn.commit()
        conn.close()

    @staticmethod
    def get_for_student(student_id):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT * FROM grades WHERE student_id = ? ORDER BY date DESC", (student_id,))
        rows = [dict(r) for r in cur.fetchall()]
        conn.close()
        return rows

    @staticmethod
    def average(student_id):
        records = Grade.get_for_student(student_id)
        if not records:
            return None
        return round(sum(r["score"] for r in records) / len(records), 1)


class Report:
    """Aggregate/reporting logic - combines attendance + grades to flag at-risk students."""

    ATTENDANCE_THRESHOLD = 75.0  # below this % is flagged
    GRADE_THRESHOLD = 50.0       # below this average is flagged

    @staticmethod
    def student_summary(student_id):
        student = Student.find_by_id(student_id)
        if not student:
            return None
        att_rate = Attendance.attendance_rate(student_id)
        grade_avg = Grade.average(student_id)

        reasons = []
        attendance_low = att_rate is not None and att_rate < Report.ATTENDANCE_THRESHOLD
        grade_low = grade_avg is not None and grade_avg < Report.GRADE_THRESHOLD

        if attendance_low:
            reasons.append("low attendance ({}%)".format(att_rate))
        if grade_low:
            reasons.append("low grade average ({})".format(grade_avg))

        if not reasons:
            if att_rate is None and grade_avg is None:
                risk_level = "insufficient_data"
            else:
                risk_level = "stable"
        elif len(reasons) >= 2:
            risk_level = "critical"
        else:
            risk_level = "warning"

        return {
            "student": student,
            "attendance_rate": att_rate,
            "grade_average": grade_avg,
            "at_risk": risk_level in ("warning", "critical"),
            "risk_level": risk_level,
            "reasons": reasons,
        }

    @staticmethod
    def class_summary(class_id):
        students = Student.get_by_class(class_id)
        return [Report.student_summary(s["id"]) for s in students]

    @staticmethod
    def attendance_trend(student_id, days=28):
        """
        Multi-day attendance trend report for one student: weekly breakdown,
        overall direction, and current streak. Returns None if the student
        doesn't exist.
        """
        student = Student.find_by_id(student_id)
        if not student:
            return None

        direction, delta = Attendance.trend_direction(student_id, days=days)
        streak_status, streak_count = Attendance.current_streak(student_id)

        return {
            "student": student,
            "weeks": Attendance.weekly_breakdown(student_id, days=days),
            "direction": direction,
            "delta": delta,
            "streak_status": streak_status,
            "streak_count": streak_count,
        }
