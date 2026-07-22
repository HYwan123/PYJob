import os
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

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
        self.browser: Any | None = None
        self.context: Any | None = None
        self.page: Any | None = None
        self.login_state_restored = False

    async def run(self) -> None:
        Path(self.config.final_screenshot_path).parent.mkdir(exist_ok=True)

        self.browser = await launch_async(
            headless=False,
            humanize=self.config.humanize_browser,
        )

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
            try:
                self.context = await self.browser.new_context(
                    storage_state=self.config.storage_state_path,
                )
                self.login_state_restored = True
                return
            except Exception as exc:
                print_panel(
                    "Failed to load saved login state. "
                    "A fresh browser context will be opened instead.",
                    title="Login state warning",
                )
                print_message(f"storage_state error: {exc}")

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

    def _is_target_search_page(self) -> bool:
        current = urlparse(self.page.url)
        target = urlparse(self.config.target_url)
        if current.scheme != target.scheme or current.netloc != target.netloc:
            return False
        if current.path != target.path:
            return False

        current_query = parse_qs(current.query, keep_blank_values=True)
        target_query = parse_qs(target.query, keep_blank_values=True)
        for key, value in target_query.items():
            if current_query.get(key) != value:
                return False

        return True

    async def _restore_job_list(self) -> None:
        current_url = self.page.url
        if self._is_target_search_page():
            print_message("Refreshing job list page...")
            await self.page.reload(
                wait_until="domcontentloaded",
                timeout=self.config.navigation_timeout_ms,
            )
            try:
                await self.page.wait_for_load_state(
                    "networkidle",
                    timeout=self.config.network_idle_timeout_ms,
                )
            except Exception:
                print_message("networkidle timeout after refresh; continuing...")
            return

        print_panel(
            "Page navigated away from the target job list. "
            "Reloading the configured job list URL and continuing.",
            title="Navigation",
        )
        print_message(f"current url: {current_url}")
        print_message(f"target url: {self.config.target_url}")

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
            print_message("networkidle timeout after returning; continuing...")

    async def _ensure_target_page(self) -> None:
        if self._is_target_search_page():
            return

        await self._restore_job_list()

    async def _ensure_login_state(self) -> None:
        if self.login_state_restored:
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
            should_stop = await self._process_round()
            if should_stop:
                return

            print_message("\nRound finished.")
            if round_index + 1 < self.config.max_rounds:
                print_message("Waiting 30 seconds before the next round...")
                await self.page.wait_for_timeout(self.config.between_rounds_delay_ms)

    async def _process_round(self) -> bool:
        processed_count = 0

        while processed_count < self.config.max_jobs_per_round:
            await self._ensure_target_page()
            cards = await self._wait_for_job_cards()
            total_cards = len(cards)
            if total_cards == 0:
                print_message("No job cards found; ending this round.")
                return False

            remaining = self.config.max_jobs_per_round - processed_count
            jobs_in_this_batch = min(
                total_cards,
                remaining,
                self.config.jobs_per_refresh,
            )
            print_message(
                f"Found {total_cards} job cards; processing {jobs_in_this_batch} "
                "before refresh.",
            )

            for index in range(jobs_in_this_batch):
                try:
                    await self._ensure_target_page()
                    cards = await self._wait_for_job_cards()
                    if index >= len(cards):
                        print_message(
                            "The job list became shorter after navigation; "
                            "refreshing before the next batch.",
                        )
                        break

                    label_index = processed_count + 1
                    should_stop = await self._process_card(
                        index,
                        jobs_in_this_batch,
                        cards[index],
                        label_index,
                    )
                    processed_count += 1
                except Exception as exc:
                    print_message(
                        f"Job {processed_count + 1} failed; skipped. error: {exc}",
                    )
                    processed_count += 1
                    continue

                if should_stop:
                    return True

            if processed_count < self.config.max_jobs_per_round:
                await self._restore_job_list()
            await self.page.wait_for_timeout(self.config.next_page_delay_ms)

        print_message(
            f"Processed {processed_count}/{self.config.max_jobs_per_round} jobs.",
        )
        return False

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

    async def _process_card(
        self,
        index: int,
        total: int,
        card,
        label_index: int,
    ) -> bool:
        print_message(
            f"\nProcessing job {label_index}/{self.config.max_jobs_per_round} "
            f"(batch item {index + 1}/{total})...",
        )
        await card.click()
        await self.page.wait_for_timeout(self.config.after_card_click_delay_ms)

        chat_button = self.page.locator(self.config.chat_button_selector).first
        try:
            await chat_button.wait_for(
                state="visible",
                timeout=self.config.action_timeout_ms,
            )
        except Exception:
            print_message("No chat button found; skipped.")
            return False

        if self.config.confirm_each_chat:
            should_click = await ask_confirm("Click this job's chat button")
            if not should_click:
                print_message("Skipped.")
                return False

        await chat_button.click(timeout=self.config.action_timeout_ms)
        print_message("Chat button clicked.")
        await self.page.wait_for_timeout(self.config.after_chat_click_delay_ms)

        if await self._is_daily_limit_reached():
            print_panel(
                "Daily chat limit reached. The script will stop.",
                title="Limit",
            )
            sure_button = self.page.locator(self.config.limit_confirm_selector)
            if await sure_button.is_visible():
                await sure_button.click(timeout=self.config.action_timeout_ms)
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
            await cancel_button.click(timeout=self.config.action_timeout_ms)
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
            try:
                await self.page.screenshot(path=self.config.final_screenshot_path)
                print_message(
                    f"Final screenshot saved: {self.config.final_screenshot_path}",
                )
            except Exception as exc:
                print_message(f"Failed to save final screenshot: {exc}")
        if self.context:
            try:
                await self.context.storage_state(path=self.config.storage_state_path)
                print_message(
                    f"Login state saved: {self.config.storage_state_path}",
                )
            except Exception as exc:
                print_message(f"Failed to save login state: {exc}")
            try:
                await self.context.close()
            except Exception as exc:
                print_message(f"Failed to close context: {exc}")
        if self.browser:
            try:
                await self.browser.close()
            except Exception as exc:
                print_message(f"Failed to close browser: {exc}")
