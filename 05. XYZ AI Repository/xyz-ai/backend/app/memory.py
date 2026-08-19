"""
memory.py — in-process per-session conversation history.

For the assessment demo this is an in-memory dict (fine for a single
process). Swap for Redis/DB-backed storage for multi-instance deployments.
"""
from collections import defaultdict

MAX_TURNS = 10

_sessions: dict[str, list[dict]] = defaultdict(list)
_pending_escalation: dict[str, dict] = {}  # session_id -> {"target": ..., "context": ...}
_last_query_intent: dict[str, dict] = {}  # session_id -> {"intent": ..., "entities": {...}}
_pending_clarification: dict[str, dict] = {}  # session_id -> {"intent": ..., "entities": {...}, "missing_info": [...]}


def get_history(session_id: str) -> list[dict]:
    return _sessions[session_id]


def add_turn(session_id: str, role: str, content: str):
    _sessions[session_id].append({"role": role, "content": content})
    if len(_sessions[session_id]) > MAX_TURNS * 2:
        _sessions[session_id] = _sessions[session_id][-MAX_TURNS * 2:]


def set_pending_escalation(session_id: str, target: str, context: str, target_teacher_id: str = None):
    _pending_escalation[session_id] = {"target": target, "context": context, "target_teacher_id": target_teacher_id}


def pop_pending_escalation(session_id: str):
    return _pending_escalation.pop(session_id, None)


def peek_pending_escalation(session_id: str):
    return _pending_escalation.get(session_id)


def set_last_query_intent(session_id: str, intent: str, entities: dict):
    """Remembers the last attendance-style query so a bare follow-up like
    'what about this month?' can be resolved without repeating the subject."""
    _last_query_intent[session_id] = {"intent": intent, "entities": dict(entities)}


def get_last_query_intent(session_id: str):
    return _last_query_intent.get(session_id)


def set_pending_clarification(session_id: str, intent: str, entities: dict, missing_info: list[str]):
    _pending_clarification[session_id] = {"intent": intent, "entities": dict(entities), "missing_info": list(missing_info)}


def pop_pending_clarification(session_id: str):
    return _pending_clarification.pop(session_id, None)


def peek_pending_clarification(session_id: str):
    return _pending_clarification.get(session_id)


def reset_session(session_id: str):
    _sessions.pop(session_id, None)
    _pending_escalation.pop(session_id, None)
    _last_query_intent.pop(session_id, None)
    _pending_clarification.pop(session_id, None)
