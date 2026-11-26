"""Callbacks: deterministic Python hooks that run around model and tool calls.

ADK calls these at fixed points in the agent loop. They are a good place for
rules that must ALWAYS hold, because they don't depend on the model obeying a
prompt:

- block_secrets       before_model_callback on the root agent: stops a turn
                      if the user pasted something that looks like a secret,
                      before anything is sent to the model or to external tools.
- log_tool_call       before_tool_callback on the root agent: one log line per
                      tool call, visible in Cloud Logging on Cloud Run.
- append_web_sources  after_model_callback on web_researcher: adds the real
                      source links from Google Search grounding metadata, so
                      citations come from Google, not from the model's memory.
"""

import logging
import re
from typing import Any

from google.adk.agents.callback_context import CallbackContext
from google.adk.models import LlmRequest, LlmResponse
from google.adk.tools.base_tool import BaseTool
from google.adk.tools.tool_context import ToolContext
from google.genai import types

logger = logging.getLogger("tech_scout")

# A few well-known credential formats. In production you would use a managed
# service such as Model Armor or Sensitive Data Protection instead.
_SECRET_PATTERNS = {
    "Google API key": re.compile(r"AIza[0-9A-Za-z_\-]{35}"),
    "AWS access key": re.compile(r"\b(AKIA|ASIA)[0-9A-Z]{16}\b"),
    "Slack token": re.compile(r"\bxox[abprs]-[0-9A-Za-z-]{10,}|\bxapp-[0-9A-Za-z-]{10,}"),
    "GitHub token": re.compile(r"\b(ghp|gho|ghs|ghu|github_pat)_[0-9A-Za-z_]{20,}"),
    "private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
}


def _latest_user_text(llm_request: LlmRequest) -> str:
    for content in reversed(llm_request.contents or []):
        if content.role == "user":
            return " ".join(p.text for p in (content.parts or []) if p.text)
    return ""


def block_secrets(callback_context: CallbackContext, llm_request: LlmRequest) -> LlmResponse | None:
    """Skips the model call and answers directly if the user's message contains a credential."""
    text = _latest_user_text(llm_request)
    found = [name for name, pattern in _SECRET_PATTERNS.items() if pattern.search(text)]
    if not found:
        return None  # None means "carry on as normal".

    logger.warning("Blocked a request containing: %s", ", ".join(found))
    return LlmResponse(
        content=types.Content(
            role="model",
            parts=[
                types.Part(
                    text=(
                        f"🔒 Your message seems to contain a credential ({', '.join(found)}). "
                        "I haven't sent it to the model or to any search or MCP tool. "
                        "Please revoke that credential if it's real, then ask again without it."
                    )
                )
            ],
        )
    )


def log_tool_call(tool: BaseTool, args: dict[str, Any], tool_context: ToolContext) -> dict | None:
    """Logs every tool the root agent calls. Returning None lets the call go ahead."""
    preview = {k: (str(v)[:120] + "…" if len(str(v)) > 120 else v) for k, v in args.items()}
    logger.info("🔧 %s called %s %s", tool_context.agent_name, tool.name, preview)
    return None


def append_web_sources(callback_context: CallbackContext, llm_response: LlmResponse) -> LlmResponse | None:
    """Adds a 'Sources' list built from Google Search grounding metadata to the final answer."""
    metadata = llm_response.grounding_metadata
    if llm_response.partial or not metadata or not metadata.grounding_chunks:
        return None
    if not llm_response.content or not llm_response.content.parts:
        return None

    sources, seen = [], set()
    for chunk in metadata.grounding_chunks:
        web = chunk.web
        if not web or not web.uri or web.uri in seen:
            continue
        seen.add(web.uri)
        sources.append(f"- [{web.title or web.domain or 'source'}]({web.uri})")
    if not sources:
        return None

    llm_response.content.parts.append(types.Part(text="\n\nSources (from Google Search):\n" + "\n".join(sources[:8])))
    return llm_response
