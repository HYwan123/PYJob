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
    confirm_each_chat: bool = False
    keep_open_at_end: bool = True
    card_selector: str = ".card-area"
    chat_button_selector: str = ".op-btn-chat"
    cancel_button_selector: str = ".cancel-btn"
    limit_message_selector: str = ".chat-block-body p"
    limit_confirm_selector: str = ".chat-block-container .sure-btn"
    card_wait_timeout_ms: int = 30000
    navigation_timeout_ms: int = 60000
    network_idle_timeout_ms: int = 10000
    between_rounds_delay_ms: int = 30000
    after_card_click_delay_ms: int = 1000
    after_chat_click_delay_ms: int = 1500


DEFAULT_CONFIG = BotConfig()
