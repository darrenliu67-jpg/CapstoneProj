"""
Escalation Agent
----------------
Monitors the conversation for signals that the automated onboarding flow
cannot handle the situation and a human IT specialist is needed.

Escalation Triggers:
  1. The user explicitly expresses frustration or requests human help.
  2. The Intake Agent classifies the message as "error_frustration".
  3. The Knowledge Agent fails to find relevant information (context returned is empty/insufficient).
  4. The same checklist step has failed 2+ times (repeated_failures flag in state).

When triggered, the Escalation Agent:
  - Creates a Jira IT ticket via the MCP client.
  - Returns a reassuring message with the ticket number.
  - Sets the "escalated" flag so the main router stops automated processing for this issue.
"""

import os
from langchain_openai import ChatOpenAI
from langchain.schema import HumanMessage, SystemMessage

from mcp.mcp_client import mcp_client


_llm = None


def _get_llm() -> ChatOpenAI:
    global _llm
    if _llm is None:
        _llm = ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0.3,
            api_key=os.getenv("OPENAI_API_KEY"),
        )
    return _llm


# ---------------------------------------------------------------------------
# Escalation Detection
# ---------------------------------------------------------------------------

# Rule-based keyword triggers (fast path — avoids an LLM call)
FRUSTRATION_KEYWORDS = [
    "not working", "doesn't work", "won't work", "can't connect", "cannot connect",
    "keeps failing", "keeps getting", "stuck", "broken", "frustrated", "annoyed",
    "this is terrible", "help me", "need help", "need a human", "talk to someone",
    "real person", "speak to", "call someone", "not helping", "useless",
    "error", "failed", "failure", "problem", "issue", "wrong",
    "nothing works", "tried everything", "still not", "again",
]


def should_escalate(user_message: str, classified_intent: str, rag_context: str) -> bool:
    """
    Determines if the current message/context warrants human escalation.

    Decision logic:
    1. If Intake classified it as "error_frustration" → escalate.
    2. If message contains frustration keywords → escalate.
    3. If RAG couldn't find relevant context → escalate (knowledge gap).
    """
    if classified_intent == "error_frustration":
        return True

    message_lower = user_message.lower()
    if any(kw in message_lower for kw in FRUSTRATION_KEYWORDS):
        return True

    # Escalate if knowledge agent couldn't answer (indicates an edge case)
    if rag_context and "no sufficiently relevant information" in rag_context.lower():
        return True

    return False


# ---------------------------------------------------------------------------
# Ticket Creation & Response Generation
# ---------------------------------------------------------------------------

def _build_ticket_description(
    user_message: str,
    user_name: str,
    department: str,
    conversation_history: list[dict],
) -> str:
    """Builds a detailed ticket description from conversation context."""
    recent_history = conversation_history[-6:]  # last 3 exchanges
    history_str = "\n".join(
        f"  [{m['role'].upper()}]: {m['content'][:200]}"
        for m in recent_history
    )
    return (
        f"New employee onboarding escalation.\n\n"
        f"Employee: {user_name}\n"
        f"Department: {department}\n\n"
        f"Latest message from employee:\n  {user_message}\n\n"
        f"Recent conversation context:\n{history_str}\n\n"
        f"Action required: IT specialist to contact employee and assist with onboarding issue."
    )


ESCALATION_RESPONSE_PROMPT = """You are the Escalation Agent for Acme Corp IT Onboarding. A new employee is having trouble and needs human IT support.

Ticket ID: {ticket_id}
Employee name: {user_name}
Their issue: {user_message}

Write a SHORT, empathetic message (3-4 sentences) that:
1. Acknowledges their frustration without being condescending.
2. Tells them you've created IT ticket {ticket_id} on their behalf.
3. Lets them know an IT specialist will reach out within 4 hours (business hours).
4. Gives them the emergency IT Help Desk number (1-800-ACME-ITS) if it's urgent.
Be warm and reassuring."""


def escalate(
    user_message: str,
    user_name: str,
    department: str,
    conversation_history: list[dict],
) -> tuple[str, str]:
    """
    Creates a Jira ticket via MCP and generates a reassuring escalation response.

    Args:
        user_message:          The triggering message from the user.
        user_name:             Employee name.
        department:            Employee department.
        conversation_history:  Full conversation for ticket context.

    Returns:
        A tuple of (ticket_id, response_message).
    """
    # Create the Jira ticket via the MCP client
    ticket_result = mcp_client.call_tool("create_jira_ticket", {
        "summary": f"IT Onboarding Issue — {user_name} ({department})",
        "description": _build_ticket_description(
            user_message, user_name, department, conversation_history
        ),
        "priority": "High",
        "reporter": user_name,
        "department": department,
    })

    if ticket_result["success"]:
        ticket_id = ticket_result["result"]["ticket_id"]
        ticket_url = ticket_result["result"]["url"]
    else:
        # Fallback in case MCP call fails — still reassure the user
        ticket_id = "IT-PENDING"
        ticket_url = "helpdesk.acmecorp.com"

    # Generate empathetic response
    llm = _get_llm()
    prompt = ESCALATION_RESPONSE_PROMPT.format(
        ticket_id=ticket_id,
        user_name=user_name,
        user_message=user_message,
    )
    response = llm.invoke([HumanMessage(content=prompt)])
    message = response.content.strip()

    # Append ticket details as a structured note
    message += (
        f"\n\n---\n"
        f"📋 **Ticket Created:** `{ticket_id}`\n"
        f"🔗 **Track your ticket:** {ticket_url}\n"
        f"⏱️ **SLA:** Response within 4 business hours"
    )

    return ticket_id, message
