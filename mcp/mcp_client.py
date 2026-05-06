"""
MCP (Model Context Protocol) Client — Simulation Layer
-------------------------------------------------------
This module demonstrates how the MCP standard would be used in a production
system. MCP is an open protocol (introduced by Anthropic) that standardizes
how AI agents connect to external tools and data sources — similar to how
USB standardizes hardware peripherals.

In a real deployment, each function below would make an authenticated HTTP
call to an MCP-compliant server (e.g., a Jira MCP server, a GitHub MCP server).
Here we simulate the responses so the prototype runs without real credentials.

Reference: https://modelcontextprotocol.io/

MCP Architecture Overview:
  ┌─────────────┐      MCP Protocol       ┌─────────────────────┐
  │  AI Agent   │ ◄───────────────────── ► │   MCP Server(s)      │
  │ (LangGraph) │   JSON-RPC over stdio   │ (Jira, GitHub, etc.) │
  └─────────────┘                          └─────────────────────┘
       │
       └── Uses MCPClient (this module) to call tools in a uniform way
"""

import uuid
import json
import random
from datetime import datetime, timedelta


# ---------------------------------------------------------------------------
# MCP Tool Schema (mirrors what a real MCP server would advertise)
# ---------------------------------------------------------------------------
# In production, an agent would call `mcp_client.list_tools()` to discover
# available tools dynamically. We define them statically here for the prototype.

MCP_TOOL_SCHEMAS = {
    "create_jira_ticket": {
        "name": "create_jira_ticket",
        "description": "Creates a high-priority IT support ticket in Jira ServiceNow.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "summary": {"type": "string", "description": "Short ticket title"},
                "description": {"type": "string", "description": "Detailed issue description"},
                "priority": {"type": "string", "enum": ["Low", "Medium", "High", "Critical"]},
                "reporter": {"type": "string", "description": "Employee name reporting the issue"},
                "department": {"type": "string", "description": "Employee department"},
            },
            "required": ["summary", "description", "priority", "reporter"],
        },
    },
    "provision_okta_account": {
        "name": "provision_okta_account",
        "description": "Provisions a new Okta SSO account for an employee.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "employee_name": {"type": "string"},
                "email": {"type": "string"},
                "department": {"type": "string"},
                "groups": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Okta groups to assign (e.g., ['engineering-all', 'github-users'])",
                },
            },
            "required": ["employee_name", "email", "department"],
        },
    },
    "create_github_invitation": {
        "name": "create_github_invitation",
        "description": "Sends a GitHub organization invitation to a new employee.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "github_username": {"type": "string"},
                "org_name": {"type": "string"},
                "teams": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["github_username", "org_name"],
        },
    },
    "read_local_file": {
        "name": "read_local_file",
        "description": "Reads a local file and returns its contents (simulates file system MCP server).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "file_path": {"type": "string", "description": "Absolute or relative file path"},
            },
            "required": ["file_path"],
        },
    },
}


# ---------------------------------------------------------------------------
# MCP Client Class
# ---------------------------------------------------------------------------

class MCPClient:
    """
    Simulated MCP client that an AI agent uses to call external tools.

    In production, this would:
    1. Maintain a persistent connection to one or more MCP servers (via stdio or HTTP/SSE).
    2. Call `initialize()` to perform the MCP handshake and discover tool schemas.
    3. Route `call_tool()` requests to the correct server based on tool name.

    The interface is intentionally simple so agents call tools the same way
    regardless of which backend system actually handles the request.
    """

    def __init__(self, server_name: str = "acme-it-mcp-server"):
        self.server_name = server_name
        self.session_id = str(uuid.uuid4())[:8]
        self._call_log: list[dict] = []
        print(f"[MCP] Client initialized — session {self.session_id} connected to '{server_name}'")

    # ------------------------------------------------------------------
    # Protocol methods (would be JSON-RPC in production)
    # ------------------------------------------------------------------

    def list_tools(self) -> list[dict]:
        """Returns the list of tools available on this MCP server."""
        return list(MCP_TOOL_SCHEMAS.values())

    def call_tool(self, tool_name: str, arguments: dict) -> dict:
        """
        Unified entry point for all tool calls — mirrors the MCP `tools/call` RPC method.

        In production this sends:
          { "method": "tools/call", "params": { "name": tool_name, "arguments": arguments } }
        over the MCP transport and awaits the JSON response.

        Returns a dict with:
          - "success": bool
          - "result": the tool's output (varies by tool)
          - "error": error message if success is False
        """
        if tool_name not in MCP_TOOL_SCHEMAS:
            return {"success": False, "error": f"Unknown tool: {tool_name}"}

        # Validate required fields (simplified schema validation)
        required = MCP_TOOL_SCHEMAS[tool_name]["inputSchema"].get("required", [])
        missing = [f for f in required if f not in arguments]
        if missing:
            return {"success": False, "error": f"Missing required fields: {missing}"}

        # Dispatch to the appropriate simulation
        dispatch = {
            "create_jira_ticket": self._sim_create_jira_ticket,
            "provision_okta_account": self._sim_provision_okta,
            "create_github_invitation": self._sim_create_github_invitation,
            "read_local_file": self._sim_read_local_file,
        }

        result = dispatch[tool_name](arguments)

        # Log every MCP call for audit/debugging
        self._call_log.append({
            "timestamp": datetime.now().isoformat(),
            "tool": tool_name,
            "arguments": arguments,
            "result": result,
        })

        return result

    def get_call_log(self) -> list[dict]:
        """Returns all MCP tool calls made in this session — useful for audit trails."""
        return self._call_log

    # ------------------------------------------------------------------
    # Simulated tool implementations
    # ------------------------------------------------------------------

    def _sim_create_jira_ticket(self, args: dict) -> dict:
        """
        [SIMULATED] Creates a Jira IT Support ticket.
        In production: POST to Jira REST API via the Jira MCP server.
        """
        ticket_number = random.randint(1000, 9999)
        ticket_id = f"IT-{ticket_number}"
        due_date = (datetime.now() + timedelta(hours=4)).strftime("%Y-%m-%d %H:%M")

        print(f"[MCP → Jira] Creating ticket: {ticket_id}")
        print(f"  Summary:   {args['summary']}")
        print(f"  Priority:  {args.get('priority', 'High')}")
        print(f"  Reporter:  {args.get('reporter', 'Unknown')}")

        return {
            "success": True,
            "result": {
                "ticket_id": ticket_id,
                "url": f"https://jira.acmecorp.com/browse/{ticket_id}",
                "status": "Open",
                "priority": args.get("priority", "High"),
                "assigned_to": "IT Support Queue",
                "sla_due": due_date,
                "message": (
                    f"Ticket {ticket_id} created successfully. "
                    f"An IT specialist will respond within 4 hours (SLA due: {due_date})."
                ),
            },
        }

    def _sim_provision_okta(self, args: dict) -> dict:
        """
        [SIMULATED] Provisions an Okta account for a new employee.
        In production: calls the Okta MCP server which wraps the Okta Management API.
        """
        dept_groups = {
            "Engineering": ["engineering-all", "github-users", "aws-dev"],
            "Marketing": ["marketing-all", "google-analytics-users"],
            "Sales": ["sales-all", "salesforce-users", "zoom-users"],
            "HR": ["hr-all", "bamboohr-users", "payroll-viewers"],
            "Finance": ["finance-all", "quickbooks-users", "expense-approvers"],
        }
        department = args.get("department", "General")
        groups = args.get("groups", dept_groups.get(department, ["all-employees"]))
        email = args.get("email", f"{args['employee_name'].lower().replace(' ', '.')}@acmecorp.com")

        print(f"[MCP → Okta] Provisioning account for {args['employee_name']} ({email})")
        print(f"  Groups: {groups}")

        return {
            "success": True,
            "result": {
                "okta_user_id": f"00u{uuid.uuid4().hex[:12]}",
                "email": email,
                "status": "PROVISIONED",
                "groups_assigned": groups,
                "mfa_enrollment_link": f"https://acmecorp.okta.com/activate/{uuid.uuid4().hex[:16]}",
                "message": (
                    f"Okta account created for {args['employee_name']}. "
                    f"Activation email sent to {email}. MFA enrollment required within 24 hours."
                ),
            },
        }

    def _sim_create_github_invitation(self, args: dict) -> dict:
        """
        [SIMULATED] Sends a GitHub org invitation.
        In production: calls the GitHub MCP server which wraps the GitHub REST API.
        """
        org = args.get("org_name", "AcmeCorp")
        username = args["github_username"]
        teams = args.get("teams", ["general"])

        print(f"[MCP → GitHub] Inviting @{username} to org '{org}', teams: {teams}")

        return {
            "success": True,
            "result": {
                "invitation_id": random.randint(100000, 999999),
                "github_username": username,
                "org": org,
                "teams": teams,
                "invitation_url": f"https://github.com/orgs/{org}/invitation",
                "expires_in": "7 days",
                "message": (
                    f"Invitation sent to GitHub user @{username} for org '{org}'. "
                    f"They must accept within 7 days."
                ),
            },
        }

    def _sim_read_local_file(self, args: dict) -> dict:
        """
        [SIMULATED] Reads a local file — demonstrates the file-system MCP server pattern.
        In production: the MCP server exposes approved directories as resources.
        """
        import os
        file_path = args["file_path"]
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
            return {
                "success": True,
                "result": {
                    "file_path": file_path,
                    "content": content,
                    "size_bytes": os.path.getsize(file_path),
                },
            }
        except FileNotFoundError:
            return {"success": False, "error": f"File not found: {file_path}"}
        except PermissionError:
            return {"success": False, "error": f"Permission denied: {file_path}"}


# ---------------------------------------------------------------------------
# Singleton instance shared across agents
# ---------------------------------------------------------------------------
# Both the Workflow Agent and Escalation Agent import this instance
# so all MCP calls are logged in one place per session.

mcp_client = MCPClient(server_name="acme-it-mcp-server")
