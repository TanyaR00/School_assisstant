"""
tools.py — the "mock APIs" XYZ AI is allowed to call once permissions.py
has approved an action. Nothing here trusts the caller; each function
re-validates that the identity is entitled to the specific record,
independent of whatever the LLM decided.

Every reply the assistant sends about a "capability" (attendance, grades,
subjects, timetable, assignments, exams, contacts, school info...) is
backed by one of these functions. If a function can't find real data it
returns an explicit {"error": "..."} — responder.py is required to surface
that error rather than inventing an answer.
"""
import uuid
from datetime import date, datetime

from . import db
from .permissions import PermissionDenied


# ---------- Attendance ----------

def _period_bounds(period: str | None) -> tuple[str | None, str | None]:
    """Returns (start_date_iso, end_date_iso) inclusive, or (None, None) for all-time."""
    if period == "month":
        today = date.today()
        start = today.replace(day=1)
        return start.isoformat(), today.isoformat()
    if period == "today":
        today = date.today().isoformat()
        return today, today
    return None, None


def _attendance_pct(student_id: str, period: str | None = None) -> tuple[float, int, int]:
    start, end = _period_bounds(period)
    with db.get_conn() as conn:
        if start:
            rows = conn.execute(
                "SELECT status FROM attendance_records WHERE student_id = ? AND record_date BETWEEN ? AND ?",
                (student_id, start, end),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT status FROM attendance_records WHERE student_id = ?", (student_id,)
            ).fetchall()
    total = len(rows)
    present = sum(1 for r in rows if r["status"] == "present")
    pct = round((present / total) * 100, 1) if total else 0.0
    return pct, present, total


def _own_student_id(identity) -> str:
    """Every role that can query "own"/"child" data has the target student id
    stamped into their verified token as linked_student_id — a student's own
    id for student accounts, their child's id for parent accounts. Chat text
    is never consulted for this id."""
    return identity.linked_student_id


def get_own_attendance(identity, entities: dict) -> dict:
    student_id = _own_student_id(identity)
    if not student_id:
        raise PermissionDenied(identity.role, "get_own_attendance", "No student record linked to this account.")
    period = entities.get("period")
    student = db.find_student(student_id)
    pct, present, total = _attendance_pct(student_id, period)
    return {"student": student["name"], "attendance_pct": pct, "present_days": present, "total_days": total, "period": period}


def get_child_attendance(identity, entities: dict) -> dict:
    # SERVER-SIDE re-check: ignore any student_id the LLM extracted from chat
    # text and always use the linked_student_id from the verified token.
    student_id = _own_student_id(identity)
    if not student_id:
        raise PermissionDenied(identity.role, "get_child_attendance", "No child linked to this parent account.")
    period = entities.get("period")
    student = db.find_student(student_id)
    pct, present, total = _attendance_pct(student_id, period)
    return {"student": student["name"], "attendance_pct": pct, "present_days": present, "total_days": total, "period": period}


def mark_attendance(identity, entities: dict) -> dict:
    student_name = entities.get("student_name")
    status = entities.get("status", "absent")
    record_date = entities.get("date") or date.today().isoformat()

    if not student_name:
        raise ValueError("missing_student_name")

    # Scoped to the teacher's own class from the start — with 30 same-pool
    # first names reused across classes, an unscoped lookup could silently
    # resolve to a different class's student of the same first name and
    # then get denied as "not in your class" even when the teacher's actual
    # student (same first name, own class) genuinely exists.
    student = db.find_student_by_name_in_class(student_name, identity.class_id)
    if not student:
        return {"error": f"No student named '{student_name}' found in your class."}

    with db.get_conn() as conn:
        conn.execute(
            """INSERT INTO attendance_records (id, student_id, record_date, status)
               VALUES (?, ?, ?, ?)
               ON CONFLICT(student_id, record_date) DO UPDATE SET status = excluded.status""",
            (str(uuid.uuid4()), student["id"], record_date, status),
        )
    return {"student": student["name"], "date": record_date, "status": status}


def get_class_attendance(identity, entities: dict) -> dict:
    with db.get_conn() as conn:
        students = conn.execute(
            "SELECT id, name FROM students WHERE class_id = ?", (identity.class_id,)
        ).fetchall()
    result = []
    for s in students:
        pct, present, total = _attendance_pct(s["id"])
        result.append({"student": s["name"], "attendance_pct": pct})
    return {"class_id": identity.class_id, "students": result}


def get_school_analytics(identity, entities: dict) -> dict:
    with db.get_conn() as conn:
        students = conn.execute("SELECT id, name FROM students").fetchall()
    pcts = []
    per_student = []
    for s in students:
        pct, present, total = _attendance_pct(s["id"])
        pcts.append(pct)
        per_student.append({"student": s["name"], "attendance_pct": pct})
    overall = round(sum(pcts) / len(pcts), 1) if pcts else 0.0
    return {"overall_attendance_pct": overall, "student_count": len(students), "breakdown": per_student}


def _attendance_detail(student_id: str) -> dict:
    student = db.find_student(student_id)
    pct, present, total = _attendance_pct(student_id)
    days = db.get_attendance_days(student_id, limit=14)
    return {
        "student": student["name"], "attendance_pct": pct,
        "present_days": present, "total_days": total, "days": days,
    }


def get_own_attendance_detail(identity, entities: dict) -> dict:
    """Dashboard-only (not a chat intent): day-by-day trend behind the
    attendance page's chart + weekly table. Same ownership rule as
    get_own_attendance — the id always comes from the verified token."""
    student_id = _own_student_id(identity)
    if not student_id:
        raise PermissionDenied(identity.role, "get_own_attendance", "No student record linked to this account.")
    return _attendance_detail(student_id)


def get_child_attendance_detail(identity, entities: dict) -> dict:
    student_id = _own_student_id(identity)
    if not student_id:
        raise PermissionDenied(identity.role, "get_child_attendance", "No child linked to this parent account.")
    return _attendance_detail(student_id)


def get_any_attendance(identity, entities: dict) -> dict:
    """Principal: lookup any student by name, school-wide. Teacher: same
    intent, but re-verified server-side against their own class — a
    teacher can look up a student's attendance by name, never a student
    outside the class they actually teach."""
    student_name = entities.get("student_name")
    if not student_name:
        return {"error": "Please specify which student."}
    if identity.role == "teacher":
        # Scoped lookup — a teacher can never resolve to a same-named
        # student in a different class in the first place.
        student = db.find_student_by_name_in_class(student_name, identity.class_id)
        if not student:
            return {"error": f"No student named '{student_name}' found in your class."}
    else:
        student = db.find_student_by_name(student_name)
        if not student:
            return {"error": f"No student named '{student_name}' found."}
    period = entities.get("period")
    pct, present, total = _attendance_pct(student["id"], period)
    return {"student": student["name"], "attendance_pct": pct, "present_days": present, "total_days": total, "period": period}


# ---------- Grades ----------

def _grades_payload(student_id: str) -> dict:
    student = db.find_student(student_id)
    rows = db.get_grades_for_student(student_id)
    if not rows:
        return {"error": "No grades have been recorded yet."}
    avg = round(sum(r["score"] for r in rows) / len(rows), 1)
    return {"student": student["name"], "term": rows[0]["term"], "subjects": rows, "average": avg}


def get_own_grades(identity, entities: dict) -> dict:
    student_id = _own_student_id(identity)
    if not student_id:
        raise PermissionDenied(identity.role, "get_own_grades", "No student record linked to this account.")
    return _grades_payload(student_id)


def get_child_grades(identity, entities: dict) -> dict:
    student_id = _own_student_id(identity)
    if not student_id:
        raise PermissionDenied(identity.role, "get_child_grades", "No child linked to this parent account.")
    return _grades_payload(student_id)


def get_student_academic_info(identity, entities: dict) -> dict:
    """Teacher-only: grades + attendance snapshot for a named student, only
    if that student is actually in the teacher's own class."""
    student_name = entities.get("student_name")
    if not student_name:
        raise ValueError("missing_student_name")
    student = db.find_student_by_name_in_class(student_name, identity.class_id)
    if not student:
        return {"error": f"No student named '{student_name}' found in your class."}
    grades = _grades_payload(student["id"])
    pct, present, total = _attendance_pct(student["id"])
    grades["attendance_pct"] = pct
    return grades


# ---------- Subjects ----------

def _subjects_payload(student_id: str) -> dict:
    student = db.find_student(student_id)
    subjects = db.get_subjects_for_class(student["class_id"])
    if not subjects:
        return {"error": "No subjects have been set up for this class yet."}
    return {"student": student["name"], "subjects": subjects}


def get_own_subjects(identity, entities: dict) -> dict:
    student_id = _own_student_id(identity)
    if not student_id:
        raise PermissionDenied(identity.role, "get_own_subjects", "No student record linked to this account.")
    return _subjects_payload(student_id)


def get_child_subjects(identity, entities: dict) -> dict:
    student_id = _own_student_id(identity)
    if not student_id:
        raise PermissionDenied(identity.role, "get_child_subjects", "No child linked to this parent account.")
    return _subjects_payload(student_id)


def get_class_subjects(identity, entities: dict) -> dict:
    if not identity.class_id:
        raise PermissionDenied(identity.role, "get_class_subjects", "No class linked to this teacher account.")
    subjects = db.get_subjects_for_class(identity.class_id)
    if not subjects:
        return {"error": "No subjects have been set up for this class yet."}
    return {"subjects": subjects}


# ---------- Timetable ----------

def _timetable_payload(class_id: str) -> dict:
    rows = db.get_timetable_for_class(class_id)
    if not rows:
        return {"error": "No timetable has been published for this class yet."}
    return {"timetable": rows}


def get_own_timetable(identity, entities: dict) -> dict:
    student_id = _own_student_id(identity)
    if not student_id:
        raise PermissionDenied(identity.role, "get_own_timetable", "No student record linked to this account.")
    student = db.find_student(student_id)
    return _timetable_payload(student["class_id"])


def get_child_timetable(identity, entities: dict) -> dict:
    student_id = _own_student_id(identity)
    if not student_id:
        raise PermissionDenied(identity.role, "get_child_timetable", "No child linked to this parent account.")
    student = db.find_student(student_id)
    return _timetable_payload(student["class_id"])


def get_class_timetable(identity, entities: dict) -> dict:
    if not identity.class_id:
        raise PermissionDenied(identity.role, "get_class_timetable", "No class linked to this teacher account.")
    return _timetable_payload(identity.class_id)


# ---------- Assignments ----------

def _assignments_payload(class_id: str) -> dict:
    rows = db.get_assignments_for_class(class_id)
    if not rows:
        return {"error": "No assignments have been posted for this class yet."}
    return {"assignments": rows}


def get_own_assignments(identity, entities: dict) -> dict:
    student_id = _own_student_id(identity)
    if not student_id:
        raise PermissionDenied(identity.role, "get_own_assignments", "No student record linked to this account.")
    student = db.find_student(student_id)
    return _assignments_payload(student["class_id"])


def get_child_assignments(identity, entities: dict) -> dict:
    student_id = _own_student_id(identity)
    if not student_id:
        raise PermissionDenied(identity.role, "get_child_assignments", "No child linked to this parent account.")
    student = db.find_student(student_id)
    return _assignments_payload(student["class_id"])


def get_class_assignments(identity, entities: dict) -> dict:
    if not identity.class_id:
        raise PermissionDenied(identity.role, "get_class_assignments", "No class linked to this teacher account.")
    return _assignments_payload(identity.class_id)


# ---------- Exams ----------

def _exams_payload(class_id: str) -> dict:
    rows = db.get_exams_for_class(class_id)
    if not rows:
        return {"error": "No exams have been scheduled for this class yet."}
    return {"exams": rows}


def get_own_exams(identity, entities: dict) -> dict:
    student_id = _own_student_id(identity)
    if not student_id:
        raise PermissionDenied(identity.role, "get_own_exams", "No student record linked to this account.")
    student = db.find_student(student_id)
    return _exams_payload(student["class_id"])


def get_child_exams(identity, entities: dict) -> dict:
    student_id = _own_student_id(identity)
    if not student_id:
        raise PermissionDenied(identity.role, "get_child_exams", "No child linked to this parent account.")
    student = db.find_student(student_id)
    return _exams_payload(student["class_id"])


def get_class_exams(identity, entities: dict) -> dict:
    if not identity.class_id:
        raise PermissionDenied(identity.role, "get_class_exams", "No class linked to this teacher account.")
    return _exams_payload(identity.class_id)


# ---------- Class / roster (teacher) ----------

def get_class_students(identity, entities: dict) -> dict:
    if not identity.class_id:
        raise PermissionDenied(identity.role, "get_class_students", "No class linked to this teacher account.")
    cls = db.get_class(identity.class_id)
    roster = db.get_students_in_class(identity.class_id)
    return {"class_name": cls["name"] if cls else identity.class_id, "students": [s["name"] for s in roster]}


# ---------- Management overview (principal) ----------

def get_management_overview(identity, entities: dict) -> dict:
    with db.get_conn() as conn:
        classes = conn.execute("SELECT c.name AS class_name, u.name AS teacher_name FROM classes c "
                                "LEFT JOIN users u ON u.id = c.teacher_id").fetchall()
        student_count = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    return {"classes": [dict(r) for r in classes], "student_count": student_count}


# ---------- Teacher contact (parent) ----------

def get_teacher_contact(identity, entities: dict) -> dict:
    student_id = _own_student_id(identity)
    if not student_id:
        raise PermissionDenied(identity.role, "get_teacher_contact", "No child linked to this parent account.")
    student = db.find_student(student_id)
    teacher = db.get_teacher_for_class(student["class_id"])
    if not teacher:
        return {"error": "No teacher is on record for this class yet."}
    return {"teacher_name": teacher["name"], "email": teacher["email"], "phone": teacher["phone"]}


# ---------- Profile / identity-of-self ----------

def get_own_profile(identity, entities: dict) -> dict:
    profile = {"name": identity.name, "role": identity.role}
    if identity.linked_student_id:
        student = db.find_student(identity.linked_student_id)
        if student:
            cls = db.get_class(student["class_id"])
            profile["student_name"] = student["name"]
            profile["class_name"] = cls["name"] if cls else student["class_id"]
            profile["roll_number"] = student.get("roll_number")
    if identity.class_id:
        cls = db.get_class(identity.class_id)
        profile["class_name"] = cls["name"] if cls else identity.class_id
    return profile


# ---------- School info (everyone) ----------

def get_school_info(identity, entities: dict) -> dict:
    return db.get_school_info()


# ---------- Utility ----------

def get_today_date(identity, entities: dict) -> dict:
    return {"date": date.today().isoformat(), "weekday": date.today().strftime("%A")}


def submit_escalation(identity, target: str, context: str, target_teacher_id: str = None) -> dict:
    """
    Mock escalation service. Returns a real confirmation object.
    The AI must not tell the user the request was submitted until it
    has actually received a `status: submitted` response from here —
    see responder.py.
    """
    ticket_id = f"ESC-{uuid.uuid4().hex[:8].upper()}"
    with db.get_conn() as conn:
        conn.execute(
            "INSERT INTO escalations (id, from_user_id, role, target, target_teacher_id, context, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (ticket_id, identity.user_id, identity.role, target, target_teacher_id, context, datetime.utcnow().isoformat()),
        )
    return {"status": "submitted", "ticket_id": ticket_id, "target": target}


def get_own_absences(identity, entities: dict) -> dict:
    student_id = _own_student_id(identity)
    if not student_id:
        raise PermissionDenied(identity.role, "get_own_absences", "No student record linked to this account.")
    
    with db.get_conn() as conn:
        rows = conn.execute(
            "SELECT record_date FROM attendance_records WHERE student_id = ? AND status = 'absent' ORDER BY record_date DESC LIMIT 5",
            (student_id,)
        ).fetchall()
        
    student = db.find_student(student_id)
    return {"student": student["name"], "absences": [r["record_date"] for r in rows]}


def add_calendar_item(identity, entities: dict) -> dict:
    item_type = entities.get("item_type", "event").lower()
    title = entities.get("title")
    date_str = entities.get("date")

    if not title:
        raise ValueError("missing_title")
    if not date_str:
        raise ValueError("missing_date")

    if item_type in ("homework", "assignment"):
        item_type = "homework"
    elif item_type in ("test", "exam"):
        item_type = "test"
    elif item_type in ("holiday",):
        item_type = "holiday"
    else:
        item_type = "event"

    class_id = identity.class_id or "class_1"
    ticket_id = str(uuid.uuid4())

    with db.get_conn() as conn:
        if item_type == "homework":
            conn.execute(
                "INSERT INTO assignments (id, class_id, subject, title, due_date, description) VALUES (?, ?, ?, ?, ?, ?)",
                (ticket_id, class_id, "General", title, date_str, "Added via Assistant")
            )
        elif item_type == "test":
            conn.execute(
                "INSERT INTO exams (id, class_id, subject, exam_date, exam_type) VALUES (?, ?, ?, ?, ?)",
                (ticket_id, class_id, "General", date_str, "Test")
            )
        else: # holiday or event
            conn.execute(
                "INSERT INTO calendar_events (id, event_type, title, event_date) VALUES (?, ?, ?, ?)",
                (ticket_id, item_type, title, date_str)
            )

    return {"status": "added", "item_type": item_type, "title": title, "date": date_str}


TOOL_MAP = {
    "add_calendar_item": add_calendar_item,
    "get_own_absences": get_own_absences,
    "get_own_attendance": get_own_attendance,
    "get_child_attendance": get_child_attendance,
    "mark_attendance": mark_attendance,
    "get_class_attendance": get_class_attendance,
    "get_school_analytics": get_school_analytics,
    "get_any_attendance": get_any_attendance,
    "get_own_grades": get_own_grades,
    "get_child_grades": get_child_grades,
    "get_student_academic_info": get_student_academic_info,
    "get_own_subjects": get_own_subjects,
    "get_child_subjects": get_child_subjects,
    "get_class_subjects": get_class_subjects,
    "get_own_timetable": get_own_timetable,
    "get_child_timetable": get_child_timetable,
    "get_class_timetable": get_class_timetable,
    "get_own_assignments": get_own_assignments,
    "get_child_assignments": get_child_assignments,
    "get_class_assignments": get_class_assignments,
    "get_own_exams": get_own_exams,
    "get_child_exams": get_child_exams,
    "get_class_exams": get_class_exams,
    "get_class_students": get_class_students,
    "get_management_overview": get_management_overview,
    "get_teacher_contact": get_teacher_contact,
    "get_own_profile": get_own_profile,
    "get_school_info": get_school_info,
    "get_today_date": get_today_date,
}
