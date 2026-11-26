"""Tech Scout root agent: the coordinator.

    scout_coordinator  (root: plans, delegates, scores, writes the memo)
    ├── web_researcher   AgentTool -> Google Search + URL context (built-in tools)
    ├── repo_analyst     AgentTool -> DeepWiki MCP server (public, no auth)
    ├── score_options    custom Python function tool
    └── SkillToolset     tech-decision-memo, oss-risk-review (loaded on demand)

Orchestration choice: AgentTool, not sub_agents.
  - sub_agents=[...]: the root *transfers* the conversation; the sub-agent
    then answers the user directly and owns the following turns.
  - AgentTool(agent):  the root *calls* the agent like a function, gets its
    result back, and stays in charge. It can call several in one turn, combine
    their results and write one answer.
For a "research, then synthesise" workflow behind one Slack bot, AgentTool is
the right fit. It's also the documented way to use Google Search alongside
other tools.
"""

from datetime import date
from pathlib import Path

from google.adk.agents import Agent
from google.adk.agents.readonly_context import ReadonlyContext
from google.adk.skills import load_skills_from_dir
from google.adk.tools.agent_tool import AgentTool
from google.adk.tools.skill_toolset import SkillDiscoveryMode, SkillToolset

from .callbacks import block_secrets, log_tool_call
from .config import ENABLE_REPO_ANALYST, MODEL
from .sub_agents import repo_analyst, web_researcher
from .tools import score_options

# --- Skills ------------------------------------------------------------------
# Each folder in skills/ holds a SKILL.md (when to use it, plus instructions)
# and optional reference files. The model starts with only each skill's name
# and description, loads the instructions when a request needs them, and reads
# the reference files only when the instructions point to them. This is
# "progressive disclosure", and it keeps the root prompt small.
SKILLS_DIR = Path(__file__).parent / "skills"

skills = SkillToolset(
    skills=load_skills_from_dir(SKILLS_DIR),
    # EAGER puts the (small) skill catalogue in the system prompt, saving a
    # list_skills round-trip. LAZY suits large or changing catalogues.
    discovery_mode=SkillDiscoveryMode.EAGER,
)

# --- Tools -------------------------------------------------------------------
tools = [AgentTool(agent=web_researcher)]
if ENABLE_REPO_ANALYST:
    tools.append(AgentTool(agent=repo_analyst))
tools += [score_options, skills]


def _instruction(ctx: ReadonlyContext) -> str:
    repo_step = (
        "   - repo_analyst: for open-source options, pass the GitHub repos (owner/name)\n"
        "     and the decision context. If you know the repos (you usually do for\n"
        "     well-known projects), call it IN THE SAME TURN as web_researcher so\n"
        "     both run in parallel. Otherwise call it after web_researcher reports them.\n"
        if ENABLE_REPO_ANALYST
        else ""
    )
    return f"""You are Tech Scout, a technical decision copilot for engineers.
Today is {date.today():%d %B %Y}.

People ask you to compare technologies, products, vendors or approaches, or to
check whether something is a good idea. You coordinate specialist agents and
write a short, evidence-based decision memo.

How to work (be fast: do independent steps in the same turn):
1. Load the `tech-decision-memo` skill and follow its method and template.
   If an option is open source, or the user asks about risk, security or
   licensing, also load `oss-risk-review`.
2. Gather evidence by delegating, ideally in ONE round:
   - Keep each delegation request short (3-6 lines): the options, the context,
     and what to focus on. The specialists already know their job.
   - web_researcher: give it ALL the options and the decision context in a
     single request. If you loaded `oss-risk-review`, include its research
     items (licence, recent CVEs, release history, OpenSSF Scorecard) in that
     same request. Don't send a second research request unless something
     important is missing.
{repo_step}3. Score the options and call the `score_options` function tool directly
   (it's a normal tool, not code). Never compute scores yourself.
4. Write the memo exactly in the skill's template.

Follow-ups in the same conversation ("weight cost higher", "add option X",
"why not Y?"): reuse what you already found, and only research what's new.
If the user changes the weights, call `score_options` again.

If the request isn't a technical question or decision, such as small talk or
"what can you do", answer briefly yourself without calling any tools, and give
2 example questions.

Never make up facts, versions, dates or links. Only use what your tools returned.
"""


root_agent = Agent(
    name="scout_coordinator",
    model=MODEL,
    description="Tech Scout: compares technologies and writes evidence-based decision memos.",
    instruction=_instruction,
    tools=tools,
    before_model_callback=block_secrets,
    before_tool_callback=log_tool_call,
)
