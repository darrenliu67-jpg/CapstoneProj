"""
Knowledge Agent (RAG)
---------------------
Answers policy and technical setup questions by retrieving relevant context
from ChromaDB and synthesizing a grounded response using GPT-4o-mini.

The agent always cites which document section it is drawing from, and
explicitly states when information is not available in the knowledge base
rather than hallucinating an answer.
"""

import os
from langchain_openai import ChatOpenAI
from langchain.schema import HumanMessage, SystemMessage


_llm = None


def _get_llm() -> ChatOpenAI:
    global _llm
    if _llm is None:
        _llm = ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0.2,   # slight creativity for natural answers, but mostly factual
            api_key=os.getenv("OPENAI_API_KEY"),
        )
    return _llm


# ---------------------------------------------------------------------------
# RAG Answer Generation
# ---------------------------------------------------------------------------

KNOWLEDGE_SYSTEM_PROMPT = """You are the Knowledge Agent for Acme Corp's IT Onboarding Concierge.
You answer IT policy and technical setup questions for new employees.

RULES:
1. Base your answer ONLY on the provided context. Do not invent information.
2. If the context does not contain enough information to answer, say:
   "I don't have specific information about that in my knowledge base. Please contact IT at helpdesk@acmecorp.com or visit helpdesk.acmecorp.com."
3. Be concise and use numbered steps for procedural answers.
4. When referencing a specific policy or document section, briefly mention it (e.g., "According to the Password Policy...").
5. Do not use jargon. Write for someone who is new to the company.
6. End policy answers with a reminder that the employee can contact the IT Help Desk for clarification.

You are friendly but professional. Keep answers under 250 words unless step-by-step instructions require more."""


def answer_question(user_question: str, retrieved_context: str, user_name: str = "") -> str:
    """
    Generates a grounded answer using the retrieved RAG context.

    Args:
        user_question:     The user's original question.
        retrieved_context: Text retrieved from ChromaDB (from rag/ingestion.py).
        user_name:         Optional — used to personalize responses.

    Returns:
        A formatted answer string ready to display in the chat UI.
    """
    llm = _get_llm()

    # Build the augmented prompt: context + question
    user_prompt = f"""RETRIEVED CONTEXT FROM KNOWLEDGE BASE:
---
{retrieved_context}
---

EMPLOYEE QUESTION: {user_question}

Please answer the question based on the context above."""

    messages = [
        SystemMessage(content=KNOWLEDGE_SYSTEM_PROMPT),
        HumanMessage(content=user_prompt),
    ]

    response = llm.invoke(messages)
    answer = response.content.strip()

    # Prepend a soft indicator so the UI can show the source
    return answer


def answer_general(user_message: str, conversation_history: list[dict], user_name: str = "") -> str:
    """
    Handles general conversational messages that don't require RAG retrieval
    (e.g., "thanks", "okay", casual small talk).

    Args:
        user_message:          The user's message.
        conversation_history:  Recent messages for conversational context.
        user_name:             Employee name for personalization.
    """
    llm = _get_llm()

    system = """You are an IT Onboarding Concierge for Acme Corp. You are helpful, friendly, and efficient.
If the user is just chatting or saying thanks, respond warmly and briefly.
If they seem unsure what to do next, gently suggest they look at their onboarding checklist in the sidebar.
Keep responses short — 1-3 sentences."""

    # Include a short window of recent conversation for context
    messages = [SystemMessage(content=system)]
    for msg in conversation_history[-4:]:
        if msg["role"] == "user":
            messages.append(HumanMessage(content=msg["content"]))
        else:
            # Use HumanMessage as a stand-in for assistant turns (simple approach)
            messages.append(SystemMessage(content=f"[Assistant previously said]: {msg['content']}"))

    messages.append(HumanMessage(content=user_message))

    response = llm.invoke(messages)
    return response.content.strip()
