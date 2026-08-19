"""
db.py — mock ERP database (SQLite) for XYZ AI.

This simulates the "mock APIs" that a real School ERP would expose.
XYZ AI never talks to this file directly for privileged data — every
read/write goes through tools.py, which is only reachable after the
permissions gate in permissions.py approves the action.
"""
import sqlite3
import uuid
import os
from datetime import date, timedelta
from contextlib import contextmanager

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "xyz_ai.db")
DB_PATH = os.path.abspath(DB_PATH)

# Static school-profile facts — not sensitive, safe for every role. Still
# served through tools.get_school_info() rather than inlined into a prompt
# or the frontend, so the "everything real goes through the tool layer"
# rule has no exceptions.
SCHOOL_INFO = {
    "name": "Greenwood Public School",
    "address": "12 Lake View Road, Bengaluru",
    "phone": "+91 80 4567 8900",
    "email": "info@greenwoodschool.example",
    "timings": "8:00 AM – 2:30 PM, Monday to Friday",
    "academic_year": "2026–2027",
    "principal_name": "Dr. Verma",
}


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db(reset: bool = False):
    if reset and os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    with get_conn() as conn:
        c = conn.cursor()
        c.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('student','parent','teacher','principal')),
                linked_student_id TEXT,
                class_id TEXT,
                email TEXT,
                phone TEXT
            );

            CREATE TABLE IF NOT EXISTS classes (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                teacher_id TEXT
            );

            CREATE TABLE IF NOT EXISTS students (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                class_id TEXT NOT NULL,
                roll_number INTEGER
            );

            CREATE TABLE IF NOT EXISTS attendance_records (
                id TEXT PRIMARY KEY,
                student_id TEXT NOT NULL,
                record_date TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('present','absent')),
                UNIQUE(student_id, record_date)
            );

            CREATE TABLE IF NOT EXISTS escalations (
                id TEXT PRIMARY KEY,
                from_user_id TEXT NOT NULL,
                role TEXT NOT NULL,
                target TEXT NOT NULL CHECK(target IN ('teacher','management')),
                context TEXT,
                status TEXT NOT NULL DEFAULT 'submitted',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS subjects (
                id TEXT PRIMARY KEY,
                class_id TEXT NOT NULL,
                name TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS grades (
                id TEXT PRIMARY KEY,
                student_id TEXT NOT NULL,
                subject TEXT NOT NULL,
                term TEXT NOT NULL,
                score INTEGER NOT NULL,
                grade_letter TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS timetable (
                id TEXT PRIMARY KEY,
                class_id TEXT NOT NULL,
                day_of_week TEXT NOT NULL,
                period INTEGER NOT NULL,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                subject TEXT NOT NULL,
                teacher_name TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS assignments (
                id TEXT PRIMARY KEY,
                class_id TEXT NOT NULL,
                subject TEXT NOT NULL,
                title TEXT NOT NULL,
                due_date TEXT NOT NULL,
                description TEXT
            );

            CREATE TABLE IF NOT EXISTS exams (
                id TEXT PRIMARY KEY,
                class_id TEXT NOT NULL,
                subject TEXT NOT NULL,
                exam_date TEXT NOT NULL,
                exam_type TEXT NOT NULL
            );
            """
        )

        # Idempotent seed — only seed if empty
        existing = c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if existing > 0:
            return

        # Classes
        c.execute("INSERT INTO classes (id, name, teacher_id) VALUES (?, ?, ?)",
                   ("class_1", "Grade 8 - A", "user_teacher_1"))

        # Students
        students = [
            ("student_1", "Rahul Sharma", "class_1", 1),
            ("student_2", "Ananya Iyer", "class_1", 2),
            ("student_3", "Kabir Singh", "class_1", 3),
        ]
        c.executemany("INSERT INTO students (id, name, class_id, roll_number) VALUES (?, ?, ?, ?)", students)

        # Users (mock auth — no passwords, this is a demo identity picker)
        users = [
            ("user_student_1", "Rahul Sharma", "student", "student_1", None, "rahul.sharma@student.greenwood.example", None),
            ("user_parent_1", "Mrs. Sharma", "parent", "student_1", None, "sharma.parent@greenwood.example", "+91 98765 43210"),
            ("user_teacher_1", "Ms. Kapoor", "teacher", None, "class_1", "kapoor.teacher@greenwood.example", "+91 98111 22334"),
            ("user_principal_1", "Dr. Verma", "principal", None, None, "verma.principal@greenwood.example", "+91 98222 33445"),
        ]
        c.executemany(
            "INSERT INTO users (id, name, role, linked_student_id, class_id, email, phone) VALUES (?, ?, ?, ?, ?, ?, ?)",
            users,
        )

        # Attendance history: last 20 school days, mostly present
        today = date.today()
        for sid, _, _, _ in students:
            for i in range(20):
                d = today - timedelta(days=i)
                if d.weekday() >= 5:  # skip weekends
                    continue
                status = "present"
                # Rahul has a couple of absences to make numbers realistic
                if sid == "student_1" and i in (2, 7):
                    status = "absent"
                c.execute(
                    "INSERT OR IGNORE INTO attendance_records (id, student_id, record_date, status) VALUES (?, ?, ?, ?)",
                    (str(uuid.uuid4()), sid, d.isoformat(), status),
                )

        # Subjects
        subject_names = ["Mathematics", "Science", "English", "Social Studies", "Hindi"]
        c.executemany(
            "INSERT INTO subjects (id, class_id, name) VALUES (?, ?, ?)",
            [(str(uuid.uuid4()), "class_1", name) for name in subject_names],
        )

        # Grades — one term, varied but plausible scores per student/subject
        def _letter(score: int) -> str:
            if score >= 90:
                return "A+"
            if score >= 80:
                return "A"
            if score >= 70:
                return "B"
            if score >= 60:
                return "C"
            return "D"

        grade_rows = {
            "student_1": [78, 85, 91, 74, 88],   # Rahul Sharma
            "student_2": [92, 95, 89, 90, 93],   # Ananya Iyer
            "student_3": [65, 70, 72, 68, 75],   # Kabir Singh
        }
        for sid, scores in grade_rows.items():
            for subject, score in zip(subject_names, scores):
                c.execute(
                    "INSERT INTO grades (id, student_id, subject, term, score, grade_letter) VALUES (?, ?, ?, ?, ?, ?)",
                    (str(uuid.uuid4()), sid, subject, "Term 1", score, _letter(score)),
                )

        # Timetable — Mon-Fri, 5 periods/day, rotating through the subject list
        days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
        period_times = [("9:00 AM", "9:45 AM"), ("9:45 AM", "10:30 AM"), ("10:45 AM", "11:30 AM"),
                         ("11:30 AM", "12:15 PM"), ("1:00 PM", "1:45 PM")]
        for day_idx, day in enumerate(days):
            for period_idx, (start, end) in enumerate(period_times):
                subject = subject_names[(day_idx + period_idx) % len(subject_names)]
                c.execute(
                    """INSERT INTO timetable (id, class_id, day_of_week, period, start_time, end_time, subject, teacher_name)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (str(uuid.uuid4()), "class_1", day, period_idx + 1, start, end, subject, "Ms. Kapoor"),
                )

        # Assignments — a mix of overdue, due-soon, and upcoming
        assignments = [
            ("Mathematics", "Worksheet: Linear Equations Ch.4", today + timedelta(days=3),
             "Solve all 12 problems and show your working."),
            ("Science", "Project: Simple Machines", today + timedelta(days=7),
             "Build a working model and write a one-page summary."),
            ("English", "Essay: My Favourite Book", today - timedelta(days=1),
             "500-word essay, submitted via the class folder."),
        ]
        for subject, title, due, desc in assignments:
            c.execute(
                "INSERT INTO assignments (id, class_id, subject, title, due_date, description) VALUES (?, ?, ?, ?, ?, ?)",
                (str(uuid.uuid4()), "class_1", subject, title, due.isoformat(), desc),
            )

        # Exams — upcoming unit tests
        exams = [
            ("Science", today + timedelta(days=5), "Unit Test"),
            ("Mathematics", today + timedelta(days=12), "Mid-Term"),
        ]
        for subject, exam_date, exam_type in exams:
            c.execute(
                "INSERT INTO exams (id, class_id, subject, exam_date, exam_type) VALUES (?, ?, ?, ?, ?)",
                (str(uuid.uuid4()), "class_1", subject, exam_date.isoformat(), exam_type),
            )


def find_user(user_id: str):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return dict(row) if row else None


def list_users():
    with get_conn() as conn:
        rows = conn.execute("SELECT id, name, role FROM users").fetchall()
        return [dict(r) for r in rows]


def find_student_by_name(name: str):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM students WHERE lower(name) LIKE ?", (f"%{name.lower()}%",)
        ).fetchone()
        return dict(row) if row else None


def find_student(student_id: str):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM students WHERE id = ?", (student_id,)).fetchone()
        return dict(row) if row else None


def get_class(class_id: str):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM classes WHERE id = ?", (class_id,)).fetchone()
        return dict(row) if row else None


def get_students_in_class(class_id: str):
    with get_conn() as conn:
        rows = conn.execute("SELECT id, name FROM students WHERE class_id = ?", (class_id,)).fetchall()
        return [dict(r) for r in rows]


def get_subjects_for_class(class_id: str):
    with get_conn() as conn:
        rows = conn.execute("SELECT name FROM subjects WHERE class_id = ?", (class_id,)).fetchall()
        return [r["name"] for r in rows]


def get_grades_for_student(student_id: str):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT subject, term, score, grade_letter FROM grades WHERE student_id = ? ORDER BY subject",
            (student_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def get_timetable_for_class(class_id: str):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT day_of_week, period, start_time, end_time, subject, teacher_name FROM timetable "
            "WHERE class_id = ? ORDER BY "
            "CASE day_of_week WHEN 'Monday' THEN 1 WHEN 'Tuesday' THEN 2 WHEN 'Wednesday' THEN 3 "
            "WHEN 'Thursday' THEN 4 WHEN 'Friday' THEN 5 ELSE 6 END, period",
            (class_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def get_assignments_for_class(class_id: str):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT subject, title, due_date, description FROM assignments WHERE class_id = ? ORDER BY due_date",
            (class_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def get_exams_for_class(class_id: str):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT subject, exam_date, exam_type FROM exams WHERE class_id = ? ORDER BY exam_date",
            (class_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def get_teacher_for_class(class_id: str):
    with get_conn() as conn:
        row = conn.execute(
            """SELECT u.name, u.email, u.phone FROM classes c
               JOIN users u ON u.id = c.teacher_id
               WHERE c.id = ?""",
            (class_id,),
        ).fetchone()
        return dict(row) if row else None


def get_school_info():
    return dict(SCHOOL_INFO)


def get_attendance_days(student_id: str, limit: int = 14):
    """Most recent recorded school days for this student, oldest first —
    backs the dashboard's attendance trend chart and weekly table."""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT record_date, status FROM attendance_records WHERE student_id = ? "
            "ORDER BY record_date DESC LIMIT ?",
            (student_id, limit),
        ).fetchall()
    days = [dict(r) for r in rows]
    days.reverse()
    for d in days:
        d["weekday"] = date.fromisoformat(d["record_date"]).strftime("%a")
    return days
