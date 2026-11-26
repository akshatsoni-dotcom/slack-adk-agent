"""Runtime settings for Tech Scout, read from environment variables.

Everything the agent needs to know about its environment lives here, so the
agent code itself never reads os.environ directly. Change behaviour with the
.env file locally, or with --set-env-vars on Cloud Run.
"""

import os

from google.genai import types


def _flag(name: str, default: str = "true") -> bool:
    return os.getenv(name, default).strip().lower() in ("1", "true", "yes", "on")


# Gemini model used by every agent. gemini-3.8-flash is served from Vertex
# AI's "global" endpoint, so set GOOGLE_CLOUD_LOCATION=global. That setting
# only controls where Gemini is called; Cloud Run still runs in us-central1.
MODEL = os.getenv("SCOUT_MODEL", "gemini-3.8-flash")

# The repo_analyst sub-agent depends on a public, third-party MCP server
# (DeepWiki). Set ENABLE_REPO_ANALYST=false to run with web research only,
# e.g. if the MCP server is unreachable on the day.
ENABLE_REPO_ANALYST = _flag("ENABLE_REPO_ANALYST")

# DeepWiki's public MCP endpoint (Streamable HTTP, no authentication).
DEEPWIKI_MCP_URL = os.getenv("DEEPWIKI_MCP_URL", "https://mcp.deepwiki.com/mcp")

# Gemini 3 models "think" before answering. The sub-agents do focused fact
# gathering, so low thinking makes them much faster with little loss in
# quality. The coordinator keeps the model's default for better judgement.
FAST_THINKING = types.GenerateContentConfig(
    thinking_config=types.ThinkingConfig(thinking_level=os.getenv("SUBAGENT_THINKING_LEVEL", "low"))
)
