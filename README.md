# IT Onboarding Concierge
### A Multi-Agent AI System for Automated IT Onboarding

> **Capstone Project** | Built with LangGraph, ChromaDB, OpenAI, and Streamlit

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Streamlit UI (app.py)                    │
│  ┌─────────────────┐          ┌──────────────────────────────┐  │
│  │  Sidebar        │          │  Chat Interface              │  │
│  │  • Checklist    │          │  • Message history           │  │
│  │  • Progress bar │          │  • Chat input                │  │
│  │  • Ticket alert │          │  • Agent badge               │  │
│  └─────────────────┘          └──────────────────────────────┘  │
└─────────────────────────────┬───────────────────────────────────┘
                              │ process_message()
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│               LangGraph State Machine (graph.py)                │
│                                                                  │
│   [User Input] → [Intake Node] → (classify intent)             │
│                        │                                         │
│              ┌──────────┼──────────────┐                         │
│              ▼          ▼              ▼                         │
│       [Knowledge]  [Workflow]   [Escalation]                    │
│        RAG Agent   Checklist    Jira Ticket                     │
│              └──────────┼──────────────┘                         │
│                         ▼                                        │
│                    [END] → response                              │
└─────────────────────────────────────────────────────────────────┘
              │                          │
              ▼                          ▼
┌────────────────────┐      ┌────────────────────────────────────┐
│  ChromaDB (RAG)    │      │  MCP Client (mcp/mcp_client.py)    │
│  • it_faq.md       │      │  • create_jira_ticket              │
│  • it_policy.md    │      │  • provision_okta_account          │
│  OpenAI Embeddings │      │  • create_github_invitation        │
└────────────────────┘      └────────────────────────────────────┘
```

### The Four Agents

| Agent | File | Role |
|---|---|---|
| **Intake Agent** | `agents/intake_agent.py` | Greets users, collects profile, classifies message intent using GPT-4o-mini |
| **Knowledge Agent** | `agents/knowledge_agent.py` | Answers IT questions using RAG retrieval from ChromaDB |
| **Workflow Agent** | `agents/workflow_agent.py` | Tracks the onboarding checklist, triggers MCP provisioning |
| **Escalation Agent** | `agents/escalation_agent.py` | Detects frustration/errors, creates Jira tickets via MCP |

### MCP Integration

The `mcp/mcp_client.py` module simulates a **Model Context Protocol** client. MCP (introduced by Anthropic) standardizes how AI agents discover and call external tools — like a USB standard for AI integrations. The `MCPClient` class provides a uniform `call_tool(name, args)` interface that the Workflow and Escalation agents use to call:
- Okta account provisioning
- GitHub organization invitations
- Jira ticket creation

In production, these would be real MCP server connections over JSON-RPC.

---

## Setup & Installation

### Prerequisites
- Python 3.10 or higher
- An OpenAI API key ([get one here](https://platform.openai.com/api-keys))

### Step 1: Clone / Navigate to Project

```bash
cd it_onboarding_concierge
```

### Step 2: Create a Virtual Environment

```bash
python -m venv venv

# macOS / Linux
source venv/bin/activate

# Windows
venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

> **Note:** ChromaDB requires SQLite ≥ 3.35. On older Linux systems you may need to upgrade SQLite or use `pysqlite3-binary`.

### Step 4: Configure API Key

Create a `.env` file in the project root:

```bash
# it_onboarding_concierge/.env
OPENAI_API_KEY=sk-your-key-here
```

**Never commit your `.env` file to version control.**

### Step 5: Run the App

```bash
streamlit run app.py
```

The app will open in your browser at `http://localhost:8501`.

---

## Usage Walkthrough

1. **Welcome Screen:** Enter your name and select your department. Click "Start Onboarding →".

2. **Checklist appears** in the sidebar based on your department (e.g., Engineering gets 4 steps including GitHub access).

3. **Ask questions:**
   - *"How do I set up my MFA?"* → Knowledge Agent retrieves VPN/Okta instructions from ChromaDB.
   - *"What's the password policy?"* → Knowledge Agent retrieves policy from it_onboarding_policy.md.

4. **Report completions:**
   - *"I've connected to the VPN"* → Workflow Agent marks the VPN step ✅ and the sidebar updates.
   - *"I set up my Okta account"* → Workflow Agent marks MFA ✅ and simulates Okta provisioning via MCP.

5. **Trigger escalation:**
   - *"This isn't working, I need help"* → Escalation Agent creates a Jira ticket and displays the ticket ID.

---

## Project File Structure

```
it_onboarding_concierge/
├── app.py                    # Streamlit UI (entry point)
├── graph.py                  # LangGraph state machine & routing
├── requirements.txt
├── README.md
├── .env                      # Your OpenAI key (create this, don't commit)
│
├── agents/
│   ├── __init__.py
│   ├── intake_agent.py       # Message classification & greeting
│   ├── knowledge_agent.py    # RAG-based Q&A
│   ├── workflow_agent.py     # Checklist management & provisioning
│   └── escalation_agent.py   # Frustration detection & ticket creation
│
├── rag/
│   ├── __init__.py
│   └── ingestion.py          # ChromaDB loading & querying
│
├── mcp/
│   ├── __init__.py
│   └── mcp_client.py         # MCP client simulation
│
└── data/
    ├── it_onboarding_policy.md   # Mock IT policy document (RAG source)
    └── it_faq.md                 # Mock IT FAQ document (RAG source)
```

---

## Technology Stack

| Component | Technology | Why |
|---|---|---|
| Language | Python 3.10+ | Wide ecosystem, async support |
| UI | Streamlit 1.45 | Rapid prototyping, built-in chat components |
| Agent Framework | LangGraph 0.4 | Stateful multi-agent graphs, conditional routing |
| LLM | GPT-4o-mini | Cost-efficient, fast, capable |
| Embeddings | text-embedding-3-small | Best-in-class quality/cost ratio |
| Vector DB | ChromaDB | Local-first, no infrastructure required |
| MCP | Custom simulation | Demonstrates protocol standardization |

---

## Key Design Decisions

- **LangGraph over plain LangChain:** LangGraph's `StateGraph` makes the routing between agents explicit and inspectable — each agent is a node, and conditional edges implement the routing logic cleanly. This is much easier to debug and extend than a single monolithic chain.

- **RAG with header-aware chunking:** The `MarkdownHeaderTextSplitter` keeps policy sections together before the character-level splitter, preserving semantic coherence and improving retrieval quality.

- **Persistent ChromaDB:** Documents are embedded and stored on disk (`.chroma_db/`). On subsequent runs, the app skips re-ingestion unless `force_reload=True`, saving API costs.

- **Cosine similarity threshold:** RAG results with distance > 0.7 are filtered out rather than returning low-quality context. This prevents the LLM from hallucinating over irrelevant chunks.

- **MCP singleton:** A single `MCPClient` instance is shared across the Workflow and Escalation agents, providing a unified audit log of all tool calls for the session.
