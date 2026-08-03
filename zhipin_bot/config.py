from dataclasses import dataclass, field
from urllib.parse import urlencode


@dataclass(frozen=True)
class BotConfig:
    # BOSS 直聘职位搜索页基础地址。
    base_url: str = "https://www.zhipin.com/web/geek/jobs"

    # 城市编码：101020100 表示上海。
    city: str = "101020100"

    # 区,按编号
    multi_business_district: list[str] = field(
        default_factory=lambda: ["310104", "310105", "310114", "310107", "310118"],
    )

    # 职位类型：1901 表示全职。
    job_type: str = "1901"

    # 工作经验筛选：101 表示经验不限；设为 None 时不拼接 experience 参数。
    experience: str | None = None

    # 搜索关键词，例如 python、agent开发、agent 全栈。
    keyword: str = "fastapi"

    # 登录状态文件，保存 cookies/localStorage 等 Playwright storage state。
    storage_state_path: str = "auth.json"

    # 脚本结束时保存的最终截图路径。
    final_screenshot_path: str = "artifacts/final_state.png"

    # 完整任务轮数。通常保持 1；大于 1 时会跑完一轮后等待再跑下一轮。
    max_rounds: int = 1

    # 每一轮最多处理多少个职位。
    max_jobs_per_round: int = 120

    # 每处理多少个职位后刷新一次搜索页。
    jobs_per_refresh: int = 5

    # 是否每次点击“立即沟通/打招呼”前询问确认。
    confirm_each_chat: bool = False

    # 任务结束后是否保持浏览器打开，等待终端回车后再关闭。
    keep_open_at_end: bool = True

    # 是否启用 CloakBrowser 的人类化鼠标/滚动模拟。
    humanize_browser: bool = False

    # 职位卡片选择器。
    card_selector: str = ".card-area"

    # “立即沟通/打招呼”按钮选择器。
    chat_button_selector: str = ".op-btn-chat"

    # 常规弹窗取消/关闭按钮选择器。
    cancel_button_selector: str = ".cancel-btn"

    # 每日沟通人数上限提示文本选择器。
    limit_message_selector: str = ".chat-block-body p"

    # 每日沟通人数上限弹窗确认按钮选择器。
    limit_confirm_selector: str = ".chat-block-container .sure-btn"

    # 等待职位卡片出现的最长时间，单位毫秒。
    card_wait_timeout_ms: int = 1000

    # 页面跳转/刷新最长等待时间，单位毫秒。
    navigation_timeout_ms: int = 1000

    # 等待网络空闲的最长时间，单位毫秒；超时后脚本会继续。
    network_idle_timeout_ms: int = 1000

    # 单次按钮等待/点击动作的最长时间，单位毫秒。
    action_timeout_ms: int = 5000

    # 多轮任务之间的等待时间，单位毫秒。
    between_rounds_delay_ms: int = 1000

    # 每批刷新后的短暂停顿时间，单位毫秒。
    next_page_delay_ms: int = 1000

    # 点击职位卡片后等待详情区域更新的时间，单位毫秒。
    after_card_click_delay_ms: int = 500

    # 点击“立即沟通/打招呼”后等待弹窗或状态更新的时间，单位毫秒。
    after_chat_click_delay_ms: int = 500

    @property
    def target_url(self) -> str:
        params = {
            "city": self.city,
            "jobType": self.job_type,
            "query": self.keyword,
        }
        if self.multi_business_district:
            params["multiBusinessDistrict"] = ",".join(self.multi_business_district)
        if self.experience:
            params["experience"] = self.experience

        query = urlencode(params)
        return f"{self.base_url}?{query}"


DEFAULT_CONFIG = BotConfig()
