"""
main.py — FastAPI app wiring the full pipeline:

  Gateway (auth) -> Session/Memory -> Intent Router -> Permission Gate
  -> Tool Executor -> Response Generator -> Output

Run with:  uvicorn app.main:app --reload --port 8000
"""
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from . import db, tools, memory, intent_router, responder, translator
from .auth import issue_token, get_identity, Identity
from .permissions import authorize, PermissionDenied
from .personas import get_persona

app = FastAPI(title="XYZ AI — Human-Like School Assistant")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

db.init_db()


# ---------- Schemas ----------

class LoginRequest(BaseModel):
    user_id: str


class ChatRequest(BaseModel):
    message: str
    session_id: str
    language: str = "en"


# ---------- Auth / demo identity picker ----------

@app.get("/api/users")
def api_list_users():
    """Demo-only: lets the frontend show a role picker instead of a real login form."""
    return db.list_users()


@app.post("/api/login")
def api_login(req: LoginRequest):
    user = db.find_user(req.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Unknown user")
    token = issue_token(user)
    persona = get_persona(user["role"])
    return {
        "token": token,
        "user": {"id": user["id"], "name": user["name"], "role": user["role"]},
        "persona": persona,
    }


@app.get("/api/languages")
def api_languages():
    return responder.LANGUAGE_NAMES


class BatchTranslateRequest(BaseModel):
    texts: list[str]
    target_lang: str


@app.post("/api/translate/batch")
def api_translate_batch(req: BatchTranslateRequest):
    if req.target_lang == "en":
        return {"translated": req.texts}
    # Translate all strings batch-wise using the cache-supported translation engine
    translated = [translator.translate_from_english(t, req.target_lang) for t in req.texts]
    return {"translated": translated}


def _detect_teacher(message: str) -> tuple[str, str] | tuple[None, None]:
    lowered = message.lower()
    if "kapoor" in lowered:
        return "user_teacher_1", "Ms. Kapoor"
    if "patel" in lowered:
        return "user_teacher_2", "Mr. Patel"
    if "das" in lowered:
        return "user_teacher_3", "Ms. Das"
    return None, None


# ---------- Core chat pipeline ----------

@app.post("/api/chat")
def api_chat(req: ChatRequest, identity: Identity = Depends(get_identity)):
    session_id = f"{identity.user_id}:{req.session_id}"
    history = memory.get_history(session_id)
    memory.add_turn(session_id, "user", req.message)

    llm_active = bool(os.environ.get("ANTHROPIC_API_KEY"))
    
    # Translate input from target language to English for rule-based parsing
    if not llm_active and req.language != "en":
        classified_message = translator.translate_to_english(req.message, req.language)
    else:
        classified_message = req.message

    pending = memory.peek_pending_escalation(session_id)
    last_query_intent = memory.get_last_query_intent(session_id)
    pending_clarification = memory.peek_pending_clarification(session_id)
    classification = intent_router.classify(identity.role, classified_message, history, pending, last_query_intent, pending_clarification)
    intent = classification.get("intent", "out_of_scope")
    entities = classification.get("entities", {}) or {}
    missing_info = classification.get("missing_info", []) or []

    if intent in intent_router.QUERY_INTENTS:
        memory.set_last_query_intent(session_id, intent, entities)

    # Clear any pending clarification by default — re-armed below only if
    # this turn still needs more information.
    memory.pop_pending_clarification(session_id)

    tool_result = {}

    def reply_with(intent_for_reply, result, missing=None):
        reply = responder.generate_reply(
            identity.role, intent_for_reply, result, missing or [], req.language, history, classified_message, identity.name,
        )
        # Translate the response back to the target language
        if not llm_active and req.language != "en":
            return translator.translate_from_english(reply, req.language)
        return reply

    # --- Escalation confirm/cancel flow (stateful, two-step) ---
    if intent == "confirm_escalation":
        pending = memory.pop_pending_escalation(session_id)
        if pending:
            tool_result = tools.submit_escalation(identity, pending["target"], pending["context"], pending.get("target_teacher_id"))
        reply = reply_with(intent, tool_result)
        memory.add_turn(session_id, "assistant", reply)
        return {"reply": reply, "intent": intent, "denied": False}

    if intent == "cancel_escalation":
        memory.pop_pending_escalation(session_id)
        reply = reply_with(intent, {})
        memory.add_turn(session_id, "assistant", reply)
        return {"reply": reply, "intent": intent, "denied": False}

    if intent in ("escalate_to_teacher", "escalate_to_management"):
        target = "teacher" if intent == "escalate_to_teacher" else "management"
        # Escalation is permission-gated too (e.g. principal has no "escalate" path — they ARE management)
        decision = authorize(identity, intent, entities)
        if not decision.allowed:
            reply = reply_with("permission_denied", {"reason": decision.reason})
            memory.add_turn(session_id, "assistant", reply)
            return {"reply": reply, "intent": intent, "denied": True}

        teacher_id, teacher_name = None, None
        if target == "teacher":
            teacher_id, teacher_name = _detect_teacher(classified_message)
            if not teacher_id:
                reply = ("Which teacher would you like to connect with? I can request a call or send "
                         "a message to Ms. Kapoor, Mr. Patel, or Ms. Das. Please reply with their name.")
                if req.language != "en":
                    reply = translator.translate_from_english(reply, req.language)
                memory.add_turn(session_id, "assistant", reply)
                memory.set_pending_clarification(session_id, "escalate_to_teacher", {}, ["teacher_name"])
                return {"reply": reply, "intent": intent, "denied": False, "missing_info": ["teacher_name"]}

        memory.set_pending_escalation(session_id, target, req.message, teacher_id)
        if target == "teacher":
            reply = f"Of course. I can connect you with {teacher_name}. Would you like me to request a call now?"
        else:
            reply = "Of course. I can connect you with school management. Would you like me to request a call now?"
        
        if req.language != "en":
            reply = translator.translate_from_english(reply, req.language)
        memory.add_turn(session_id, "assistant", reply)
        return {"reply": reply, "intent": intent, "denied": False}

    # --- THE SECURITY GATE: authorize before asking for clarification ---
    decision = authorize(identity, intent, entities)
    if not decision.allowed:
        reply = reply_with("permission_denied", {"reason": decision.reason})
        memory.add_turn(session_id, "assistant", reply)
        return {"reply": reply, "intent": intent, "denied": True, "reason": decision.reason}

    # --- Missing info -> ask for clarification, no tool call yet ---
    if missing_info:
        memory.set_pending_clarification(session_id, intent, entities, missing_info)
        reply = reply_with(intent, entities, missing_info)
        memory.add_turn(session_id, "assistant", reply)
        return {"reply": reply, "intent": intent, "denied": False, "missing_info": missing_info}

    # --- Conversational intents: no tool call, no permission check needed.
    # `entities` is passed through (not {}) so e.g. capabilities_query can
    # carry its "about_role" entity into the response.
    if intent in intent_router.NO_TOOL_INTENTS:
        reply = reply_with(intent, entities)
        memory.add_turn(session_id, "assistant", reply)
        return {"reply": reply, "intent": intent, "denied": False}

    # --- Execute the tool (mock API) ---
    tool_fn = tools.TOOL_MAP.get(intent)
    if not tool_fn:
        reply = "I understood what you're asking, but I don't have a way to do that yet."
        if not llm_active and req.language != "en":
            reply = translator.translate_from_english(reply, req.language)
        memory.add_turn(session_id, "assistant", reply)
        return {"reply": reply, "intent": intent, "denied": False}

    try:
        tool_result = tool_fn(identity, entities)
    except PermissionDenied as e:
        reply = reply_with("permission_denied", {"reason": str(e)})
        memory.add_turn(session_id, "assistant", reply)
        return {"reply": reply, "intent": intent, "denied": True}
    except ValueError:
        reply = reply_with(intent, {}, ["student_name"])
        memory.add_turn(session_id, "assistant", reply)
        return {"reply": reply, "intent": intent, "denied": False}

    reply = reply_with(intent, tool_result)
    memory.add_turn(session_id, "assistant", reply)
    return {"reply": reply, "intent": intent, "denied": False, "tool_result": tool_result}


@app.post("/api/session/reset")
def api_reset(req: ChatRequest, identity: Identity = Depends(get_identity)):
    memory.reset_session(f"{identity.user_id}:{req.session_id}")
    return {"ok": True}


# ---------- Dashboard endpoints ----------
# These power the sidebar's dedicated pages (Attendance, Academics,
# Timetable...). They are a more direct path than chat — the page itself
# names the capability, so there's no intent to guess — but they are NOT a
# side door around the security boundary: every one of them still goes
# through authorize() against the exact same intents permissions.py already
# gates chat with, and calls the exact same tools.py functions (or a richer
# read-only variant of one, for the attendance trend chart). A dashboard
# page can never see or do anything the chat pipeline couldn't already.

def _overall_letter(average: float) -> str:
    if average >= 90:
        return "A+"
    if average >= 80:
        return "A-" if average < 85 else "A"
    if average >= 70:
        return "B"
    if average >= 60:
        return "C"
    return "D"


def _run_tool(identity, intent, entities=None, fn=None):
    entities = entities or {}
    decision = authorize(identity, intent, entities)
    if not decision.allowed:
        raise HTTPException(status_code=403, detail=decision.reason)
    fn = fn or tools.TOOL_MAP.get(intent)
    if not fn:
        raise HTTPException(status_code=404, detail="Not available")
    try:
        return fn(identity, entities)
    except PermissionDenied as e:
        raise HTTPException(status_code=403, detail=str(e))


@app.get("/api/dashboard/summary")
def api_dashboard_summary(identity: Identity = Depends(get_identity)):
    profile = _run_tool(identity, "get_own_profile")
    summary = {"name": identity.name, "role": identity.role, "class_name": profile.get("class_name")}

    if identity.role == "student":
        attendance = _run_tool(identity, "get_own_attendance")
        grades = _run_tool(identity, "get_own_grades")
    elif identity.role == "parent":
        attendance = _run_tool(identity, "get_child_attendance")
        grades = _run_tool(identity, "get_child_grades")
    else:
        attendance = grades = None

    if attendance is not None and "error" not in attendance:
        summary["student_name"] = attendance["student"]
        summary["attendance_pct"] = attendance["attendance_pct"]
        summary["roll_number"] = profile.get("roll_number")
    if grades is not None and "error" not in grades:
        summary["grade_average"] = grades["average"]
        summary["grade_letter"] = _overall_letter(grades["average"])

    if identity.role == "teacher":
        roster = _run_tool(identity, "get_class_students")
        summary["class_size"] = len(roster.get("students", []))
    elif identity.role == "principal":
        analytics = _run_tool(identity, "get_school_analytics")
        summary["overall_attendance_pct"] = analytics.get("overall_attendance_pct")
        summary["student_count"] = analytics.get("student_count")

    return summary


@app.get("/api/dashboard/attendance")
def api_dashboard_attendance(identity: Identity = Depends(get_identity)):
    if identity.role == "student":
        return _run_tool(identity, "get_own_attendance", fn=tools.get_own_attendance_detail)
    if identity.role == "parent":
        return _run_tool(identity, "get_child_attendance", fn=tools.get_child_attendance_detail)
    if identity.role == "teacher":
        return _run_tool(identity, "get_class_attendance")
    if identity.role == "principal":
        return _run_tool(identity, "get_school_analytics")
    raise HTTPException(status_code=404, detail="Not available")


@app.get("/api/dashboard/academics")
def api_dashboard_academics(identity: Identity = Depends(get_identity)):
    grade_intent = intent_router._topic_intent(identity.role, "grades")
    if grade_intent == "get_student_academic_info":
        # A teacher dashboard page has no single "self" academic record to
        # show — surface the class roster + subject list instead of forcing
        # a named-student lookup that doesn't fit a no-argument page.
        roster = _run_tool(identity, "get_class_students")
        subjects = _run_tool(identity, "get_class_subjects")
        return {"class_roster": roster, "subject_names": subjects.get("subjects", [])}
    grades = _run_tool(identity, grade_intent)
    subject_intent = intent_router._topic_intent(identity.role, "subjects")
    subjects = _run_tool(identity, subject_intent)
    grades["subject_names"] = subjects.get("subjects", [])
    return grades


@app.get("/api/dashboard/timetable")
def api_dashboard_timetable(identity: Identity = Depends(get_identity)):
    return _run_tool(identity, intent_router._topic_intent(identity.role, "timetable"))


@app.get("/api/dashboard/assignments")
def api_dashboard_assignments(identity: Identity = Depends(get_identity)):
    return _run_tool(identity, intent_router._topic_intent(identity.role, "assignments"))


@app.get("/api/dashboard/exams")
def api_dashboard_exams(identity: Identity = Depends(get_identity)):
    return _run_tool(identity, intent_router._topic_intent(identity.role, "exams"))


@app.get("/api/dashboard/school-info")
def api_dashboard_school_info(identity: Identity = Depends(get_identity)):
    return _run_tool(identity, "get_school_info")


@app.get("/api/dashboard/roster")
def api_dashboard_roster(identity: Identity = Depends(get_identity)):
    if identity.role == "teacher":
        return _run_tool(identity, "get_class_students")
    if identity.role == "principal":
        return _run_tool(identity, "get_management_overview")
    raise HTTPException(status_code=404, detail="Not available")


@app.get("/api/dashboard/calendar-events")
def api_dashboard_calendar_events(identity: Identity = Depends(get_identity)):
    return {"events": db.get_calendar_events()}


@app.get("/api/dashboard/teacher-contact")
def api_dashboard_teacher_contact(identity: Identity = Depends(get_identity)):
    return _run_tool(identity, "get_teacher_contact")


@app.get("/api/dashboard/escalations")
def api_dashboard_escalations(identity: Identity = Depends(get_identity)):
    if identity.role != "teacher" and identity.role != "principal":
        raise HTTPException(status_code=403, detail="Unauthorized")
    
    with db.get_conn() as conn:
        if identity.role == "teacher":
            rows = conn.execute(
                "SELECT e.id, e.context, e.created_at, e.status, u.name AS student_name, u.role AS student_role "
                "FROM escalations e "
                "JOIN users u ON u.id = e.from_user_id "
                "WHERE e.target = 'teacher' AND (e.target_teacher_id = ? OR e.target_teacher_id IS NULL) "
                "ORDER BY e.created_at DESC",
                (identity.user_id,)
            ).fetchall()
        else: # principal
            rows = conn.execute(
                "SELECT e.id, e.context, e.created_at, e.status, u.name AS student_name, u.role AS student_role "
                "FROM escalations e "
                "JOIN users u ON u.id = e.from_user_id "
                "WHERE e.target = 'management' "
                "ORDER BY e.created_at DESC"
            ).fetchall()
            
    return {"escalations": [dict(r) for r in rows]}


@app.post("/api/dashboard/escalations/{esc_id}/resolve")
def api_resolve_escalation(esc_id: str, identity: Identity = Depends(get_identity)):
    if identity.role != "teacher" and identity.role != "principal":
        raise HTTPException(status_code=403, detail="Unauthorized")
    
    with db.get_conn() as conn:
        conn.execute("UPDATE escalations SET status = 'resolved' WHERE id = ?", (esc_id,))
    return {"ok": True}


# ---------- Serve the frontend (single-container demo) ----------

FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "frontend")
FRONTEND_DIR = os.path.abspath(FRONTEND_DIR)

if os.path.isdir(FRONTEND_DIR):
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

    @app.get("/")
    def serve_index():
        return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))
