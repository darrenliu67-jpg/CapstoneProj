"""
LangGraph Orchestration — IT Onboarding Concierge
--------------------------------------------------
Defines the multi-agent state machine using LangGraph's StateGraph.

Graph topology:

  [User Message]
       │
       ▼
  ┌─────────────┐
  │ intake_node │  ← Classifies intent, updates profile
  └──────┬──────┘
         │
         ▼  (conditional routing based on classified_intent)
  ┌──────────────────────────────────────────┐
  │  "error_frustration" → escalation_node  │
  │  "policy_question"   → knowledge_node   │
  │  "setup_question"    → knowledge_node   │
  │  "task_complete"     → workflow_node    │
  │  "general"           → knowledge_node  │
  └──────────────────────────────────────────┘
         │
         ▼
  [response_node]  ← Assembles the final message
         │
         ▼
       [END]

Each node receives the full OnboardingState, modifies relevant fields,
and returns the updated state. LangGraph handles state merging automatically.
"""

from typing import TypedDict, Optional
from langgraph.graph import StateGraph, END

from agents.intake_agent import classify_message
from agents.knowledge_agent import answer_question, answer_general
from agents.workflow_agent import process_task_completion
from agents.escalation_agent import should_escalate, escalate
from rag.ingestion import query_knowledge_base


# ---------------------------------------------------------------------------
# Shared State Schema
# ---------------------------------------------------------------------------

class OnboardingState(TypedDict):
    """
    The single shared state object that flows through every node in the graph.
    LangGraph merges node return values into this dict automatically.
    """
    # Conversation
    messages: list[dict]           # Full conversation history [{role, content}]
    user_message: str              # The latest user input (convenience field)

    # User profile
    user_name: str
    department: str

    # Intent classification (set by intake_node)
    classified_intent: str         # One of: policy_question, setup_question, task_complete, error_frustration, general

    # Knowledge agent
    rag_context: str               # Raw context retrieved from ChromaDB

    # Workflow agent
    checklist: dict                # {step_name: bool} — True = complete

    # Escalation
    escalated: bool                # True once a human ticket has been created
    ticket_id: Optional[str]       # e.g. "IT-4821"

    # Final response (assembled by response_node)
    response: str

    # ChromaDB collection (passed through state so nodes can query it)
    # Note: stored as a reference — LangGraph state must be serializable for
    # production use. Here we rely on Python's in-memory reference.
    chroma_collection: object


# ---------------------------------------------------------------------------
# Node 1: Intake Node
# ---------------------------------------------------------------------------

def intake_node(state: OnboardingState) -> dict:
    """
    Classifies the user's message intent.
    Also checks the escalation condition before routing to another agent.
    """
    user_message = state["user_message"]
    intent = classify_message(user_message)

    print(f"[Intake Agent] Classified intent: '{intent}' for message: '{user_message[:60]}...'")

    return {"classified_intent": intent}


# ---------------------------------------------------------------------------
# Node 2: Knowledge Node (RAG)
# ---------------------------------------------------------------------------

def knowledge_node(state: OnboardingState) -> dict:
    """
    Retrieves relevant context from ChromaDB and generates a grounded answer.
    """
    user_message = state["user_message"]
    collection = state.get("chroma_collection")

    # RAG retrieval
    if collection is not None:
        rag_context = query_knowledge_base(collection, user_message, n_results=3)
    else:
        rag_context = "Knowledge base not available."

    print(f"[Knowledge Agent] Retrieved {len(rag_context)} chars of context.")

    # Generate answer
    if "no sufficiently relevant" in rag_context.lower() or "not available" in rag_context.lower():
        # If RAG fails, generate a general response — escalation will catch it if needed
        response = answer_general(
            user_message,
            state.get("messages", []),
            state.get("user_name", ""),
        )
    else:
        response = answer_question(
            user_message,
            rag_context,
            state.get("user_name", ""),
        )

    return {"rag_context": rag_context, "response": response}


# ---------------------------------------------------------------------------
# Node 3: Workflow Node
# ---------------------------------------------------------------------------

def workflow_node(state: OnboardingState) -> dict:
    """
    Handles task completion reports — updates the checklist and triggers provisioning.
    """
    updated_checklist, response = process_task_completion(
        user_message=state["user_message"],
        checklist=state.get("checklist", {}),
        user_name=state.get("user_name", ""),
        department=state.get("department", ""),
    )

    print(f"[Workflow Agent] Checklist updated: "
          f"{sum(v for v in updated_checklist.values())}/{len(updated_checklist)} complete.")

    return {"checklist": updated_checklist, "response": response}


# ---------------------------------------------------------------------------
# Node 4: Escalation Node
# ---------------------------------------------------------------------------

def escalation_node(state: OnboardingState) -> dict:
    """
    Creates a Jira ticket via MCP and returns a reassuring message.
    Sets escalated=True to pause automated processing for this issue.
    """
    ticket_id, response = escalate(
        user_message=state["user_message"],
        user_name=state.get("user_name", "Employee"),
        department=state.get("department", "Unknown"),
        conversation_history=state.get("messages", []),
    )

    print(f"[Escalation Agent] Created ticket {ticket_id}.")

    return {
        "escalated": True,
        "ticket_id": ticket_id,
        "response": response,
    }


# ---------------------------------------------------------------------------
# Routing Logic (Conditional Edge)
# ---------------------------------------------------------------------------

def route_message(state: OnboardingState) -> str:
    """
    Determines which node to execute after intake classification.

    This function is registered as a conditional edge in the StateGraph.
    LangGraph calls it after intake_node and uses the returned string
    to select the next node.
    """
    intent = state.get("classified_intent", "general")
    user_message = state.get("user_message", "")
    rag_context = state.get("rag_context", "")

    # Always check for escalation signals regardless of intent
    # (e.g., user could type "I'm connected but it still doesn't work" — intent=task_complete but needs escalation)
    if should_escalate(user_message, intent, rag_context):
        return "escalation"

    routing_map = {
        "error_frustration": "escalation",
        "policy_question": "knowledge",
        "setup_question": "knowledge",
        "task_complete": "workflow",
        "general": "knowledge",
    }

    return routing_map.get(intent, "knowledge")


# ---------------------------------------------------------------------------
# Graph Assembly
# ---------------------------------------------------------------------------

def build_graph() -> object:
    """
    Assembles and compiles the LangGraph StateGraph.

    The compiled graph is a Runnable that accepts an OnboardingState dict
    and returns an updated OnboardingState dict.
    """
    graph = StateGraph(OnboardingState)

    # Register nodes
    graph.add_node("intake", intake_node)
    graph.add_node("knowledge", knowledge_node)
    graph.add_node("workflow", workflow_node)
    graph.add_node("escalation", escalation_node)

    # Entry point — every message starts at intake
    graph.set_entry_point("intake")

    # Conditional routing after intake
    graph.add_conditional_edges(
        "intake",
        route_message,
        {
            "knowledge": "knowledge",
            "workflow": "workflow",
            "escalation": "escalation",
        },
    )

    # All agent nodes terminate after producing a response
    graph.add_edge("knowledge", END)
    graph.add_edge("workflow", END)
    graph.add_edge("escalation", END)

    compiled = graph.compile()
    print("[Graph] LangGraph state machine compiled successfully.")
    return compiled


# ---------------------------------------------------------------------------
# Convenience: Process a single user turn
# ---------------------------------------------------------------------------

def process_message(
    compiled_graph,
    user_message: str,
    current_state: dict,
) -> dict:
    """
    Runs one user message through the compiled LangGraph and returns the
    updated state. This is the function called by the Streamlit UI on each turn.

    Args:
        compiled_graph: The output of build_graph().
        user_message:   The user's latest input.
        current_state:  The current OnboardingState dict (from st.session_state).

    Returns:
        The updated OnboardingState dict after all agent nodes have run.
    """
    # Append user message to conversation history
    updated_messages = current_state.get("messages", []) + [
        {"role": "user", "content": user_message}
    ]

    # Build the input state for this turn
    input_state = {
        **current_state,
        "user_message": user_message,
        "messages": updated_messages,
        "response": "",           # reset — will be set by an agent node
        "rag_context": "",        # reset each turn
        "classified_intent": "",  # reset each turn
    }

    # Run the graph
    output_state = compiled_graph.invoke(input_state)

    # Append agent response to conversation history
    response = output_state.get("response", "I'm not sure how to help with that. Please contact helpdesk@acmecorp.com.")
    output_state["messages"] = output_state.get("messages", []) + [
        {"role": "assistant", "content": response}
    ]

    return output_state
