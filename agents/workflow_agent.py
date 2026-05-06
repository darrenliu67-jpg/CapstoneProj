"""
Workflow Agent
--------------
Manages the stateful onboarding checklist and simulates IT provisioning actions.

Responsibilities:
  1. Detect when a user says they have completed a checklist step.
  2. Mark that step as complete in the shared state.
  3. Trigger simulated provisioning calls via the MCP client when appropriate
     (e.g., creating an Okta account, sending a GitHub invitation).
  4. Announce progress and guide the user to the next uncompleted step.
"""

import os
import re
from typing import Optional
from langchain_openai import ChatOpenAI
from langchain.schema import HumanMessage, SystemMessage

# Import the singleton MCP client — all provisioning happens through MCP
from mcp.mcp_client import mcp_client


_llm = None


def _get_llm() -> ChatOpenAI:
    global _llm
    if _llm is None:
        _llm = ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0,
            api_key=os.getenv("OPENAI_API_KEY"),
        )
    return _llm


# ---------------------------------------------------------------------------
# Step Matching
# ---------------------------------------------------------------------------

# Keywords that map to checklist item substrings — used for fuzzy matching
STEP_KEYWORDS = {
    "okta": "Okta MFA",
    "mfa": "Okta MFA",
    "multi-factor": "Okta MFA",
    "authenticator": "Okta MFA",
    "vpn": "Corporate VPN",
    "cisco": "Corporate VPN",
    "anyconnect": "Corporate VPN",
    "github": "GitHub Access",
    "git": "GitHub Access",
    "repository": "GitHub Access",
    "email": "Email",
    "gmail": "Email",
    "intranet": "Intranet",
    "salesforce": "Salesforce",
    "slack": "Slack",
    "bamboohr": "BambooHR",
    "dev environment": "Dev Environment",
    "vs code": "Dev Environment",
    "docker": "Dev Environment",
    "analytics": "Google Analytics",
    "compliance": "Compliance Training",
    "training": "Compliance Training",
    "lms": "Compliance Training",
    "expense": "Expense Management",
    "crm": "Salesforce",
}


def _find_matching_step(user_message: str, checklist: dict) -> Optional[str]:
    """
    Finds which uncompleted checklist step the user is likely referring to.

    Uses keyword matching first; falls back to LLM-based matching for ambiguous cases.
    Returns the checklist step name, or None if no match found.
    """
    message_lower = user_message.lower()
    incomplete_steps = [step for step, done in checklist.items() if not done]

    if not incomplete_steps:
        return None

    # Keyword-based fast match
    for keyword, step_fragment in STEP_KEYWORDS.items():
        if keyword in message_lower:
            # Check if this keyword maps to any incomplete step
            for step in incomplete_steps:
                if step_fragment.lower() in step.lower():
                    return step

    # LLM fallback for natural language like "I just finished setting up my two-factor"
    if not any(kw in message_lower for kw in STEP_KEYWORDS):
        return _llm_match_step(user_message, incomplete_steps)

    return None


def _llm_match_step(user_message: str, incomplete_steps: list[str]) -> Optional[str]:
    """Uses the LLM to match a natural language message to a checklist step."""
    llm = _get_llm()
    steps_list = "\n".join(f"- {s}" for s in incomplete_steps)
    prompt = f"""Given this user message, which ONE checklist step (if any) are they saying they have completed?

User message: "{user_message}"

Incomplete checklist steps:
{steps_list}

Reply with the EXACT step name from the list, or "NONE" if the message doesn't indicate completing any step."""

    response = llm.invoke([HumanMessage(content=prompt)])
    matched = response.content.strip().strip('"').strip("'")
    return matched if matched in incomplete_steps else None


# ---------------------------------------------------------------------------
# Provisioning Simulation via MCP
# ---------------------------------------------------------------------------

def _trigger_provisioning(step: str, user_name: str, department: str) -> Optional[str]:
    """
    Fires simulated MCP provisioning calls when a step is completed.
    Returns a status message string, or None if no provisioning is needed for this step.
    """
    step_lower = step.lower()

    if "okta" in step_lower or "mfa" in step_lower:
        # Provision Okta account via MCP
        email = f"{user_name.lower().replace(' ', '.')}@acmecorp.com"
        result = mcp_client.call_tool("provision_okta_account", {
            "employee_name": user_name,
            "email": email,
            "department": department,
        })
        if result["success"]:
            return (
                f"✅ **MCP → Okta:** {result['result']['message']}\n"
                f"   Activation link sent to `{result['result']['email']}`."
            )

    elif "github" in step_lower:
        # Send GitHub invitation via MCP
        github_username = user_name.lower().replace(" ", "-")
        result = mcp_client.call_tool("create_github_invitation", {
            "github_username": github_username,
            "org_name": "AcmeCorp",
            "teams": ["developers"] if "engineer" in department.lower() else ["general"],
        })
        if result["success"]:
            return (
                f"✅ **MCP → GitHub:** {result['result']['message']}\n"
                f"   Check `{result['result']['invitation_url']}` for the invite."
            )

    return None


# ---------------------------------------------------------------------------
# Main Workflow Agent Function
# ---------------------------------------------------------------------------

WORKFLOW_RESPONSE_PROMPT = """You are the Workflow Agent for Acme Corp IT Onboarding. You celebrate small wins and keep the employee motivated.

The employee just completed: "{completed_step}"
Remaining steps: {remaining_steps}
Provisioning note: {provisioning_note}

Write a SHORT response (2-4 sentences) that:
1. Congratulates them on completing the step.
2. Mentions the provisioning action taken (if any).
3. Points them to their next uncompleted step (if any), or congratulates them if all done.
Be warm and encouraging."""


def process_task_completion(
    user_message: str,
    checklist: dict,
    user_name: str,
    department: str,
) -> tuple[dict, str]:
    """
    Processes a message where the user reports completing a task.

    Args:
        user_message: What the user said.
        checklist:    Current checklist state {step_name: bool}.
        user_name:    Employee name.
        department:   Employee department.

    Returns:
        A tuple of (updated_checklist, response_message).
    """
    matched_step = _find_matching_step(user_message, checklist)

    if matched_step is None:
        # User said they finished something but we couldn't match it
        remaining = [s for s, done in checklist.items() if not done]
        remaining_str = ", ".join(remaining) if remaining else "none"
        return checklist, (
            f"Great to hear you're making progress! I wasn't sure which step you completed. "
            f"Your remaining steps are: {remaining_str}. "
            f"Could you tell me more specifically which one you finished?"
        )

    # Mark the step complete
    updated_checklist = {**checklist, matched_step: True}

    # Trigger provisioning if applicable
    provisioning_note = _trigger_provisioning(matched_step, user_name, department) or "No automated provisioning required for this step."

    # Build the response
    remaining = [s for s, done in updated_checklist.items() if not done]
    remaining_str = ", ".join(remaining) if remaining else "none — you're all done!"

    llm = _get_llm()
    prompt = WORKFLOW_RESPONSE_PROMPT.format(
        completed_step=matched_step,
        remaining_steps=remaining_str,
        provisioning_note=provisioning_note,
    )
    response = llm.invoke([HumanMessage(content=prompt)])
    message = response.content.strip()

    # Append provisioning details if they exist
    if provisioning_note and "No automated" not in provisioning_note:
        message = f"{message}\n\n{provisioning_note}"

    return updated_checklist, message


def get_progress_summary(checklist: dict) -> str:
    """Returns a short human-readable progress summary."""
    total = len(checklist)
    done = sum(1 for v in checklist.values() if v)
    if done == total:
        return f"🎉 All {total} steps complete! Welcome to Acme Corp!"
    return f"{done}/{total} steps complete."
