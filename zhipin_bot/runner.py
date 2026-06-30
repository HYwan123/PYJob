import asyncio

from zhipin_bot.bot import ZhipinBot
from zhipin_bot.config import DEFAULT_CONFIG
from zhipin_bot.ui import print_message


async def run_async() -> None:
    bot = ZhipinBot(DEFAULT_CONFIG)
    await bot.run()


def run() -> None:
    try:
        asyncio.run(run_async())
    except KeyboardInterrupt:
        print_message("\nInterrupted by user.")
    except Exception as exc:
        print_message(f"\nScript error: {exc}")
