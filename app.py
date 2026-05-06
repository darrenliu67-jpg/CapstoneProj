"""
IT Onboarding Concierge — Streamlit UI
---------------------------------------
Entry point for the application. Run with:
  streamlit run app.py

Architecture:
  - st.session_state holds the entire OnboardingState (shared with LangGraph).
  - The sidebar shows the dynamic onboarding checklist.
  - The main panel is a chat interface.
  - RAG initialization happens once at startup via st.cache_resource.
"""

import os
import sys
import time

import streamlit as st
from dotenv import load_dotenv

# Load .env file for OPENAI_API_KEY
load_dotenv()

# Validate API key early to give a clear error message
if not os.getenv("OPENAI_API_KEY"):
    st.error(
        "⚠️ **OPENAI_API_KEY not found.**\n\n"
        "Create a `.env` file in the project root with:\n"
        "```\nOPENAI_API_KEY=sk-...\n```"
    )
    st.stop()

# Now import project modules (they need the API key)
from rag.ingestion import load_knowledge_base
from graph import build_graph, process_message, OnboardingState
from agents.intake_agent import get_checklist_for_department, generate_greeting


# ---------------------------------------------------------------------------
# Page Configuration
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="IT Onboarding Concierge",
    page_icon="🖥️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS for a cleaner chat appearance
st.markdown("""
<style>
    .main-header {
        font-size: 1.8rem;
        font-weight: 700;
        color: #1f4e79;
        margin-bottom: 0.2rem;
    }
    .sub-header {
        font-size: 0.95rem;
        color: #555;
        margin-bottom: 1.5rem;
    }
    .checklist-header {
        font-size: 1.1rem;
        font-weight: 600;
        color: #1f4e79;
        margin-bottom: 0.5rem;
    }
    .ticket-banner {
        background-color: #fff3cd;
        border-left: 4px solid #ffc107;
        padding: 0.75rem 1rem;
        border-radius: 0 0.25rem 0.25rem 0;
        margin: 1rem 0;
    }
    .complete-banner {
        background-color: #d4edda;
        border-left: 4px solid #28a745;
        padding: 0.75rem 1rem;
        border-radius: 0 0.25rem 0.25rem 0;
        margin: 1rem 0;
    }
    .agent-badge {
        font-size: 0.7rem;
        font-weight: 600;
        padding: 2px 6px;
        border-radius: 10px;
        margin-bottom: 2px;
        display: inline-block;
    }
    .stChatMessage {margin-bottom: 0.5rem;}
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Cached Resources (initialized once per Streamlit session)
# ---------------------------------------------------------------------------

@st.cache_resource(show_spinner="📚 Loading IT knowledge base into ChromaDB...")
def init_rag():
    """Loads documents into ChromaDB. Cached so it only runs once per server start."""
    try:
        collection = load_knowledge_base()
        return collection
    except Exception as e:
        st.error(f"Failed to initialize RAG: {e}")
        return None


@st.cache_resource(show_spinner="🤖 Building agent graph...")
def init_graph():
    """Compiles the LangGraph state machine. Cached across reruns."""
    return build_graph()


# ---------------------------------------------------------------------------
# Session State Initialization
# ---------------------------------------------------------------------------

def init_session():
    """Initializes st.session_state with default OnboardingState values."""
    if "initialized" not in st.session_state:
        st.session_state.initialized = False
        st.session_state.onboarding_started = False
        st.session_state.user_name = ""
        st.session_state.department = ""
        st.session_state.checklist = {}
        st.session_state.messages = []
        st.session_state.escalated = False
        st.session_state.ticket_id = None
        st.session_state.classified_intent = ""
        st.session_state.rag_context = ""
        st.session_state.response = ""
        st.session_state.last_agent = ""


def get_current_state(collection) -> dict:
    """Assembles the current OnboardingState from st.session_state."""
    return {
        "messages": st.session_state.messages,
        "user_message": "",
        "user_name": st.session_state.user_name,
        "department": st.session_state.department,
        "classified_intent": st.session_state.classified_intent,
        "rag_context": st.session_state.rag_context,
        "checklist": st.session_state.checklist,
        "escalated": st.session_state.escalated,
        "ticket_id": st.session_state.ticket_id,
        "response": "",
        "chroma_collection": collection,
    }


def apply_state(new_state: dict):
    """Writes the graph output state back into st.session_state."""
    st.session_state.messages = new_state.get("messages", [])
    st.session_state.checklist = new_state.get("checklist", {})
    st.session_state.escalated = new_state.get("escalated", False)
    st.session_state.ticket_id = new_state.get("ticket_id")
    st.session_state.classified_intent = new_state.get("classified_intent", "")
    st.session_state.rag_context = new_state.get("rag_context", "")
    st.session_state.last_agent = _detect_last_agent(new_state)


def _detect_last_agent(state: dict) -> str:
    """Infers which agent produced the last response (for display in UI)."""
    if state.get("escalated") and state.get("ticket_id"):
        return "🚨 Escalation Agent"
    intent = state.get("classified_intent", "")
    if intent == "task_complete":
        return "⚙️ Workflow Agent"
    if intent in ("policy_question", "setup_question"):
        return "📚 Knowledge Agent (RAG)"
    return "🤖 AI Concierge"


# ---------------------------------------------------------------------------
# Sidebar — Onboarding Checklist
# ---------------------------------------------------------------------------

def render_sidebar():
    """Renders the sidebar with checklist progress and session info."""
    with st.sidebar:
        st.markdown("## 🖥️ IT Onboarding Concierge")
        st.markdown("*Powered by LangGraph + RAG*")
        st.divider()

        if not st.session_state.onboarding_started:
            st.info("Complete the welcome form to start onboarding.")
            st.markdown("### How it works")
            st.markdown("""
1. **Intake Agent** greets you and classifies your questions.
2. **Knowledge Agent** answers IT policy & setup questions using RAG.
3. **Workflow Agent** tracks your onboarding checklist progress.
4. **Escalation Agent** creates IT tickets if you need human help.
            """)
            return

        # --- Progress Bar ---
        total = len(st.session_state.checklist)
        done = sum(1 for v in st.session_state.checklist.values() if v)
        pct = done / total if total > 0 else 0

        st.markdown(f"### 👋 {st.session_state.user_name}")
        st.caption(f"Department: {st.session_state.department}")
        st.progress(pct, text=f"Progress: {done}/{total} steps complete")
        st.divider()

        # --- Checklist Items ---
        st.markdown("#### 📋 Onboarding Checklist")
        for step, completed in st.session_state.checklist.items():
            if completed:
                st.markdown(f"✅ ~~{step}~~")
            else:
                st.markdown(f"⬜ **{step}**")

        st.divider()

        # --- Escalation Notice ---
        if st.session_state.escalated and st.session_state.ticket_id:
            st.markdown(
                f'<div class="ticket-banner">⚠️ <b>IT Ticket Active</b><br/>'
                f'Ticket <code>{st.session_state.ticket_id}</code> has been created.<br/>'
                f'An IT specialist will contact you within 4 hours.</div>',
                unsafe_allow_html=True,
            )

        # --- Completion Banner ---
        if total > 0 and done == total:
            st.markdown(
                '<div class="complete-banner">🎉 <b>Onboarding Complete!</b><br/>'
                'Welcome to Acme Corp! Your accounts are all set up.</div>',
                unsafe_allow_html=True,
            )

        st.divider()

        # --- Debug Info (toggle) ---
        with st.expander("🔍 Debug: Last Agent Routing"):
            st.caption(f"**Last agent:** {st.session_state.get('last_agent', 'N/A')}")
            st.caption(f"**Classified intent:** {st.session_state.classified_intent or 'N/A'}")
            if st.session_state.rag_context:
                st.caption("**RAG context retrieved:** ✅")
            else:
                st.caption("**RAG context retrieved:** ❌")

        # --- Reset Button ---
        st.divider()
        if st.button("🔄 Start Over", use_container_width=True):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()


# ---------------------------------------------------------------------------
# Welcome / Profile Collection Screen
# ---------------------------------------------------------------------------

def render_welcome_screen():
    """Shows the initial profile form before onboarding begins."""
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown('<div class="main-header">🖥️ IT Onboarding Concierge</div>', unsafe_allow_html=True)
        st.markdown('<div class="sub-header">Welcome to Acme Corp! Let\'s get your IT setup started.</div>', unsafe_allow_html=True)

        with st.form("welcome_form"):
            st.markdown("### Tell us about yourself")
            name = st.text_input("Your Full Name", placeholder="e.g., Jane Smith")
            department = st.selectbox(
                "Your Department",
                options=["", "Engineering", "Marketing", "Sales", "HR", "Finance"],
                format_func=lambda x: "Select your department..." if x == "" else x,
            )
            submitted = st.form_submit_button("Start Onboarding →", use_container_width=True, type="primary")

        if submitted:
            if not name.strip():
                st.error("Please enter your name.")
                return
            if not department:
                st.error("Please select your department.")
                return

            # Initialize the onboarding state
            st.session_state.user_name = name.strip()
            st.session_state.department = department
            checklist_steps = get_checklist_for_department(department)
            st.session_state.checklist = {step: False for step in checklist_steps}

            # Generate and store greeting message
            with st.spinner("Preparing your onboarding..."):
                greeting = generate_greeting(name.strip(), department, checklist_steps)

            st.session_state.messages = [{"role": "assistant", "content": greeting}]
            st.session_state.onboarding_started = True
            st.session_state.last_agent = "🤖 Intake Agent"
            st.rerun()


# ---------------------------------------------------------------------------
# Main Chat Interface
# ---------------------------------------------------------------------------

def render_chat(collection, compiled_graph):
    """Renders the interactive chat interface."""
    st.markdown('<div class="main-header">🖥️ IT Onboarding Concierge</div>', unsafe_allow_html=True)
    st.markdown(
        f'<div class="sub-header">Helping <b>{st.session_state.user_name}</b> onboard to the <b>{st.session_state.department}</b> team.</div>',
        unsafe_allow_html=True,
    )

    # --- Render message history ---
    chat_container = st.container()
    with chat_container:
        for msg in st.session_state.messages:
            role = msg["role"]
            content = msg["content"]
            with st.chat_message(role, avatar="🧑‍💼" if role == "user" else "🤖"):
                st.markdown(content)

    # --- Escalation Warning Banner ---
    if st.session_state.escalated:
        st.warning(
            f"⚠️ Your issue has been escalated (Ticket: `{st.session_state.ticket_id}`). "
            "An IT specialist will follow up. You can continue asking general questions below.",
            icon="⚠️",
        )

    # --- Chat Input ---
    placeholder_text = "Ask an IT question or tell me what you've completed..."
    if user_input := st.chat_input(placeholder_text):
        # Immediately show the user message
        with st.chat_message("user", avatar="🧑‍💼"):
            st.markdown(user_input)

        # Process through LangGraph with a spinner
        with st.chat_message("assistant", avatar="🤖"):
            with st.spinner("Thinking..."):
                current_state = get_current_state(collection)
                new_state = process_message(compiled_graph, user_input, current_state)

            # Write the response with streaming effect
            response = new_state.get("response", "I'm not sure how to help with that.")
            apply_state(new_state)

            # Display with streaming simulation for better UX
            placeholder = st.empty()
            displayed = ""
            for char in response:
                displayed += char
                placeholder.markdown(displayed + "▋")
                time.sleep(0.005)  # fast stream — adjust to taste
            placeholder.markdown(displayed)

        st.rerun()  # Force sidebar to re-render with updated checklist


# ---------------------------------------------------------------------------
# App Entry Point
# ---------------------------------------------------------------------------

def main():
    init_session()
    render_sidebar()

    # Initialize heavy resources
    collection = init_rag()
    compiled_graph = init_graph()

    if not st.session_state.onboarding_started:
        render_welcome_screen()
    else:
        render_chat(collection, compiled_graph)


if __name__ == "__main__":
    main()
