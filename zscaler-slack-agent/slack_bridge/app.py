"""Slack bridge: runs the Tech Scout agent behind a Slack app (Socket Mode).

Flow for each message:

  Slack event (@mention or DM)
    -> map the Slack thread to an ADK session (so follow-ups keep context)
    -> post a status message ("🧭 On it...")
    -> run the agent with Runner.run_async(), streaming events
         each tool call updates the status message live
    -> convert the final Markdown answer to Slack mrkdwn and post it

Socket Mode means the app opens an outbound WebSocket to Slack, so the
service needs no public URL. Cloud Run still expects the container to listen
on $PORT, so we also run a tiny health-check web server.
"""

import asyncio
import logging
import os
import re
import time
from collections import defaultdict

from aiohttp import web
from dotenv import load_dotenv

load_dotenv()  # before importing the agent, which reads its config from env

from google.adk.runners import Runner  # noqa: E402
from google.adk.sessions import InMemorySessionService  # noqa: E402
from google.genai import types  # noqa: E402
from slack_bolt.adapter.socket_mode.async_handler import AsyncSocketModeHandler  # noqa: E402
from slack_bolt.async_app import AsyncApp  # noqa: E402

from tech_scout.agent import root_agent  # noqa: E402

from .formatting import markdown_to_slack, split_for_slack  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("slack_bridge")

APP_NAME = "tech_scout"
RESET_WORDS = {"reset", "new", "start over", "clear"}

# What we show in Slack while each tool runs. Unknown tools fall back to their name.
STEP_LABELS = {
    "web_researcher": "🌐 Researching the web (Google Search)",
    "repo_analyst": "📚 Reading the source repos (DeepWiki MCP)",
    "score_options": "🧮 Scoring the options",
    "load_skill": "🧠 Loading skill",
    "load_skill_resource": "📄 Reading skill reference",
    "list_skills": "🗂️ Checking available skills",
}

# --- ADK wiring ---------------------------------------------------------------
# InMemorySessionService keeps conversations in this process's memory. That's
# fine for one Cloud Run instance in a workshop. In production, use
# VertexAiSessionService or DatabaseSessionService so history survives restarts
# and is shared across instances.
session_service = InMemorySessionService()
runner = Runner(agent=root_agent, app_name=APP_NAME, session_service=session_service)

# One lock per conversation, so two quick messages in the same thread are
# handled one after the other, not interleaved.
_session_locks: defaultdict[str, asyncio.Lock] = defaultdict(asyncio.Lock)
# Lets a DM user say "reset" to start a fresh conversation.
_dm_generation: defaultdict[str, int] = defaultdict(int)

_missing = [v for v in ("SLACK_BOT_TOKEN", "SLACK_APP_TOKEN") if not os.environ.get(v)]
if _missing:
    raise SystemExit(f"Missing {', '.join(_missing)}. Add them to .env (see .env.example).")

slack = AsyncApp(token=os.environ["SLACK_BOT_TOKEN"])


def _clean(text: str) -> str:
    """Removes the bot's @mention (<@U123ABC>) from the message."""
    return re.sub(r"<@[A-Z0-9]+>", "", text or "").strip()


async def _ensure_session(user_id: str, session_id: str) -> None:
    session = await session_service.get_session(app_name=APP_NAME, user_id=user_id, session_id=session_id)
    if session is None:
        await session_service.create_session(app_name=APP_NAME, user_id=user_id, session_id=session_id)
        logger.info("Created session %s", session_id)


def _step_label(call) -> str:
    label = STEP_LABELS.get(call.name, f"🔧 {call.name}")
    if call.name == "load_skill":
        label += f" `{(call.args or {}).get('skill_name') or (call.args or {}).get('name', '')}`"
    return label


async def handle_message(*, client, channel: str, text: str, session_id: str, thread_ts: str | None) -> None:
    """Runs one user message through the agent and posts the reply."""
    # ADK scopes sessions by (app, user_id, session_id). We use the channel as
    # the "user" so everyone in a thread shares one conversation.
    user_id = channel

    status = await client.chat_postMessage(channel=channel, thread_ts=thread_ts, text="🧭 On it…")
    steps: list[str] = []
    started = time.monotonic()

    async def show(lines: list[str], header: str = "🧭 Working on it…") -> None:
        try:
            await client.chat_update(channel=channel, ts=status["ts"], text="\n".join([header, *lines]))
        except Exception:  # a failed progress update must never break the reply
            logger.warning("Could not update status message", exc_info=True)

    async with _session_locks[session_id]:
        await _ensure_session(user_id, session_id)
        answer = ""
        try:
            message = types.Content(role="user", parts=[types.Part(text=text)])
            async for event in runner.run_async(user_id=user_id, session_id=session_id, new_message=message):
                new_steps = [_step_label(c) for c in event.get_function_calls()]
                if new_steps:
                    steps.extend(s for s in new_steps if s not in steps)
                    await show(steps)
                if event.is_final_response() and event.content and event.content.parts:
                    answer = "".join(p.text for p in event.content.parts if p.text and not p.thought)
        except Exception as exc:
            logger.exception("Agent run failed")
            await show(steps, header=f"⚠️ Something went wrong: `{type(exc).__name__}: {exc}`")
            return

    elapsed = time.monotonic() - started
    await show(steps, header=f"✅ Done in {elapsed:.0f}s")
    logger.info("Answered session %s in %.1fs (%d steps)", session_id, elapsed, len(steps))

    for chunk in split_for_slack(markdown_to_slack(answer or "I couldn't produce an answer. Please try again.")):
        await client.chat_postMessage(channel=channel, thread_ts=thread_ts, text=chunk, unfurl_links=False)


@slack.event("app_mention")
async def on_mention(event, client):
    """@Tech Scout in a channel. Replies in a thread; one thread = one conversation."""
    channel = event["channel"]
    thread_ts = event.get("thread_ts") or event["ts"]
    text = _clean(event.get("text", ""))
    if not text:
        await client.chat_postMessage(
            channel=channel, thread_ts=thread_ts,
            text="👋 Ask me to compare technologies, e.g. _Envoy vs HAProxy for L7 load balancing?_",
        )
        return
    await handle_message(client=client, channel=channel, text=text,
                         session_id=f"{channel}-{thread_ts}", thread_ts=thread_ts)


@slack.event("message")
async def on_direct_message(event, client):
    """Direct messages. The whole DM is one conversation until the user says 'reset'."""
    if event.get("channel_type") != "im" or event.get("bot_id") or event.get("subtype"):
        return  # ignore channel messages (handled by app_mention), bots and edits
    channel = event["channel"]
    text = _clean(event.get("text", ""))

    if text.lower() in RESET_WORDS:
        _dm_generation[channel] += 1
        await client.chat_postMessage(channel=channel, text="🧹 Fresh start. What are we deciding?")
        return

    thread_ts = event.get("thread_ts")  # reply in a thread only if the user started one
    session_id = f"{channel}-{thread_ts}" if thread_ts else f"{channel}-dm{_dm_generation[channel]}"
    await handle_message(client=client, channel=channel, text=text, session_id=session_id, thread_ts=thread_ts)


@slack.event("app_home_opened")
async def on_app_home_opened():
    pass  # acknowledge, so Bolt doesn't log "unhandled event"


async def _start_health_server() -> None:
    """Cloud Run sends traffic and health checks to $PORT. Locally, PORT is unset and we skip this."""
    port = os.environ.get("PORT")
    if not port:
        return
    app = web.Application()
    app.router.add_get("/", lambda _: web.Response(text="Tech Scout Slack bridge is running"))
    app.router.add_get("/healthz", lambda _: web.Response(text="ok"))
    web_runner = web.AppRunner(app)
    await web_runner.setup()
    await web.TCPSite(web_runner, "0.0.0.0", int(port)).start()
    logger.info("Health server listening on port %s", port)


async def main() -> None:
    await _start_health_server()
    logger.info("⚡ Tech Scout is connecting to Slack (Socket Mode), model=%s", root_agent.model)
    await AsyncSocketModeHandler(slack, os.environ["SLACK_APP_TOKEN"]).start_async()
