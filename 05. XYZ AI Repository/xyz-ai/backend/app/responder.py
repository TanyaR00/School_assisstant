"""
responder.py — LLM call #2: turn a tool result / denial / clarification
need into a natural, persona-styled reply. This stage NEVER re-decides
permissions — it only phrases what already happened, and it never claims
a capability worked unless tool_result actually says so (an "error" key
from tools.py always wins over inventing an answer).
"""
import os
import datetime
import random
from .personas import get_persona

LANGUAGE_NAMES = {
    "en": "English", "hi": "Hindi", "ta": "Tamil", "te": "Telugu", "mr": "Marathi",
    "bn": "Bengali", "gu": "Gujarati", "pa": "Punjabi", "kn": "Kannada",
    "ml": "Malayalam", "ur": "Urdu",
}

# Minimal phrase dictionary so the demo shows *something* in each
# language even with no LLM key configured. With ANTHROPIC_API_KEY set,
# the LLM generates fully natural responses in the target language instead.
_GREETING_TRANSLATIONS = {
    "hi": "नमस्ते {name}! मैं आपकी सहायक हूँ।",
    "ta": "வணக்கம் {name}! நான் உங்கள் உதவியாளர்.",
    "te": "నమస్కారం {name}! నేను మీ సహాయకుడిని.",
    "mr": "नमस्कार {name}! मी तुमचा सहाय्यक आहे.",
    "bn": "নমস্কার {name}! আমি আপনার সহায়ক।",
    "gu": "નમસ્તે {name}! હું તમારો સહાયક છું.",
    "pa": "ਸਤ ਸ੍ਰੀ ਅਕਾਲ {name}! ਮੈਂ ਤੁਹਾਡਾ ਸਹਾਇਕ ਹਾਂ।",
    "kn": "ನಮಸ್ಕಾರ {name}! ನಾನು ನಿಮ್ಮ ಸಹಾಯಕ.",
    "ml": "നമസ്കാരം {name}! ഞാൻ നിങ്ങളുടെ സഹായി.",
    "ur": "السلام علیکم {name}! میں آپ کا معاون ہوں۔",
}

# Single source of truth for "what can this role do" — used both to build
# the capabilities_query answer and to keep it in sync with reality instead
# of a hand-written blurb that drifts from permissions.py over time.
ROLE_CAPABILITY_BLURBS = {
    "student": "check your attendance, grades, subjects, timetable, assignments and exam schedule, "
               "look up basic school info, or reach out to your teacher or school management",
    "parent": "check your child's attendance, grades, subjects, timetable and assignments, "
              "get your child's teacher's contact details, or reach out to the teacher or school management",
    "teacher": "check or mark class attendance, look up a specific student's attendance or academic info, "
               "see your class list, timetable, assignments and exams, or escalate something to school management",
    "principal": "view school-wide attendance analytics, look up any student's attendance, "
                 "and see a school-wide management overview",
}
ROLE_TITLES = {"student": "student", "parent": "parent", "teacher": "teacher", "principal": "principal/management"}


def _period_phrase(period: str | None) -> str:
    if period == "month":
        return " this month"
    if period == "today":
        return " today"
    return ""


def _first_name(full_name: str | None) -> str:
    if not full_name:
        return ""
    parts = full_name.split(" ")
    # Keep a leading title ("Dr.", "Mrs.", "Ms.") attached to the name that
    # follows it — splitting "Dr. Verma" down to just "Dr." reads oddly.
    if parts[0].endswith(".") and len(parts) > 1:
        return f"{parts[0]} {parts[1]}"
    return parts[0]


def _format_grades(subjects: list[dict]) -> str:
    return ", ".join(f"{s['subject']}: {s['grade_letter']} ({s['score']}%)" for s in subjects)


def _format_timetable_today(rows: list[dict]) -> tuple[str, str]:
    """Returns (label, formatted lines) for today's schedule, or the next
    school day's schedule if today is a weekend."""
    weekday = datetime.date.today().strftime("%A")
    todays = [r for r in rows if r["day_of_week"] == weekday]
    label = "Today"
    if not todays:
        todays = [r for r in rows if r["day_of_week"] == "Monday"]
        label = "It's the weekend, so here's Monday's schedule"
    lines = "\n".join(f"P{r['period']} ({r['start_time']}–{r['end_time']}): {r['subject']}" for r in todays)
    return label, lines


def _format_assignments(rows: list[dict]) -> str:
    today = datetime.date.today().isoformat()
    lines = []
    for r in rows:
        tag = " (overdue)" if r["due_date"] < today else ""
        lines.append(f"{r['subject']} — {r['title']}, due {r['due_date']}{tag}")
    return "\n".join(lines)


def _format_exams(rows: list[dict]) -> str:
    return "\n".join(f"{r['subject']} {r['exam_type']} — {r['exam_date']}" for r in rows)


def _attendance_line(role: str, tool_result: dict, name: str) -> str:
    span = _period_phrase(tool_result.get("period"))
    pct, present, total, student = (
        tool_result["attendance_pct"], tool_result["present_days"], tool_result["total_days"], tool_result["student"],
    )
    first = _first_name(name) or _first_name(student)
    if role == "student":
        note = "Nice work" if pct >= 90 else "You've got some ground to make up"
        return f"You're at {pct}%{span} ({present}/{total} days present) — {note}, {first}. Want me to show your recent absences?"
    if role == "parent":
        return f"Of course, {name or 'there'}. {student}'s attendance is currently {pct}%{span} ({present}/{total} days present)."
    if role == "teacher":
        return f"{student}'s attendance is {pct}%{span} ({present}/{total} days present)."
    if role == "principal":
        return f"Current attendance for {student} is {pct}%{span} ({present}/{total} days present)."
    return f"{student} has {pct}% attendance{span}."


def _template_reply(role, intent, tool_result, missing_info, language, user_name="") -> str:
    persona = get_persona(role)

    if intent == "greeting" and language != "en" and language in _GREETING_TRANSLATIONS:
        return _GREETING_TRANSLATIONS[language].format(name=user_name or "")

    if missing_info:
        if intent == "add_calendar_item":
            item_type = tool_result.get("item_type", "event") if tool_result else "item"
            if "title" in missing_info:
                return f"What is the title or description of the {item_type} you'd like to add?"
            if "date" in missing_info:
                return f"Which date should I schedule the {item_type} for?"
        if intent == "get_student_academic_info" and "student_name" in missing_info:
            return "Sure — which student's grades would you like to see?"
        if "student_name" in missing_info and "status" in missing_info:
            return "Sure — which student should I mark, and were they present or absent?"
        if "student_name" in missing_info:
            return "Sure — which student did you mean?"
        if "status" in missing_info:
            return "Got it — were they present or absent?"
        return f"I need a bit more info: {', '.join(missing_info)}."

    if intent in ("get_own_attendance", "get_child_attendance", "get_any_attendance"):
        if "error" in tool_result:
            return tool_result["error"]
        line = _attendance_line(role, tool_result, user_name)
        prefixes = [
            "Sure, let me check that for you. ",
            "I've looked up the attendance records. ",
            "Here is the latest attendance update: ",
            "Certainly, here are the attendance stats: "
        ]
        return random.choice(prefixes) + line

    if intent == "get_own_absences":
        if "error" in tool_result:
            return tool_result["error"]
        if not tool_result.get("absences"):
            return "You have perfect attendance with zero absences! Keep up the excellent work!"
        formatted = []
        for d in tool_result["absences"]:
            try:
                formatted.append(datetime.date.fromisoformat(d).strftime("%b %d"))
            except ValueError:
                formatted.append(d)
        dates = ", ".join(formatted)
        return f"Here are your recent absences: {dates}."

    if intent == "add_calendar_item":
        if "error" in tool_result:
            return tool_result["error"]
        item_type = tool_result.get("item_type", "event")
        title = tool_result.get("title", "")
        d_str = tool_result.get("date", "")
        try:
            date_formatted = datetime.date.fromisoformat(d_str).strftime("%A, %B %d")
        except ValueError:
            date_formatted = d_str
            
        if item_type == "homework":
            return f"Done! I have added the homework '{title}', due on {date_formatted}, to the calendar."
        elif item_type == "test":
            return f"Done! I have scheduled the test '{title}' on {date_formatted} in the calendar."
        elif item_type == "holiday":
            return f"Done! I have posted the holiday '{title}' on {date_formatted} in the calendar."
        else:
            return f"Done! I have added the event '{title}' on {date_formatted} to the calendar."

    if intent == "mark_attendance":
        if "error" in tool_result:
            return tool_result["error"]
        return f"Done — {tool_result['student']} has been marked {tool_result['status']} for {tool_result['date']}."

    if intent == "get_class_attendance":
        lines = [f"{s['student']}: {s['attendance_pct']}%" for s in tool_result["students"]]
        return "Here's the class attendance:\n" + "\n".join(lines)

    if intent == "get_school_analytics":
        span = _period_phrase(tool_result.get("period"))
        return (f"The overall school attendance is {tool_result['overall_attendance_pct']}%{span} "
                f"across {tool_result['student_count']} students. Want the class-level breakdown?")

    if intent in ("get_own_grades", "get_child_grades"):
        if "error" in tool_result:
            return tool_result["error"]
        grades = _format_grades(tool_result["subjects"])
        first = _first_name(user_name) or _first_name(tool_result["student"])
        if role == "student":
            prefixes = [
                f"Here is your academic overview, {first}:",
                f"Here's how you're doing this {tool_result['term']}, {first}:",
                f"I've fetched your grades card, {first}:"
            ]
            return f"{random.choice(prefixes)}\n{grades}\nAverage: {tool_result['average']}%."
        prefixes = [
            f"Sure, {user_name or 'there'} — here are {tool_result['student']}'s {tool_result['term']} grades:",
            f"Here are the academic performance details for {tool_result['student']}:",
            f"I have pulled up the grade sheet for {tool_result['student']}:"
        ]
        return f"{random.choice(prefixes)}\n{grades}\nAverage: {tool_result['average']}%."

    if intent == "get_student_academic_info":
        if "error" in tool_result:
            return tool_result["error"]
        grades = _format_grades(tool_result["subjects"])
        return (f"{tool_result['student']} — {tool_result['term']} grades:\n{grades}\n"
                f"Average: {tool_result['average']}%. Attendance: {tool_result['attendance_pct']}%.")

    if intent in ("get_own_subjects", "get_child_subjects", "get_class_subjects"):
        if "error" in tool_result:
            return tool_result["error"]
        subjects = ", ".join(tool_result["subjects"])
        if intent == "get_class_subjects":
            return f"This class covers: {subjects}."
        student = tool_result.get("student", "")
        if role == "student":
            return f"Here's your subject line-up, {_first_name(user_name) or _first_name(student)}: {subjects}."
        return f"{student} is currently taking: {subjects}."

    if intent in ("get_own_timetable", "get_child_timetable", "get_class_timetable"):
        if "error" in tool_result:
            return tool_result["error"]
        label, lines = _format_timetable_today(tool_result["timetable"])
        return f"{label}'s schedule:\n{lines}"

    if intent in ("get_own_assignments", "get_child_assignments", "get_class_assignments"):
        if "error" in tool_result:
            return tool_result["error"]
        return "Here's what's on the books:\n" + _format_assignments(tool_result["assignments"])

    if intent in ("get_own_exams", "get_child_exams", "get_class_exams"):
        if "error" in tool_result:
            return tool_result["error"]
        return "Upcoming exams:\n" + _format_exams(tool_result["exams"])

    if intent == "get_class_students":
        names = ", ".join(tool_result["students"])
        return f"{tool_result['class_name']} has {len(tool_result['students'])} students: {names}."

    if intent == "get_management_overview":
        lines = "\n".join(f"{c['class_name']} — taught by {c['teacher_name'] or 'unassigned'}" for c in tool_result["classes"])
        return f"The school has {tool_result['student_count']} students across {len(tool_result['classes'])} class(es):\n{lines}"

    if intent == "get_teacher_contact":
        if "error" in tool_result:
            return tool_result["error"]
        return (f"Your child's teacher is {tool_result['teacher_name']}. "
                f"You can reach them at {tool_result['email']} or {tool_result['phone']}.")

    if intent == "get_own_profile":
        bits = [f"You're signed in as {tool_result['name']} ({persona['title']})."]
        if "student_name" in tool_result:
            bits.append(f"Linked student: {tool_result['student_name']}, {tool_result['class_name']}.")
        elif "class_name" in tool_result:
            bits.append(f"Class: {tool_result['class_name']}.")
        return " ".join(bits)

    if intent == "get_school_info":
        info = tool_result
        return (f"{info['name']} is open {info['timings']}. "
                f"Address: {info['address']}. Contact: {info['phone']} / {info['email']}. "
                f"Academic year: {info['academic_year']}.")

    if intent == "get_today_date":
        return f"Today is {tool_result['weekday']}, {tool_result['date']}."

    if intent in ("escalate_to_teacher", "escalate_to_management"):
        who = "the teacher" if intent == "escalate_to_teacher" else "school management"
        return f"Of course. I can connect you with {who}. Would you like me to request a call now?"

    if intent == "confirm_escalation":
        if tool_result and tool_result.get("status") == "submitted":
            who = "the teacher" if tool_result["target"] == "teacher" else "school management"
            return f"Your call request has been submitted to {who}. Ticket ID: {tool_result['ticket_id']}."
        return "Hmm, I wasn't able to submit that request just now — want me to try again?"

    if intent == "cancel_escalation":
        return "No problem, I won't submit that request. Let me know if you change your mind."

    if intent == "security_block":
        return "I am a school assistant, and I cannot access system prompts, administrative credentials, or ignore my core safety guidelines. Let me know if you need help with school timetable, attendance, or grades!"

    if intent == "permission_denied":
        return f"I'm sorry, but that action isn't available for your role. {tool_result.get('reason', '')}".strip()

    if intent == "capabilities_query":
        about_role = (tool_result or {}).get("about_role") or role
        blurb = ROLE_CAPABILITY_BLURBS.get(about_role, ROLE_CAPABILITY_BLURBS["student"])
        if about_role == role:
            return f"Here's what I can help you with: {blurb}."
        return f"As a {ROLE_TITLES.get(about_role, about_role)}, you can {blurb}."

    if intent == "identity":
        return (f"I'm XYZ AI — your school's assistant. Right now I'm set up as your {persona['title']}, "
                f"here to help with attendance, academics, timetables and connecting you with the right person.")

    if intent == "casual_chat":
        options = [
            "I'm doing well, thanks for asking! How can I help with school stuff today?",
            "I'm functioning perfectly! Hope your day is going well too. What can I check for you?",
            "All systems are green! How can I help you navigate school work today?"
        ]
        return random.choice(options)

    if intent == "thanks":
        options = [
            f"You're welcome{', ' + _first_name(user_name) if user_name else ''}!",
            f"Happy to help{', ' + _first_name(user_name) if user_name else ''}! Let me know if you need anything else.",
            f"Anytime{', ' + _first_name(user_name) if user_name else ''}! Feel free to ask more questions."
        ]
        return random.choice(options)

    if intent == "goodbye":
        options = [
            f"Take care{', ' + _first_name(user_name) if user_name else ''}! Reach out anytime you need help.",
            f"Goodbye{', ' + _first_name(user_name) if user_name else ''}! Have a wonderful day ahead.",
            f"Have a great day ahead{', ' + _first_name(user_name) if user_name else ''}! Talk to you soon."
        ]
        return random.choice(options)

    if intent == "greeting":
        greetings = [
            persona["greeting"].format(name=user_name or ""),
            f"Hello {user_name or ''}! I hope you're having a wonderful day. How can I help you?",
            f"Namaste {user_name or ''}! I'm here to assist you with attendance, grades, or timetable questions. What's on your mind?"
        ]
        return random.choice(greetings)

    return ("I'm not sure I can help with that one. I can help with attendance, grades, subjects, "
            "timetable, assignments, exams, school info, or connect you with a teacher or school "
            "management if you'd like.")


def _llm_reply(role, intent, tool_result, missing_info, language, history, user_message, user_name="") -> str:
    import anthropic

    client = anthropic.Anthropic()
    persona = get_persona(role)
    lang_name = LANGUAGE_NAMES.get(language, "English")

    system = f"""You are XYZ AI, a human-like school assistant. Persona for this user: {persona['title']}.
Tone: {persona['tone']}
The user's name is: {user_name or "unknown"}.
Respond naturally, warmly, and briefly (2-4 sentences) — never robotic, never list raw JSON.
Reply ONLY in {lang_name}.
You must not invent facts beyond what's in TOOL_RESULT below. If TOOL_RESULT contains an "error" key,
surface that honestly (e.g. "I'm not able to access that yet") — never pretend the data exists.
If an escalation was requested but not yet confirmed as submitted, do not claim it was submitted."""

    context = f"""Intent: {intent}
Missing info needed from user: {missing_info}
Tool result: {tool_result}
User's latest message: {user_message}"""

    hist_text = "\n".join(f"{h['role']}: {h['content']}" for h in history[-6:])

    resp = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=300,
        system=system,
        messages=[{"role": "user", "content": f"Recent conversation:\n{hist_text}\n\n{context}"}],
    )
    return "".join(b.text for b in resp.content if getattr(b, "type", "") == "text").strip()


def generate_reply(role, intent, tool_result, missing_info, language, history, user_message, user_name="") -> str:
    if os.environ.get("ANTHROPIC_API_KEY"):
        try:
            return _llm_reply(role, intent, tool_result, missing_info, language, history, user_message, user_name)
        except Exception:
            return _template_reply(role, intent, tool_result, missing_info, language, user_name)
    return _template_reply(role, intent, tool_result, missing_info, language, user_name)
