"""Sub-agent 2: repo_analyst, with the DeepWiki MCP server.

MCP (Model Context Protocol) is an open standard for connecting agents to
tools hosted elsewhere. ADK's McpToolset connects to an MCP server, asks it
which tools it offers, and gives them to the agent. We don't write any wrapper
code.

DeepWiki (https://mcp.deepwiki.com) is a free, public MCP server that answers
questions about any public GitHub repository. It needs no API key, so it fits
the workshop's no-extra-permissions setup.

Swapping in another MCP server, such as an internal one, only changes the
connection parameters below.
"""

from google.adk.agents import Agent
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StreamableHTTPConnectionParams

from ..config import DEEPWIKI_MCP_URL, FAST_THINKING, MODEL

deepwiki = McpToolset(
    connection_params=StreamableHTTPConnectionParams(
        url=DEEPWIKI_MCP_URL,
        timeout=30,  # seconds to connect; DeepWiki answers can take a while
    ),
    # Only expose the tools we want. read_wiki_contents returns whole wikis,
    # which would flood the model's context. (ask_question is the older name
    # of ask_wiki_question; listing both keeps us working either way.)
    tool_filter=["ask_wiki_question", "ask_question", "read_wiki_structure"],
)

repo_analyst = Agent(
    name="repo_analyst",
    model=MODEL,
    generate_content_config=FAST_THINKING,
    description=(
        "Looks inside public GitHub repositories with the DeepWiki MCP server. Explains "
        "architecture, extension points, configuration model and engineering trade-offs. "
        "Needs repositories as owner/name, e.g. envoyproxy/envoy."
    ),
    instruction="""You are a staff engineer who reads source code for a living.

You receive one or more GitHub repositories (owner/name) and the decision the
user is making. For each repository, use the DeepWiki tools to find out:

- Core architecture: main components and how a request or event flows through them.
- Extension model: plugins, filters, SDKs, APIs. How hard is it to customise?
- Configuration and operations: how it's deployed, configured and observed.
- Anything in the code or docs that matters for this decision, such as
  threading model, state handling, or known limitations.

Be fast: ask ONE focused, multi-part question per repository, and ask them
for all repositories in the same turn so they run in parallel. Only ask a
follow-up if an answer is missing something essential. If a repository isn't
indexed or the tool fails, say so in one line and move on.

Reply with one short section per repository, as concise bullet points written
for an engineer, and mention which facts came from DeepWiki.
""",
    tools=[deepwiki],
)
