import os
from pathlib import Path

from cloakbrowser import launch_async

from zhipin_bot.config import BotConfig
from zhipin_bot.ui import ask_confirm, ask_input, print_message, print_panel


DAILY_LIMIT_MESSAGE = (
    "\u4eca\u65e5\u6c9f\u901a\u4eba\u6570\u5df2\u8fbe\u4e0a\u9650"
    "\uff0c\u8bf7\u660e\u5929\u518d\u8bd5"
)


class ZhipinBot:
    def __init__(self, config: BotConfig) -> None:
        self.config = config
        self.browser = None
        self.context = None
        self.page = None

    async def run(self) -> None:
        Path(self.config.final_screenshot_path).parent.mkdir(exist_ok=True)

        self.browser = await launch_async(headless=False, humanize=True)

        try:
            await self._open_context()
            await self._open_target_page()
            await self._ensure_login_state()
            await self._process_rounds()
            await self._pause_before_close()
        finally:
            await self._close()

    async def _open_context(self) -> None:
        if os.path.exists(self.config.storage_state_path):
            print_panel(
                f"Found {self.config.storage_state_path}; restoring login state.",
                title="Login state",
            )
            self.context = await self.browser.new_context(
                storage_state=self.config.storage_state_path,
            )
            return

        print_panel(
            f"{self.config.storage_state_path} not found; manual login is required.",
            title="Login state",
        )
        self.context = await self.browser.new_context()

    async def _open_target_page(self) -> None:
        self.page = await self.context.new_page()
        print_message("Opening target page...")
        await self.page.goto(
            self.config.target_url,
            wait_until="domcontentloaded",
            timeout=self.config.navigation_timeout_ms,
        )

        try:
            await self.page.wait_for_load_state(
                "networkidle",
                timeout=self.config.network_idle_timeout_ms,
            )
        except Exception:
            print_message("networkidle timeout; continuing with page inspection...")

    async def _ensure_login_state(self) -> None:
        if os.path.exists(self.config.storage_state_path):
            return

        title = await self.page.title()
        print_message(f"page title: {title}")
        print_panel(
            "Please log in inside the browser window. Then return here and press Enter.",
            title="Manual step",
        )
        await ask_input("Press Enter after login...")
        await self.context.storage_state(path=self.config.storage_state_path)
        print_panel(
            f"Login state saved to {self.config.storage_state_path}",
            title="Saved",
        )

    async def _process_rounds(self) -> None:
        for round_index in range(self.config.max_rounds):
            print_message(
                f"\nRound started: {round_index + 1}/{self.config.max_rounds}",
            )
            cards = await self._wait_for_job_cards()
            print_message(f"Found {len(cards)} job cards.")

            for index, card in enumerate(cards):
                should_stop = await self._process_card(index, len(cards), card)
                if should_stop:
                    return

            print_message("\nRound finished.")
            if round_index + 1 < self.config.max_rounds:
                print_message("Waiting 30 seconds before the next round...")
                await self.page.wait_for_timeout(self.config.between_rounds_delay_ms)

    async def _wait_for_job_cards(self):
        try:
            await self.page.locator(self.config.card_selector).first.wait_for(
                state="visible",
                timeout=self.config.card_wait_timeout_ms,
            )
        except Exception:
            await self._print_debug_page_state()

        return await self.page.locator(self.config.card_selector).all()

    async def _print_debug_page_state(self) -> None:
        title = await self.page.title()
        body_text = ""
        try:
            body_text = await self.page.locator("body").inner_text(timeout=3000)
        except Exception:
            pass

        print_panel(
            "No job cards appeared before timeout. The page may still be loading, "
            "blocked by verification, logged out, or the selector may have changed.",
            title="Debug",
        )
        print_message(f"title: {title}")
        print_message(f"url: {self.page.url}")
        if body_text:
            print_message("body preview:")
            print_message(body_text[:1200])

    async def _process_card(self, index: int, total: int, card) -> bool:
        print_message(f"\nProcessing job {index + 1}/{total}...")
        await card.click()
        await self.page.wait_for_timeout(self.config.after_card_click_delay_ms)

        chat_buttons = await self.page.locator(self.config.chat_button_selector).all()
        if not chat_buttons:
            print_message("No chat button found; skipped.")
            return False

        if self.config.confirm_each_chat:
            should_click = await ask_confirm("Click this job's chat button")
            if not should_click:
                print_message("Skipped.")
                return False

        await chat_buttons[0].click()
        print_message("Chat button clicked.")
        await self.page.wait_for_timeout(self.config.after_chat_click_delay_ms)

        if await self._is_daily_limit_reached():
            print_panel(
                "Daily chat limit reached. The script will stop.",
                title="Limit",
            )
            sure_button = self.page.locator(self.config.limit_confirm_selector)
            if await sure_button.is_visible():
                await sure_button.click()
            return True

        await self._close_chat_popup()
        return False

    async def _is_daily_limit_reached(self) -> bool:
        limit_message = self.page.locator(self.config.limit_message_selector)
        if not await limit_message.is_visible():
            return False

        text = ((await limit_message.text_content()) or "").strip()
        return text == DAILY_LIMIT_MESSAGE

    async def _close_chat_popup(self) -> None:
        cancel_button = self.page.locator(self.config.cancel_button_selector)
        if await cancel_button.is_visible():
            await cancel_button.click()
            print_message("Popup closed.")
            return

        print_message("No popup close button found.")

    async def _pause_before_close(self) -> None:
        if not self.config.keep_open_at_end:
            return

        print_panel(
            "Browser is still open for inspection. Press Enter here to close it.",
            title="Paused",
        )
        await ask_input("Press Enter to close...")

    async def _close(self) -> None:
        print_message("\nClosing browser...")
        if self.page:
            await self.page.screenshot(path=self.config.final_screenshot_path)
            print_message(
                f"Final screenshot saved: {self.config.final_screenshot_path}",
            )
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
