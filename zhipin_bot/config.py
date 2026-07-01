from dataclasses import dataclass


@dataclass(frozen=True)
class BotConfig:
    target_url: str = (
        "https://www.zhipin.com/web/geek/jobs"
        "?city=101020100&jobType=1901"
        "&query=python"
    )
    storage_state_path: str = "auth.json"
    final_screenshot_path: str = "artifacts/final_state.png"
    max_rounds: int = 1
    max_jobs_per_round: int = 120
    jobs_per_refresh: int = 5
    confirm_each_chat: bool = False
    keep_open_at_end: bool = True
    humanize_browser: bool = False
    card_selector: str = ".card-area"
    chat_button_selector: str = ".op-btn-chat"
    cancel_button_selector: str = ".cancel-btn"
    limit_message_selector: str = ".chat-block-body p"
    limit_confirm_selector: str = ".chat-block-container .sure-btn"
    card_wait_timeout_ms: int = 30000
    navigation_timeout_ms: int = 60000
    network_idle_timeout_ms: int = 10000
    action_timeout_ms: int = 5000
    between_rounds_delay_ms: int = 30000
    next_page_delay_ms: int = 1000
    after_card_click_delay_ms: int = 500
    after_chat_click_delay_ms: int = 500


DEFAULT_CONFIG = BotConfig()
