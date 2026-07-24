# EduTrack — School Attendance & Grade Register

A command-line, menu-driven Python application (PLP-2) that helps teachers
manage attendance and grades, and automatically flags at-risk students.
Built for the "Education" GCGO.

## How to run

```
python3 main.py
```

Demo logins (seeded automatically on first run):
- Teacher/Admin: `admin` / `admin123`
- Student (view-only): `student` / `student123`

The database file `edutrack.db` is created automatically the first time you
run the app. Delete it any time to reset all data.

## Project structure (architecture)

```
edutrack/
├── database.py   # DATA LAYER: SQLite connection + table schema only
├── models.py     # LOGIC LAYER: OOP classes, all CRUD + reporting logic
├── main.py       # CLI LAYER: menus, input/output, login, role routing
└── README.md
```

This 3-layer separation is intentional and matches PLP-2's architecture
rubric: `main.py` never touches SQL directly — it only calls methods on
the classes in `models.py`, which are the only code that talks to
`database.py`.

## Where things live (for the QA session)

| Feature | File | Class / function |
|---|---|---|
| Login / authentication | `models.py` | `User.authenticate()` |
| Add/update/remove students | `models.py` | `Student` class |
| Add classes | `models.py` | `ClassRoom` class |
| Mark attendance | `models.py` | `Attendance.mark()` |
| Record grades | `models.py` | `Grade.record()` |
| At-risk flagging logic | `models.py` | `Report.student_summary()` (see `ATTENDANCE_THRESHOLD` / `GRADE_THRESHOLD`) |
| Table schema (SQL) | `database.py` | `initialize_database()` |
| Menus / role routing | `main.py` | `teacher_main_menu()` / `student_main_menu()` |

## Database schema

- `users(id, username, password, role)`
- `classes(id, name)`
- `students(id, name, class_id)` → FK to `classes`
- `attendance(id, student_id, date, status)` → FK to `students`
- `grades(id, student_id, subject, score, date)` → FK to `students`

## Suggested next steps for the group (dividing work for GitHub commits)

Each person should take one feature area, commit it directly (or via a
short-lived branch merged same day) into `main` so every member has
visible, meaningful commits:

1. **Student management polish** — input validation, duplicate-name checks
2. **Class management polish** — delete/rename classes, cascade handling
3. **Attendance reports** — attendance trends over time, per-class % chart
4. **Grade reports** — subject-by-subject breakdown, class average
5. **Student role expansion** — link login username to a specific student
   record instead of typing an ID (real auth-to-student mapping)
6. **Testing** — write a few test cases per module
7. **Documentation / demo script** — prepare the 15-minute walkthrough

## Presentation checklist (Jul 27)

- [ ] Everyone can run `python3 main.py` on their own machine
- [ ] Walk through both roles (teacher CRUD + student view-only)
- [ ] Know where each feature's logic lives (table above)
- [ ] Confirm all commits are merged into `main`, not sitting on branches
