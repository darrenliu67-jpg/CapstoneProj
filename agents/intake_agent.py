"""
Intake Agent
------------
The entry point for every user message. Responsible for:
  1. Collecting user profile (name, department) during the onboarding greeting.
  2. Classifying each incoming message so the router can send it to the
     correct downstream agent.

Intent Classification Labels:
  - "greeting"          → User is just starting; collect profile info.
  - "policy_question"   → User is asking a policy, rule, or compliance question.
  - "setup_question"    → User is asking HOW to do a technical setup step.
  - "task_complete"     → User is reporting that they finished a step.
  - "error_frustration" → User is stuck, frustrated, or reporting repeated failures.
  - "general"           → Anything else; answer conversationally.
"""

import os
from langchain_openai import ChatOpenAI
from langchain.schema import HumanMessage, SystemMessage


# The LLM used only for classification — cheap and fast
_classifier_llm = None


def _get_classifier_llm() -> ChatOpenAI:
    """Lazy-initializes the LLM so the module can be imported without an API key."""
    global _classifier_llm
    if _classifier_llm is None:
        _classifier_llm = ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0,        # deterministic classification
            api_key=os.getenv("OPENAI_API_KEY"),
        )
    return _classifier_llm


# ---------------------------------------------------------------------------
# Department → default checklist mapping
# ---------------------------------------------------------------------------
# The Workflow Agent uses this to generate the user's initial onboarding checklist.

DEPARTMENT_CHECKLISTS = {
    "Engineering": [
        "Set up Okta MFA",
        "Connect to Corporate VPN",
        "Request GitHub Access",
        "Set up Dev Environment (install VS Code & Docker)",
    ],
    "Marketing": [
        "Set up Okta MFA",
        "Connect to Corporate VPN",
        "Access Google Analytics Dashboard",
        "Join #marketing Slack channel",
    ],
    "Sales": [
        "Set up Okta MFA",
        "Connect to Corporate VPN",
        "Access Salesforce CRM",
        "Complete Sales Onboarding Module in LMS",
    ],
    "HR": [
        "Set up Okta MFA",
        "Connect to Corporate VPN",
        "Access BambooHR",
        "Review HR Policy Documents on Intranet",
    ],
    "Finance": [
        "Set up Okta MFA",
        "Connect to Corporate VPN",
        "Access Expense Management System",
        "Complete Finance Compliance Training",
    ],
}

# Fallback checklist for unlisted departments
DEFAULT_CHECKLIST = [
    "Set up Okta MFA",
    "Connect to Corporate VPN",
    "Access Company Intranet",
    "Introduce yourself in #general Slack channel",
]


def get_checklist_for_department(department: str) -> list[str]:
    """Returns the onboarding checklist steps for a given department."""
    return DEPARTMENT_CHECKLISTS.get(department, DEFAULT_CHECKLIST)


# ---------------------------------------------------------------------------
# Message Classification
# ---------------------------------------------------------------------------

CLASSIFICATION_SYSTEM_PROMPT = """You are a message classifier for a corporate IT onboarding assistant.
Classify the user's message into EXACTLY ONE of the following categories:

- "policy_question"   : Asks about rules, policies, compliance, acceptable use, password requirements, etc.
- "setup_question"    : Asks HOW to do a technical task (VPN setup, MFA setup, installing software, etc.)
- "task_complete"     : Reports that they finished, completed, or confirmed a task/step.
- "error_frustration" : Expresses frustration, says something isn't working, reports repeated failures, or asks for human help.
- "general"           : Casual conversation, greetings, or questions that don't fit the above categories.

Reply with ONLY the category label — no explanation, no punctuation, no quotes."""


def classify_message(user_message: str) -> str:
    """
    Uses GPT-4o-mini to classify the intent of a user message.

    Returns one of: policy_question, setup_question, task_complete,
                    error_frustration, general
    """
    llm = _get_classifier_llm()
    messages = [
        SystemMessage(content=CLASSIFICATION_SYSTEM_PROMPT),
        HumanMessage(content=user_message),
    ]
    response = llm.invoke(messages)
    intent = response.content.strip().lower().strip('"').strip("'")

    # Validate — fall back to "general" if the model returns something unexpected
    valid_intents = {"policy_question", "setup_question", "task_complete", "error_frustration", "general"}
    if intent not in valid_intents:
        intent = "general"

    return intent


# ---------------------------------------------------------------------------
# Greeting / Profile Collection
# ---------------------------------------------------------------------------

GREETING_PROMPT_TEMPLATE = """You are an IT Onboarding Concierge for Acme Corp. You are friendly, professional, and efficient.

The new employee's name is: {name}
Their department is: {department}

Their onboarding checklist is:
{checklist}

Greet them by name, acknowledge their department, briefly introduce the onboarding process, and let them know their checklist is ready in the sidebar.
Keep the greeting to 3-4 sentences. Be warm but concise."""


def generate_greeting(name: str, department: str, checklist: list[str]) -> str:
    """Generates a personalized welcome message for a new employee."""
    llm = _get_classifier_llm()
    checklist_str = "\n".join(f"  {i+1}. {item}" for i, item in enumerate(checklist))
    prompt = GREETING_PROMPT_TEMPLATE.format(
        name=name,
        department=department,
        checklist=checklist_str,
    )
    response = llm.invoke([HumanMessage(content=prompt)])
    return response.content.strip()
