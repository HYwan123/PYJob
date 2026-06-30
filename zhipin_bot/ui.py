import asyncio


def print_message(message: str) -> None:
    print(message)


def print_panel(message: str, title: str = "") -> None:
    print(f"\n[{title}]\n{message}\n")


async def ask_input(prompt: str) -> str:
    return await asyncio.to_thread(input, prompt)


async def ask_confirm(prompt: str) -> bool:
    answer = await ask_input(f"{prompt} [y/N]: ")
    return answer.strip().lower() in {"y", "yes"}
