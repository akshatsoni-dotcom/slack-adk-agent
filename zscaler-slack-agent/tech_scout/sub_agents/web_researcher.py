"""Sub-agent 1: web_researcher, with Google Search and URL context.

Both tools are Gemini *built-in* tools: they run inside Gemini on Google's side,
not in our container. No API key or extra permission is needed beyond the
Vertex AI User role the service account already has.

Why a separate agent? ADK only allows Google Search alone in an agent's tools
(it can't sit next to custom Python tools). The standard pattern is to give it
its own agent and expose that agent to the root as a tool with AgentTool.
"""

from datetime import date

from google.adk.agents import Agent
from google.adk.agents.readonly_context import ReadonlyContext
from google.adk.tools import google_search, url_context

from ..callbacks import append_web_sources
from ..config import FAST_THINKING, MODEL


def _instruction(ctx: ReadonlyContext) -> str:
    # An instruction can be a function, so we can inject today's date. This
    # stops the model treating its training data as "the latest".
    return f"""You are a senior technology researcher. Today is {date.today():%d %B %Y}.

You receive a research request about one or more technologies, products or
approaches. For EACH option, use Google Search to find current, verifiable facts:

- What it is and who maintains it (company, foundation, community).
- Latest stable version and its release date; how actively it is maintained.
- Licence, and any recent licence changes.
- Adoption signals: notable users, ecosystem, cloud/managed offerings.
- Strengths and known weaknesses: performance, scalability, operational
  complexity, security track record (recent CVEs), common complaints.
- Its GitHub repository as owner/name, if it is open source.

Rules:
- Be fast. Run your searches for all options together, and read a full page
  with URL context only when a search snippet isn't enough (at most 2 pages).
- Prefer official docs, release notes, foundation pages and reputable
  engineering blogs.
- Separate facts from opinions. Say when something is unclear or disputed.
- Never invent version numbers, dates or URLs. If you can't find it, say so.

Reply with one section per option, as concise bullet points (about 150 words
per option), and finish with a line "GitHub repos: owner/name, owner/name"
(or "GitHub repos: none").
"""


web_researcher = Agent(
    name="web_researcher",
    model=MODEL,
    generate_content_config=FAST_THINKING,
    description=(
        "Researches technologies, products and vendors on the live web with Google Search. "
        "Returns current facts per option (versions, maintenance, licence, adoption, "
        "strengths, weaknesses) and their GitHub repos."
    ),
    instruction=_instruction,
    tools=[google_search, url_context],
    after_model_callback=append_web_sources,
)
