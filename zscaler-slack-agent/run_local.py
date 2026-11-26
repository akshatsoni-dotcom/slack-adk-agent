"""Run Tech Scout once from the terminal, without Slack or the web UI.

    python run_local.py "Envoy vs HAProxy for L7 load balancing?"

Prints each step (which agent or tool the coordinator calls) and the final
answer. This is the same Runner loop the Slack bridge uses, so if it works
here, it works in Slack.
"""

import asyncio
import sys

from dotenv import load_dotenv

load_dotenv()  # must run before importing the agent, which reads config from env

from google.adk.runners import Runner  # noqa: E402
from google.adk.sessions import InMemorySessionService  # noqa: E402
from google.genai import types  # noqa: E402

from tech_scout.agent import root_agent  # noqa: E402

APP_NAME = "tech_scout"
DEFAULT_PROMPT = "Should we use OpenTelemetry Collector or Fluent Bit to ship logs from our edge nodes?"


async def main(prompt: str) -> None:
    session_service = InMemorySessionService()
    session = await session_service.create_session(app_name=APP_NAME, user_id="local-user")
    runner = Runner(agent=root_agent, app_name=APP_NAME, session_service=session_service)

    print(f"\n🙋 {prompt}\n")
    message = types.Content(role="user", parts=[types.Part(text=prompt)])

    async for event in runner.run_async(user_id="local-user", session_id=session.id, new_message=message):
        for call in event.get_function_calls():
            print(f"  → {event.author} calls {call.name}")
        for response in event.get_function_responses():
            print(f"  ← {response.name} returned")
        if event.is_final_response() and event.content and event.content.parts:
            answer = "".join(p.text for p in event.content.parts if p.text)
            print(f"\n🤖 {answer}\n")


if __name__ == "__main__":
    asyncio.run(main(" ".join(sys.argv[1:]) or DEFAULT_PROMPT))
