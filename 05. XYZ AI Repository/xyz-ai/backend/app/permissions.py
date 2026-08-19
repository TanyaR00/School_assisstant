"""
permissions.py — the application-layer authorization gate.

THIS IS THE SECURITY BOUNDARY. It is plain, deterministic Python code.
The LLM never decides whether an action is allowed — it only classifies
intent (intent_router.py) and phrases the final reply (responder.py).
Every tool call in tools.py must pass through `authorize()` first.
"""
from dataclasses import dataclass

# Intents that carry no protected data and cost nothing to allow for any
# authenticated role — conversational courtesy (greeting, thanks, "who are
# you") plus a handful of read-only, universally-safe lookups (the school's
# public info, the caller's own profile, today's date). These are merged
# into every role's allow-list below rather than repeated per role.
GENERAL_INTENTS = {
    "greeting", "casual_chat", "thanks", "goodbye", "identity",
    "capabilities_query", "get_own_profile", "get_school_info", "get_today_date",
}

# Which role-specific intents each role is allowed to trigger. GENERAL_INTENTS
# is added to every role automatically — don't repeat it here.
ROLE_INTENT_PERMISSIONS = {
    "student": {
        "get_own_attendance", "get_own_grades", "get_own_subjects",
        "get_own_timetable", "get_own_assignments", "get_own_exams",
        "escalate_to_teacher", "escalate_to_management", "get_own_absences",
    },
    "parent": {
        "get_child_attendance", "get_child_grades", "get_child_subjects",
        "get_child_timetable", "get_child_assignments", "get_child_exams",
        "get_teacher_contact",
        "escalate_to_teacher", "escalate_to_management",
    },
    "teacher": {
        "mark_attendance", "get_class_attendance", "get_any_attendance", "get_class_students",
        "get_class_subjects", "get_class_timetable", "get_class_assignments",
        "get_class_exams", "get_student_academic_info",
        "escalate_to_management", "add_calendar_item",
    },
    "principal": {
        "get_school_analytics", "get_any_attendance", "get_management_overview", "add_calendar_item",
    },
}


class PermissionDenied(Exception):
    def __init__(self, role: str, intent: str, reason: str = ""):
        self.role = role
        self.intent = intent
        self.reason = reason
        super().__init__(f"role '{role}' is not permitted to perform '{intent}'. {reason}")


@dataclass
class AuthDecision:
    allowed: bool
    reason: str = ""


def authorize(identity, intent: str, entities: dict) -> AuthDecision:
    """
    Two-stage check:
      1. Role → intent allow-list (coarse RBAC) — GENERAL_INTENTS always
         included, role-specific intents from ROLE_INTENT_PERMISSIONS.
      2. Ownership / scope check (fine-grained — e.g. a parent may only
         query the child they are actually linked to, never an
         arbitrary student_id supplied in chat text)
    """
    allowed_intents = ROLE_INTENT_PERMISSIONS.get(identity.role, set()) | GENERAL_INTENTS
    if intent not in allowed_intents:
        return AuthDecision(False, f"'{intent}' is not permitted for role '{identity.role}'.")

    # Fine-grained ownership checks
    if intent == "get_child_attendance":
        target_id = entities.get("student_id")
        if target_id and target_id != identity.linked_student_id:
            return AuthDecision(False, "You can only view attendance for your own linked child.")

    if intent == "get_own_attendance":
        # student may never be redirected to another student's id via entity injection
        entities["student_id"] = identity.linked_student_id or entities.get("self_student_id")

    if intent == "mark_attendance":
        target_class = entities.get("class_id")
        if target_class and target_class != identity.class_id:
            return AuthDecision(False, "You can only mark attendance for your own class.")

    return AuthDecision(True)
