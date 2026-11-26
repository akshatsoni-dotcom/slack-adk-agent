# Demo script: presenter run-of-show

Two sessions of about 60 minutes each. The timings are guides. ⏱ marks a step
with a wait you should plan around.

## Before each session (T-30 min)

- [ ] `gcloud auth application-default login` is fresh, and `gcloud config get-value project` shows the workshop project
- [ ] `python run_local.py "Kafka vs Pulsar?"` completes (this also warms up DeepWiki)
- [ ] Session 2: `./scripts/start.sh`, then send one @mention to the deployed bot
- [ ] Have `ENABLE_REPO_ANALYST=false` ready in case DeepWiki is down
- [ ] Terminal font large; `adk web` open in a browser tab; Slack open in another

---

## Session 1: Build and deploy an agent

| Time | Segment | What to show | Point to make |
|---|---|---|---|
| 0-10 | **ADK fundamentals** | The architecture diagram in the README | Agent = model + instructions + tools. Sessions keep the conversation. Runner drives the loop. |
| 10-15 | **The use case** | Run `run_local.py` with a question the audience picks | Live web research, not a canned demo |
| 15-25 | **Tools, 3 kinds** | `tools/scoring.py`, then `sub_agents/web_researcher.py`, then `repo_analyst.py` | Custom function (the docstring is the API), built-in tools (run inside Gemini), MCP (someone else's tools, with no wrapper code) |
| 25-30 | **Orchestration** | `agent.py`: the comment on AgentTool vs sub_agents | Why Google Search needs its own agent. Parallel delegation. |
| 30-35 | **Skills** | `skills/tech-decision-memo/SKILL.md`, then the `load_skill` events in `adk web` | Progressive disclosure. The memo format is a Markdown file the team owns. |
| 35-40 | **adk web traces** | Ask a question in `adk web`, then open the trace view | Every model call, tool call and timing is visible |
| 40-45 | **Deploy** ⏱ | `./scripts/deploy.sh`, walking through each flag | Service account = least privilege. min-instances, CPU always on. |
| 45-55 | *(during the build)* | Callbacks: `callbacks.py`, then demo the secrets guardrail | Rules that must always hold go in code, not prompts |
| 55-60 | **Runtime essentials** | `./scripts/logs.sh`: the `🔧 … called …` lines | Scaling (why max 1 here), memory (InMemory vs Vertex AI sessions), IAM |

**Prompts for Session 1:**
1. `Envoy vs HAProxy for L7 load balancing in front of internal APIs?`
2. Follow-up in the same session: `security matters most, re-weight it`
3. `what can you do?` (no tools are called; shows the model deciding)

---

## Session 2: Bring the agent into Slack

| Time | Segment | What to show | Point to make |
|---|---|---|---|
| 0-10 | **Slack app setup** | api.slack.com/apps: scopes, events, Socket Mode, tokens | 4 scopes only. Socket Mode = outbound connection, no public URL. |
| 10-25 | **Slack bridge** | `slack_bridge/app.py`: `on_mention`, then `handle_message` | Thread → session ID. Streaming events → live status message. Lock per thread. |
| 25-30 | **Formatting** | `slack_bridge/formatting.py` | The agent stays channel-agnostic; convert at the edge |
| 30-35 | **Run locally against Slack** | `python slack_bot.py`, then @mention in `#adk-test` | The same Runner loop as `run_local.py` |
| 35-45 | **Deploy and test** ⏱ | `./scripts/deploy.sh`, then test in a channel thread and in a DM | Stop the local bot first: Slack spreads events across connections, so threads would lose context |
| 45-60 | **Q&A** | Audience prompts live in Slack | (Roadmap: Gemini Enterprise, Agent Engine, evals, internal MCP) |

**Prompts for Session 2:**
1. Channel: `@adk-slack-agent Should we use Terraform or OpenTofu for new infra?` (licence risk)
2. Same thread: `what about Pulumi?` (adds an option, using the session)
3. DM: `ADK vs LangGraph for building internal agents?`, then `reset`

---

## If something goes wrong

| Problem | Do this |
|---|---|
| DeepWiki is slow or down | `ENABLE_REPO_ANALYST=false` in `.env`, then restart or redeploy. The memo still works from web research. |
| Answers are too slow for the room | `SUBAGENT_THINKING_LEVEL=minimal`; also drop the repo analyst |
| Gemini 404 | `GOOGLE_CLOUD_LOCATION=global` |
| The deploy build takes too long | Switch to the already-deployed instance (`./scripts/start.sh` beforehand) |
| Slack doesn't respond | Check `./scripts/logs.sh`; make sure only one bot process is running; re-invite the bot |
