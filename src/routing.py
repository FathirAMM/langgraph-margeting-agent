"""Plain-Python routing rules for the supervisor (no LangChain needed).

The supervisor LLM proposes the next agent; these rules make sure the graph
always ends: unknown answers finish, an approved draft finishes, and the
compliance loop stops after a few revisions.
"""
from typing import Iterable, Optional

MEMBERS = ["Senior_Researcher", "Content_Strategist", "SEO_Optimizer", "Visual_Designer", "Compliance_Officer"]
OPTIONS = ["FINISH"] + MEMBERS
DRAFT_AUTHORS = ("SEO_Optimizer", "Content_Strategist")
PASSED_PREFIX = "Validation PASSED"


def _name(message) -> Optional[str]:
    return getattr(message, "name", None) if not isinstance(message, dict) else message.get("name")


def _content(message) -> str:
    content = message.get("content") if isinstance(message, dict) else getattr(message, "content", "")
    return content if isinstance(content, str) else str(content or "")


def latest_draft(messages: Iterable) -> str:
    """The newest text written by the content or SEO agent ('' if none yet)."""
    for message in reversed(list(messages)):
        if _name(message) in DRAFT_AUTHORS:
            return _content(message)
    return ""


def count_messages(messages: Iterable, name: str) -> int:
    return sum(1 for m in messages if _name(m) == name)


def safe_route(proposed, messages, max_revisions: int = 3) -> str:
    """Turn the supervisor's proposal into a step that is safe to take."""
    messages = list(messages)
    step = proposed if proposed in OPTIONS else "FINISH"
    last = messages[-1] if messages else None

    if last is not None and _name(last) == "Compliance_Officer":
        if _content(last).startswith(PASSED_PREFIX):
            return "FINISH"
        if count_messages(messages, "Compliance_Officer") >= max_revisions:
            return "FINISH"
        if step == "FINISH":
            return "Content_Strategist"  # failed check: revise instead of stopping

    if step in ("Compliance_Officer", "SEO_Optimizer", "Visual_Designer") and not latest_draft(messages):
        return "Content_Strategist"  # nothing to check yet
    return step
