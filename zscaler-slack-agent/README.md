# Tech Scout: a multi-agent decision copilot in Slack

An [ADK](https://adk.dev) agent that engineers @mention in Slack to compare
technologies and get a short, evidence-based **decision memo**. Every answer
comes from live research.

> **@adk-slack-agent** should we use OpenTelemetry Collector or Fluent Bit to ship logs from our edge nodes?
>
> 🧭 Working on it…
> 🧠 Loading skill `tech-decision-memo` · 🌐 Researching the web (Google Search) · 📚 Reading the source repos (DeepWiki MCP) · 🧮 Scoring the options
>
> **🧭 Decision:** Fluent Bit vs OpenTelemetry Collector for edge log shipping
> **TL;DR:** Go with Fluent Bit. Its 15-30 MB footprint and built-in filesystem buffering suit constrained edge nodes…
> *(scoring table · key evidence · under the hood · recommendation · open-source risk · risks · sources)*
>
> **You (same thread):** security matters most for us, re-weight it
> **Tech Scout:** Re-weighting makes this a dead heat (3.91 vs 3.91). Choose OTel Collector if…, choose Fluent Bit if…

Built by Searce for the Zscaler ADK & GEAP sessions.

---

## Architecture

```mermaid
flowchart TB
    U["Slack user<br/>@mention or DM"] -- "Socket Mode<br/>(outbound WebSocket)" --> B
    subgraph CR["Cloud Run service: one container"]
        B["Slack bridge<br/>slack_bridge/app.py"] --> R["ADK Runner<br/>+ session per Slack thread"]
        R --> C["scout_coordinator (root agent)<br/>gemini-3.8-flash"]
        C -- AgentTool --> W["web_researcher<br/>Google Search + URL context"]
        C -- AgentTool --> A["repo_analyst<br/>McpToolset"]
        C --> S["score_options<br/>custom Python tool"]
        C --> K["SkillToolset<br/>tech-decision-memo · oss-risk-review"]
    end
    W -. "built-in tools run inside Gemini" .-> G["Gemini on Vertex AI"]
    A -- "MCP over HTTPS" --> D["DeepWiki MCP server<br/>public, no auth"]
    C --> G
```

| Piece | What it does | ADK concept it teaches |
|---|---|---|
| `scout_coordinator` | Plans, delegates, scores and writes the memo | Root agent, dynamic instructions, multi-agent orchestration |
| `web_researcher` | Live facts: versions, licences, CVEs, adoption | **Built-in tools** (`google_search`, `url_context`), and why they need their own agent |
| `repo_analyst` | Looks inside the GitHub repos | **MCP** with `McpToolset` and a remote Streamable HTTP server |
| `score_options` | Weighted scoring matrix and table | **Custom function tool** (plain Python, docstring = tool description) |
| `skills/` | The team's memo format and open-source risk checklist | **Skills** with `SkillToolset`, using progressive disclosure |
| `callbacks.py` | Secrets guardrail, tool logging, source links | **Callbacks** (before_model, before_tool, after_model) |
| `slack_bridge/` | Slack ↔ agent, live progress, Markdown → Slack format | **Runner**, **sessions**, event streaming |

### How a request flows

1. Slack sends the @mention to the bridge over Socket Mode. The bridge maps the
   Slack thread to an ADK session (`<channel>-<thread_ts>`), so follow-ups keep
   their context.
2. The coordinator loads the `tech-decision-memo` skill, plus `oss-risk-review`
   if the options are open source.
3. It calls **web_researcher and repo_analyst in parallel**, through `AgentTool`.
4. It turns the evidence into 1-5 scores and calls `score_options` for the
   arithmetic.
5. It writes the memo in the skill's template. The bridge converts the
   Markdown to Slack format and posts it in the thread.

Typical time: **about 90-140 s for a new comparison, and 15-30 s for a
follow-up** like "weight security higher".

---

## Project layout

```
zscaler-slack-agent/
├── tech_scout/                  # the ADK agent (works in adk web / adk run / Agents CLI)
│   ├── agent.py                 # root_agent: scout_coordinator
│   ├── config.py                # model, feature flags (env vars)
│   ├── callbacks.py             # guardrail, logging, grounding sources
│   ├── sub_agents/
│   │   ├── web_researcher.py    # Google Search + URL context
│   │   └── repo_analyst.py      # DeepWiki MCP via McpToolset
│   ├── tools/
│   │   └── scoring.py           # score_options() custom tool
│   └── skills/
│       ├── tech-decision-memo/  # SKILL.md + references/{memo-template,scoring-rubric}.md
│       └── oss-risk-review/     # SKILL.md + references/licence-guide.md
├── slack_bridge/
│   ├── app.py                   # Bolt (Socket Mode) + ADK Runner + health server
│   └── formatting.py            # Markdown -> Slack mrkdwn, message splitting
├── slack_bot.py                 # entry point (local and container)
├── run_local.py                 # one-shot terminal run, prints each step
├── tests/test_offline.py        # fast tests, no network
├── scripts/                     # deploy / start / stop / delete / logs
├── agents-cli-manifest.yaml     # makes this an Agents CLI project (agents-cli deploy / info)
├── pyproject.toml               # metadata only (version -> AGENT_VERSION); deps are in requirements.txt
├── Dockerfile                   # Slack worker image (agents-cli deploy builds this)
├── requirements.txt
└── .env.example
```

---

## Prerequisites

- The admin setup from **[Admin Pre-req] ADK & GEAP Session** is done: the
  project has APIs enabled, the participant group has its roles, and the
  `adk-workshop-runtime` service account exists.
- The workstation setup from the **Participant Pre-read**: Python 3.10+, `uv`,
  `gcloud`, `gcloud auth application-default login`, and Agents CLI
  (`uv tool install google-agents-cli`).
- For Slack: a test workspace and the `adk-slack-agent` app, with scopes
  `app_mentions:read`, `chat:write`, `im:history`, `im:read`, events
  `app_mention` and `message.im`, Socket Mode on, and both tokens.

No extra permissions are needed. Google Search and URL context run inside
Gemini, which is covered by **Vertex AI User**. DeepWiki is public and needs
no key.

---

## 1. Run it locally

```bash
cd zscaler-slack-agent
uv venv && source .venv/bin/activate
uv pip install -r requirements-dev.txt

cp .env.example .env        # set GOOGLE_CLOUD_PROJECT (Slack tokens can wait)
```

Three ways to talk to the agent:

```bash
# a) Terminal, one question, prints every step the coordinator takes
python run_local.py "Envoy vs HAProxy for L7 load balancing in front of internal APIs?"

# b) ADK dev UI: chat, plus traces of every model and tool call (great for teaching)
adk web          # open http://localhost:8000 and pick "tech_scout"

# c) Offline tests (no Gemini, Slack or network)
python -m pytest -q
```

For local runs, use the plain `adk` CLI, which comes with `google-adk`.
This repo started from an `agents-cli create` scaffold (see
`../agents-cli-scaffold/`). It keeps the scaffold's `agents-cli-manifest.yaml`,
so `agents-cli info` and `agents-cli deploy` work here. It replaces the
scaffold's FastAPI server with a Slack worker, so `agents-cli playground` and
`agents-cli run` (which talk to that server) aren't used. `adk web` and
`run_local.py` cover the same ground.

## 2. Connect Slack (still on your laptop)

Add `SLACK_BOT_TOKEN` (xoxb-…) and `SLACK_APP_TOKEN` (xapp-…) to `.env`, then:

```bash
python slack_bot.py
```

In Slack, run `/invite @adk-slack-agent` in `#adk-test` and mention the bot.
Socket Mode means **no public URL, ngrok or firewall change is needed**.

## 3. Deploy to Cloud Run

Set `WORKSHOP_NAME` in `.env` (for example `jdoe`) so your service is
`tech-scout-jdoe`, then:

```bash
./scripts/deploy.sh --dry-run   # show the exact gcloud command; secrets print as ***
./scripts/deploy.sh             # deploy with agents-cli (Cloud Build + Cloud Run, ~3-5 min)
./scripts/logs.sh               # tail logs: look for "🔧 scout_coordinator called …"
./scripts/stop.sh               # scale to zero when you're done (no compute cost)
./scripts/start.sh              # bring it back before a demo
./scripts/delete.sh             # remove the service

DEPLOY_WITH=gcloud ./scripts/deploy.sh   # fallback without agents-cli, same result
```

`deploy.sh` wraps `agents-cli deploy` (install it with
`uv tool install google-agents-cli`). Under the hood that runs
`gcloud run deploy --source .`, so Cloud Build builds **this repo's
Dockerfile**. Agents CLI copies every value in `.env` into the service's
environment variables, which is how the Slack tokens get there.

What `deploy.sh` sets, and why:

| Setting | Why |
|---|---|
| `--service-account adk-workshop-runtime@…` | Least privilege: the agent can only call Gemini and write logs. **Agents CLI sets no service account by default**, so without this the service would run as the Compute Engine default account. |
| `--no-allow-unauthenticated` | Nothing calls the service from outside; Socket Mode is outbound only |
| `--min-instances 1 --max-instances 1` | One instance stays up to hold the Slack WebSocket. Only one, because sessions are in memory: with two, a thread's follow-up could reach the instance that doesn't have its history. (Slack sends each event to only one open connection, so more instances wouldn't mean duplicate replies.) Agents CLI's default maximum is 10. |
| `--no-cpu-throttling` | Keeps the CPU on outside HTTP requests, so the WebSocket and agent runs keep working |
| `--memory 1Gi` | Plenty for this agent; the Agents CLI default is 4Gi |
| `--service-name tech-scout-<WORKSHOP_NAME>` | One service per participant |

> Stop your service after the session: `min-instances 1` with CPU always on is billed continuously.

---

## Try these prompts

| Prompt | What it shows |
|---|---|
| `Envoy vs HAProxy for L7 load balancing in front of internal APIs?` | Full flow: both sub-agents in parallel, scoring, both skills |
| *(same thread)* `security matters most for us, re-weight it` | Session memory: re-scores in about 20 s without new research |
| `Should we use Terraform or OpenTofu for new infra?` | `oss-risk-review` picks up the licence change (BSL vs MPL) |
| `Kafka vs Pulsar for our event bus?` | DeepWiki explains the different storage architectures |
| `ADK vs LangGraph for building internal agents?` | A meta question that goes down well with this audience |
| `what can you do?` | Small talk: no tools are called |
| `compare x vs y, my key is AKIAABCDEFGHIJKLMNOP` | Guardrail callback blocks it before the model is called |

---

## Configuration

| Variable | Default | Notes |
|---|---|---|
| `GOOGLE_CLOUD_PROJECT` | (none) | Workshop project ID |
| `GOOGLE_CLOUD_LOCATION` | `global` | Where **Gemini** is called. `gemini-3.8-flash` is served from `global`. This is not where Cloud Run runs. |
| `SCOUT_MODEL` | `gemini-3.8-flash` | Used by all three agents |
| `SUBAGENT_THINKING_LEVEL` | `low` | `minimal` / `low` / `medium` / `high` for the two sub-agents. Lower is faster. |
| `ENABLE_REPO_ANALYST` | `true` | `false` runs without the DeepWiki MCP (the fallback if it's down) |
| `DEEPWIKI_MCP_URL` | `https://mcp.deepwiki.com/mcp` | Any Streamable HTTP MCP server |
| `SLACK_BOT_TOKEN` / `SLACK_APP_TOKEN` | (none) | Slack app tokens |
| `WORKSHOP_NAME`, `REGION`, `RUNTIME_SA` | (none) / `us-central1` / `adk-workshop-runtime@…` | Used by the deploy scripts |

---

## Design notes (talking points)

**AgentTool, not `sub_agents`.** With `sub_agents=[…]` the root *transfers*
the conversation, and the sub-agent answers the user and keeps the following
turns. With `AgentTool(agent)` the root *calls* the agent like a function and
stays in charge, so it can run several agents in parallel and combine their
results into one answer. "Research, then synthesise" behind one Slack bot
needs `AgentTool`.

**Why Google Search has its own agent.** Built-in tools such as
`google_search` and code execution must be the only tool in their agent.
Wrapping them in a sub-agent exposed with `AgentTool` is the documented
pattern. (ADK ≥ 1.16 also has `GoogleSearchTool(bypass_multi_tools_limit=True)`.)

**Skills vs instructions.** The root prompt says *when* to use each skill.
The *how* (method, template, rubric, licence table) lives in `skills/` and is
loaded only when needed. A team can change its memo format by editing a
Markdown file, without touching the code.

**Python for the maths, the model for judgement.** The model picks the scores.
`score_options` computes the weighted result, so the numbers are always
correct and the same inputs give the same output.

**Citations from metadata.** `append_web_sources` builds the source list from
Google Search grounding metadata, not from the model's memory.

**A channel-agnostic agent.** The agent writes standard Markdown. The Slack
bridge converts it to mrkdwn at the edge, so the same agent works in `adk web`
and Slack, and later in Gemini Enterprise.

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| `404 … Publisher model … gemini-3.8-flash` | Set `GOOGLE_CLOUD_LOCATION=global`. The model isn't served from `us-central1`. |
| `No API key was provided` | `.env` wasn't loaded or `GOOGLE_GENAI_USE_VERTEXAI` isn't `true`. Run from the project folder. |
| 403 calling Gemini locally | Run `gcloud auth application-default login`, and check you're in the workshop group |
| Repo analysis says "could not be completed" | DeepWiki hasn't indexed that repo, or is slow. Try again, or set `ENABLE_REPO_ANALYST=false`. |
| Bot doesn't reply in a channel | `/invite @adk-slack-agent`. Check `./scripts/logs.sh` for errors. |
| Follow-up in a thread "forgets" earlier context | Another process (for example your local `slack_bot.py`) is also connected and got that event. Slack spreads events across open connections, and each process has its own in-memory sessions. Run only one. |
| Slack shows "This is still a work in progress" | App Home > enable Messages Tab |

---

## From workshop to production

- **Sessions:** swap `InMemorySessionService` for `VertexAiSessionService`
  (Agent Engine) or `DatabaseSessionService`, so history survives restarts.
  Then you can run more than one instance.
- **Secrets:** move the Slack tokens to Secret Manager (`--set-secrets`).
- **Safety:** replace the regex guardrail with Model Armor or Sensitive Data
  Protection.
- **Quality:** add an eval set and run it with `agents-cli eval` on every
  change.
- **Distribution:** deploy to Agent Engine and publish to Gemini Enterprise
  (`agents-cli publish gemini-enterprise`), so the same agent is available
  outside Slack.
- **Internal knowledge:** point `McpToolset` at an internal MCP server, such
  as architecture decision records, a service catalogue or runbooks, to ground
  decisions in Zscaler's own context.
