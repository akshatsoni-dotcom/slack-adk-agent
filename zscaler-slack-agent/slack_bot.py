"""Entry point: starts the Slack bridge. Used locally and by the Dockerfile.

    python slack_bot.py
"""

import asyncio

from slack_bridge.app import main

if __name__ == "__main__":
    asyncio.run(main())
