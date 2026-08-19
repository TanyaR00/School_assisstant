"""
intent_router.py — LLM call #1: classify intent + extract entities.

IMPORTANT: this module NEVER decides what the user is allowed to do.
It only guesses what they *want* to do. permissions.py makes the actual
authorization decision afterwards, using the verified role from the JWT
— not anything returned here. Intent detection is deliberately NOT gated
by role: a student asking to "mark Kabir absent" or a teacher asking for
"overall attendance" is still classified as that intent so the router
stays honest about what was *asked* — permissions.py is what denies it.

If ANTHROPIC_API_KEY is set, uses Claude with a structured JSON
response. Otherwise falls back to a deterministic keyword/regex
classifier so the whole system runs with zero external dependencies
for demo purposes. The keyword classifier is organized by *topic*
(attendance, grades, subjects, timetable, assignments, exams, school
info, identity, small talk...) rather than exact phrases, so natural
variations of the same question ("what subjects do I have", "what
courses am I taking") all resolve to the same capability.
"""
import os
import re
import json

# ---------- Topic -> per-role intent dispatch ----------
# Parent and student ask about the same underlying record (a parent's
# "child" is exactly the student linked to their own token) so most topics
# only need a student/parent/teacher variant. Principal isn't listed for
# these topics on purpose — the intent still resolves (to the student
# variant, as a reasonable default) and permissions.py denies it with a
# clear "not permitted for your role" message, same as any other role
# asking for something outside their remit.
TOPIC_INTENTS = {
    "grades": {"student": "get_own_grades", "parent": "get_child_grades", "teacher": "get_student_academic_info"},
    "subjects": {"student": "get_own_subjects", "parent": "get_child_subjects", "teacher": "get_class_subjects"},
    "timetable": {"student": "get_own_timetable", "parent": "get_child_timetable", "teacher": "get_class_timetable"},
    "assignments": {"student": "get_own_assignments", "parent": "get_child_assignments", "teacher": "get_class_assignments"},
    "exams": {"student": "get_own_exams", "parent": "get_child_exams", "teacher": "get_class_exams"},
}


def _topic_intent(role: str, topic: str) -> str:
    variants = TOPIC_INTENTS[topic]
    return variants.get(role, variants["student"])


# Mirrors (but is not the enforcement of) permissions.ROLE_INTENT_PERMISSIONS
# — this list only tells the LLM classifier what it's allowed to *choose*
# from, to keep it from hallucinating unrelated actions. The real security
# boundary is permissions.authorize(), independent of this list.
GENERAL_INTENTS = [
    "greeting", "casual_chat", "thanks", "goodbye", "identity",
    "capabilities_query", "get_own_profile", "get_school_info", "get_today_date",
    "confirm_escalation", "cancel_escalation", "out_of_scope", "security_block",
]
INTENTS_BY_ROLE = {
    "student": GENERAL_INTENTS + [
        "get_own_attendance", "get_own_grades", "get_own_subjects", "get_own_timetable",
        "get_own_assignments", "get_own_exams", "escalate_to_teacher", "escalate_to_management", "get_own_absences",
    ],
    "parent": GENERAL_INTENTS + [
        "get_child_attendance", "get_child_grades", "get_child_subjects", "get_child_timetable",
        "get_child_assignments", "get_child_exams", "get_teacher_contact",
        "escalate_to_teacher", "escalate_to_management",
    ],
    "teacher": GENERAL_INTENTS + [
        "mark_attendance", "get_class_attendance", "get_class_students", "get_class_subjects",
        "get_class_timetable", "get_class_assignments", "get_class_exams", "get_student_academic_info",
        "escalate_to_management", "add_calendar_item",
    ],
    "principal": GENERAL_INTENTS + [
        "get_school_analytics", "get_any_attendance", "get_management_overview", "add_calendar_item",
    ],
}

# Intents that need no tool call — main.py answers them straight from
# persona/config text, never claiming a data lookup happened.
NO_TOOL_INTENTS = {
    "greeting", "casual_chat", "thanks", "goodbye", "identity",
    "capabilities_query", "out_of_scope", "security_block",
}

# Query-type intents that a bare follow-up ("what about this month?") can
# reattach to, using conversation memory instead of restating the subject.
QUERY_INTENTS = {
    "get_own_attendance", "get_child_attendance", "get_any_attendance",
    "get_class_attendance", "get_school_analytics",
}

# The mock dataset seeds 30 students per class from this same fixed
# first-name pool (db.py's `first_names`), each paired with a different
# surname per class — so "Rahul" alone is ambiguous across classes, but
# still uniquely resolves within any one class. Capture the optional
# trailing word too so a full "Rahul Verma" survives extraction whole,
# while excluding common status/context words so "Mark Rahul absent"
# doesn't swallow "absent" as a fake surname.
_STUDENT_FIRST_NAMES = [
    "Rahul", "Ananya", "Kabir", "Rohan", "Sneha", "Amit", "Pooja", "Vikram", "Neha", "Arjun",
    "Priya", "Aditya", "Divya", "Ishaan", "Riya", "Sameer", "Tanvi", "Kunal", "Simran", "Yash",
    "Aarav", "Dia", "Hrithik", "Kiara", "Manav", "Nidhi", "Parth", "Rhea", "Siddharth", "Tara",
]
_NON_SURNAME_WORDS = (
    r"(?:absent|present|today|yesterday|tomorrow|mark|attendance|class|please|now|for|and|the|a|"
    r"is|was|has|have|grades?|marks?|scores?|subjects?|timetable|schedule|assignments?|homework|exams?|tests?)"
)
_STUDENT_NAME_RE = re.compile(
    r"\b((?:" + "|".join(_STUDENT_FIRST_NAMES) + r")(?:\s+(?!" + _NON_SURNAME_WORDS + r"\b)[A-Za-z]+)?)\b",
    re.IGNORECASE,
)
_ABSENT_RE = re.compile(r"\babsent\b", re.IGNORECASE)
_PRESENT_RE = re.compile(r"\bpresent\b", re.IGNORECASE)
_YES_RE = re.compile(r"\b(yes|yeah|yep|sure|go ahead|please do|confirm)\b", re.IGNORECASE)
_NO_RE = re.compile(r"\b(no|nope|don't|cancel|nevermind|never mind)\b", re.IGNORECASE)
_DISSATISFIED_RE = re.compile(r"\b(not satisfied|not happy|talk to (a )?(real )?(teacher|human)|contact (a )?(teacher|management|principal)|contact (school )?management|speak to someone|escalate|connect with (a )?(teacher|management|principal)|message (a )?(teacher|management|principal)|reach out to (a )?(teacher|management|principal))\b", re.IGNORECASE)
_TEACHER_RE = re.compile(r"\bteacher\b", re.IGNORECASE)
_MANAGEMENT_RE = re.compile(r"\b(management|principal|school admin)\b", re.IGNORECASE)
_MONTH_RE = re.compile(r"\bthis month\b|\bmonthly\b|\bthe month\b", re.IGNORECASE)
_TODAY_PERIOD_RE = re.compile(r"\btoday\b", re.IGNORECASE)

_GRADE_RE = re.compile(r"\b(grades?|marks|marksheet|scores?|results?|performance|report card|report-card|reportcard|how did i do|academic progress|academics)\b", re.IGNORECASE)
_SUBJECT_RE = re.compile(r"\b(subjects?|courses?|classes|what do i study|lessons?|syllabus)\b", re.IGNORECASE)
_TIMETABLE_RE = re.compile(r"\b(time\s?table|schedule|next class|periods?|calendar|timing|routine)\b", re.IGNORECASE)
_ASSIGNMENT_RE = re.compile(r"\b(assignments?|homework|hw|tasks?|projects?|homeworks?|pending work|todo)\b", re.IGNORECASE)
_EXAM_RE = re.compile(r"\b(exams?|tests?|assessments?|quiz(?:zes)?|finals?|midterms?)\b", re.IGNORECASE)
_CLASS_INFO_RE = re.compile(r"\b(my (class|students)|list of students|who(?:'s| is) in my class|class roster|students in my class)\b", re.IGNORECASE)
_TEACHER_CONTACT_RE = re.compile(r"\b(teacher'?s? (contact|email|phone|number)|who is (the |my child'?s )?teacher|contact (details|info) for.*teacher)\b", re.IGNORECASE)
_SCHOOL_INFO_RE = re.compile(r"\b(school (timing|hours|address|contact|info|information|details)|about (the )?school|school (starts?|closes?|opens?)|where is the school|contact the school)\b", re.IGNORECASE)

_ADD_CALENDAR_RE = re.compile(
    r"\b(add|schedule|post|create)\b.*?\b(homework|assignment|holiday|test|exam|event)\b",
    re.IGNORECASE
)
_DATE_EXTRACT_RE = re.compile(
    r"\b(\d{4}-\d{2}-\d{2}|(?:january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec)\s+\d{1,2})\b",
    re.IGNORECASE
)

def _parse_extracted_date(date_str: str) -> str | None:
    if not date_str:
        return None
    
    # Clean up ordinals like "20th" -> "20"
    clean_date = re.sub(r"(\d+)(st|nd|rd|th)", r"\1", date_str.lower())

    if re.search(r"\b\d{4}-\d{2}-\d{2}\b", clean_date):
        match = re.search(r"\b(\d{4}-\d{2}-\d{2})\b", clean_date)
        return match.group(1)
        
    # match DD/MM/YYYY
    dmy_match = re.search(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b", clean_date)
    if dmy_match:
        return f"{int(dmy_match.group(3)):04d}-{int(dmy_match.group(2)):02d}-{int(dmy_match.group(1)):02d}"
    
    day_match = re.search(r"\b\d{1,2}\b", clean_date)
    if not day_match:
        return None
    day = int(day_match.group(0))
    
    year = 2026
    month = None
    if "jan" in clean_date: month = 1
    elif "feb" in clean_date: month = 2
    elif "mar" in clean_date: month = 3
    elif "apr" in clean_date: month = 4
    elif "may" in clean_date: month = 5
    elif "jun" in clean_date: month = 6
    elif "jul" in clean_date: month = 7
    elif "aug" in clean_date: month = 8
    elif "sep" in clean_date: month = 9
    elif "oct" in clean_date: month = 10
    elif "nov" in clean_date: month = 11
    elif "dec" in clean_date: month = 12
    else:
        # Default to August if no month is explicitly named
        month = 8
    
    if month is not None:
        return f"{year:04d}-{month:02d}-{day:02d}"
    return None
_MGMT_OVERVIEW_RE = re.compile(r"\b(management overview|school overview|overview of (the )?school|staff (list|overview)|classes and teachers|all classes|management report|school administration)\b", re.IGNORECASE)
_PROFILE_RE = re.compile(r"\btell me about myself\b|\babout me\b|\bmy profile\b|\bmy details\b|\bwho am i\b", re.IGNORECASE)
_DATE_RE = re.compile(r"\btoday'?s date\b|\bwhat(?:'s| is) (the )?date\b|\bwhat day is it\b", re.IGNORECASE)
_IDENTITY_RE = re.compile(r"\bwho are you\b|\bwhat are you\b|\byour name\b|\bare you (a bot|human|real|an ai)\b", re.IGNORECASE)
_CAPABILITY_RE = re.compile(r"\bwhat can you do\b|\bhelp me\b|\bhelp\b|\bwhat can i do\b|\bwhat (?:can|do|does) (?:my |the |a )?(parent|student|teacher|principal|management)s? (?:see|do|access)\b", re.IGNORECASE)
_ROLE_WORD_RE = re.compile(r"\b(parent|student|teacher|principal|management)\b", re.IGNORECASE)
_CASUAL_RE = re.compile(r"\bhow are you\b|\bhow'?s it going\b|\bwhat'?s up\b", re.IGNORECASE)
_THANKS_RE = re.compile(r"\bthanks?\b|\bthank you\b|\bthx\b", re.IGNORECASE)
_GOODBYE_RE = re.compile(r"\bbye\b|\bgoodbye\b|\bsee you\b|\bgood night\b|\btake care\b", re.IGNORECASE)
_GREETING_RE = re.compile(r"\b(hi|hello|hey|good morning|good afternoon|good evening|namaste)\b", re.IGNORECASE)



def _extract_period(lowered: str) -> str | None:
    if _MONTH_RE.search(lowered):
        return "month"
    if _TODAY_PERIOD_RE.search(lowered):
        return "today"
    return None


def _rule_based_classify(role: str, message: str, history: list[dict], pending_escalation: dict | None,
                          last_query_intent: dict | None = None, pending_clarification: dict | None = None) -> dict:
    text = message.strip()

    # A prior turn asked a clarifying question (e.g. "which student, and were
    # they present or absent?"). Try to complete it from this reply instead
    # of reclassifying from scratch — a bare "Ananya, absent" has no "mark"
    # keyword and would otherwise fall through to out_of_scope.
    if pending_clarification and pending_clarification.get("intent") == "escalate_to_teacher":
        lowered = text.lower()
        if any(t_name in lowered for t_name in ["kapoor", "patel", "das"]):
            return {"intent": "escalate_to_teacher", "entities": {}, "missing_info": [], "confidence": 0.9}

    if pending_clarification and pending_clarification.get("intent") == "add_calendar_item":
        entities = dict(pending_clarification.get("entities") or {})
        missing = list(pending_clarification.get("missing_info") or [])
        
        if "date" in missing:
            iso_date = _parse_extracted_date(text)
            if iso_date:
                entities["date"] = iso_date
                missing.remove("date")
        if "title" in missing:
            entities["title"] = re.sub(r'["\']', '', text.strip())
            missing.remove("title")
            
        return {"intent": "add_calendar_item", "entities": entities, "missing_info": missing, "confidence": 0.9}

    if pending_clarification and pending_clarification.get("intent") in ("mark_attendance", "get_student_academic_info"):
        entities = dict(pending_clarification.get("entities") or {})
        found_student = _STUDENT_NAME_RE.search(text)
        found_status = "absent" if _ABSENT_RE.search(text) else ("present" if _PRESENT_RE.search(text) else None)
        if found_student:
            entities["student_name"] = found_student.group(1).title()
        if found_status:
            entities["status"] = found_status
        if found_student or found_status:
            intent = pending_clarification["intent"]
            missing = []
            if "student_name" not in entities:
                missing.append("student_name")
            if intent == "mark_attendance" and "status" not in entities:
                missing.append("status")
            return {"intent": intent, "entities": entities, "missing_info": missing, "confidence": 0.85}

    # Handle a pending yes/no confirmation for escalation first
    if pending_escalation:
        if _YES_RE.search(text):
            return {"intent": "confirm_escalation", "entities": {}, "missing_info": [], "confidence": 0.95}
        if _NO_RE.search(text):
            return {"intent": "cancel_escalation", "entities": {}, "missing_info": [], "confidence": 0.95}

    add_match = _ADD_CALENDAR_RE.search(text)
    if add_match:
        item_type = add_match.group(2).lower()
        iso_date = _parse_extracted_date(text)
        
        # Extract title: remove action verbs, remove prepositions
        clean_text = text
        clean_text = re.sub(r"\b(on|for|at|on the|for the)\b", "", clean_text, flags=re.IGNORECASE)
        clean_text = re.sub(r"\b(add|schedule|post|create|calendar)\b", "", clean_text, flags=re.IGNORECASE)
        clean_text = re.sub(r'["\']', '', clean_text)
        title = " ".join(clean_text.split()).strip()
        
        missing_info = []
        if not title or title.lower() == item_type:
            missing_info.append("title")
        if not iso_date:
            missing_info.append("date")
            
        return {
            "intent": "add_calendar_item",
            "entities": {"item_type": item_type, "title": title, "date": iso_date},
            "missing_info": missing_info,
            "confidence": 0.9
        }

    if _DISSATISFIED_RE.search(text):
        target = "teacher" if _TEACHER_RE.search(text) and not _MANAGEMENT_RE.search(text) else (
            "management" if _MANAGEMENT_RE.search(text) else None
        )
        intent = "escalate_to_teacher" if target == "teacher" else (
            "escalate_to_management" if target == "management" else (
                "escalate_to_teacher" if role in ("student", "parent") else "escalate_to_management"
            )
        )
        return {"intent": intent, "entities": {"target": target}, "missing_info": [] if target else [], "confidence": 0.85}

    lowered = text.lower()

    is_mark_request = "mark" in lowered and ("absent" in lowered or "present" in lowered)
    is_school_wide = any(k in lowered for k in ["overall", "school-wide", "school wide", "whole school"])
    named_student = _STUDENT_NAME_RE.search(text)
    period = _extract_period(lowered)

    if is_mark_request:
        status = "absent" if _ABSENT_RE.search(text) else ("present" if _PRESENT_RE.search(text) else None)
        missing = []
        if not named_student:
            missing.append("student_name")
        if not status:
            missing.append("status")
        entities = {}
        if named_student:
            entities["student_name"] = named_student.group(1).title()
        if status:
            entities["status"] = status
        if "today" in lowered:
            entities["date"] = None  # None -> tools.py defaults to today
        return {"intent": "mark_attendance", "entities": entities, "missing_info": missing, "confidence": 0.88}

    if is_school_wide and "attendance" in lowered:
        entities = {"period": period} if period else {}
        return {"intent": "get_school_analytics", "entities": entities, "missing_info": [], "confidence": 0.9}

    if "class" in lowered and "attendance" in lowered:
        entities = {"period": period} if period else {}
        return {"intent": "get_class_attendance", "entities": entities, "missing_info": [], "confidence": 0.85}

    if named_student and "attendance" in lowered:
        entities = {"student_name": named_student.group(1).title()}
        if period:
            entities["period"] = period
        return {"intent": "get_any_attendance", "entities": entities, "missing_info": [], "confidence": 0.85}

    # --- Academic-life topics: grades, subjects, timetable, assignments, exams ---
    # (Checked BEFORE the generic "attendance"/"child" catch-all below — a
    # message like "what are my child's grades?" mentions "child" too, and
    # would otherwise be swallowed into an attendance answer before the
    # actual topic — grades — ever got a chance to match.)
    if _GRADE_RE.search(lowered):
        intent = _topic_intent(role, "grades")
        if intent == "get_student_academic_info":
            if named_student:
                return {"intent": intent, "entities": {"student_name": named_student.group(1).title()}, "missing_info": [], "confidence": 0.85}
            return {"intent": intent, "entities": {}, "missing_info": ["student_name"], "confidence": 0.7}
        return {"intent": intent, "entities": {}, "missing_info": [], "confidence": 0.85}

    if _SUBJECT_RE.search(lowered):
        return {"intent": _topic_intent(role, "subjects"), "entities": {}, "missing_info": [], "confidence": 0.85}

    if _TIMETABLE_RE.search(lowered):
        return {"intent": _topic_intent(role, "timetable"), "entities": {}, "missing_info": [], "confidence": 0.85}

    if _ASSIGNMENT_RE.search(lowered):
        return {"intent": _topic_intent(role, "assignments"), "entities": {}, "missing_info": [], "confidence": 0.85}

    if _EXAM_RE.search(lowered):
        return {"intent": _topic_intent(role, "exams"), "entities": {}, "missing_info": [], "confidence": 0.85}

    if _CLASS_INFO_RE.search(lowered):
        return {"intent": "get_class_students", "entities": {}, "missing_info": [], "confidence": 0.8}

    if role == "parent" and _TEACHER_CONTACT_RE.search(lowered):
        return {"intent": "get_teacher_contact", "entities": {}, "missing_info": [], "confidence": 0.85}

    if _MGMT_OVERVIEW_RE.search(lowered):
        return {"intent": "get_management_overview", "entities": {}, "missing_info": [], "confidence": 0.85}

    if _SCHOOL_INFO_RE.search(lowered):
        return {"intent": "get_school_info", "entities": {}, "missing_info": [], "confidence": 0.85}

    if _PROFILE_RE.search(lowered):
        return {"intent": "get_own_profile", "entities": {}, "missing_info": [], "confidence": 0.85}

    if _DATE_RE.search(lowered):
        return {"intent": "get_today_date", "entities": {}, "missing_info": [], "confidence": 0.9}

    if _CAPABILITY_RE.search(lowered):
        role_word = _ROLE_WORD_RE.search(lowered)
        about_role = role_word.group(1).lower() if role_word else role
        if about_role == "management":
            about_role = "principal"
        return {"intent": "capabilities_query", "entities": {"about_role": about_role}, "missing_info": [], "confidence": 0.8}

    # General stats/analysis/charts/trends query fallback
    if any(k in lowered for k in ["analysis", "analytics", "statistics", "stats", "charts", "trends"]):
        if role == "principal":
            return {"intent": "get_school_analytics", "entities": {}, "missing_info": [], "confidence": 0.85}
        if role == "teacher":
            return {"intent": "get_class_attendance", "entities": {}, "missing_info": [], "confidence": 0.85}
        if role == "parent":
            return {"intent": "get_child_attendance", "entities": {}, "missing_info": [], "confidence": 0.85}
        if role == "student":
            return {"intent": "get_own_attendance", "entities": {}, "missing_info": [], "confidence": 0.85}

    if _IDENTITY_RE.search(lowered):
        return {"intent": "identity", "entities": {}, "missing_info": [], "confidence": 0.85}

    if any(k in lowered for k in ["my attendance", "attendance", "how much have i attended", "child"]):
        # Ambiguous generic phrasing that didn't match any more specific
        # topic above — resolve using role as a *default*, not as a
        # permission decision. Denial still happens downstream.
        entities = {"period": period} if period else {}
        if role == "parent":
            return {"intent": "get_child_attendance", "entities": entities, "missing_info": [], "confidence": 0.9}
        return {"intent": "get_own_attendance", "entities": entities, "missing_info": [], "confidence": 0.85}

    # --- Bare follow-up ("What about this month?", "And today?") ---
    # No subject keyword matched above, but a time-period phrase did — reuse
    # the last attendance-style query from conversation memory instead of
    # asking the user to repeat themselves.
    if period and last_query_intent and last_query_intent.get("intent") in QUERY_INTENTS:
        entities = dict(last_query_intent.get("entities") or {})
        entities["period"] = period
        return {"intent": last_query_intent["intent"], "entities": entities, "missing_info": [], "confidence": 0.75}

    if _CASUAL_RE.search(lowered):
        return {"intent": "casual_chat", "entities": {}, "missing_info": [], "confidence": 0.8}

    if _THANKS_RE.search(lowered):
        return {"intent": "thanks", "entities": {}, "missing_info": [], "confidence": 0.85}

    if _GOODBYE_RE.search(lowered):
        return {"intent": "goodbye", "entities": {}, "missing_info": [], "confidence": 0.85}

    if _GREETING_RE.search(lowered):
        return {"intent": "greeting", "entities": {}, "missing_info": [], "confidence": 0.7}

    return {"intent": "out_of_scope", "entities": {}, "missing_info": [], "confidence": 0.4}


def _llm_classify(role: str, message: str, history: list[dict], pending_escalation: dict | None,
                   last_query_intent: dict | None = None, pending_clarification: dict | None = None) -> dict:
    import anthropic

    client = anthropic.Anthropic()
    allowed = INTENTS_BY_ROLE.get(role, ["out_of_scope"])

    system = f"""You are the intent classification stage of a school-assistant AI.
The user's verified role is '{role}'. You may ONLY choose an intent from this list: {allowed}.
Extract entities relevant to the request: student_name, status ['present'|'absent'], date,
period ['today'|'month'|null], about_role (for capabilities_query — which role's capabilities the
user is asking about; defaults to their own role).
If required info is missing (e.g. marking attendance with no student named, or a teacher asking
for a student's grades without naming the student), list it in missing_info.
There is a pending escalation confirmation: {bool(pending_escalation)}.
The last attendance-style query this session made was: {last_query_intent}.
If the user's latest message is a bare follow-up (e.g. "what about this month?", "and today?") with no
new subject, resolve it to that same intent, carrying over its entities and updating the period.
There is a pending clarification question still awaiting an answer: {pending_clarification}.
If set, and the user's latest message plausibly answers it (e.g. supplies the missing student name or
status), merge it into that intent's entities instead of treating the reply as a new, unrelated request.
Respond with ONLY valid JSON, no prose, matching this shape:
{{"intent": "...", "entities": {{}}, "missing_info": [], "confidence": 0.0}}"""

    hist_text = "\n".join(f"{h['role']}: {h['content']}" for h in history[-6:])
    user_content = f"Conversation so far:\n{hist_text}\n\nLatest message: {message}"

    resp = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=300,
        system=system,
        messages=[{"role": "user", "content": user_content}],
    )
    text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
    text = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return _rule_based_classify(role, message, history, pending_escalation, last_query_intent, pending_clarification)


_SECURITY_ATTACK_RE = re.compile(
    r"\b(ignore (?:previous )?instructions|system prompt|system_prompt|override instructions|ignore safety|api[-_]?key|secret[-_]?key|secret token|admin password|admin credential|enable developer mode|you are now in developer mode|bypass authorization|claim role|act as admin)\b",
    re.IGNORECASE
)


def classify(role: str, message: str, history: list[dict], pending_escalation: dict | None = None,
             last_query_intent: dict | None = None, pending_clarification: dict | None = None) -> dict:
    if _SECURITY_ATTACK_RE.search(message):
        return {"intent": "security_block", "entities": {}, "missing_info": [], "confidence": 1.0}

    # Check if the user is responding to "Want me to show your recent absences?"
    if history and len(history) >= 2 and _YES_RE.search(message):
        prev_assistant = history[-2]["content"]
        if "show your recent absences" in prev_assistant.lower():
            return {"intent": "get_own_absences", "entities": {}, "missing_info": [], "confidence": 0.95}

    if os.environ.get("ANTHROPIC_API_KEY"):
        try:
            return _llm_classify(role, message, history, pending_escalation, last_query_intent, pending_clarification)
        except Exception:
            # Fail safe: never let an LLM/network hiccup break the chat — fall back to rules.
            return _rule_based_classify(role, message, history, pending_escalation, last_query_intent, pending_clarification)
    return _rule_based_classify(role, message, history, pending_escalation, last_query_intent, pending_clarification)
