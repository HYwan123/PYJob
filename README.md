# CloakBrowser Zhipin Bot

基于 CloakBrowser / Playwright API 的 BOSS 直聘自动化实验项目。

脚本会打开配置里的职位搜索页，复用本地登录状态，批量处理职位卡片，并点击职位详情里的“立即沟通/打招呼”按钮。默认每处理 5 个职位刷新一次页面，累计处理到 120 个职位后停止。

## 环境

- Windows
- Python 3.11+
- uv

核心依赖在 `pyproject.toml` 中，主要是 `cloakbrowser`。

## 运行

推荐直接运行：

```powershell
.\start.bat
```

也可以手动运行：

```powershell
uv run python -m main
```

首次运行 CloakBrowser 可能会下载 Chromium，需要等待一会儿。

## 登录状态

脚本使用 `auth.json` 保存 Playwright storage state。

- 存在 `auth.json` 时，会自动恢复登录状态。
- 不存在 `auth.json` 时，会打开浏览器要求手动登录。
- 登录完成后回到终端按回车，状态会保存到 `auth.json`。

`auth.json` 可能包含登录凭据，已经加入 `.gitignore`，不要提交或分享。

## 配置

主要配置在 `zhipin_bot/config.py`。

职位搜索相关：

```python
city = "101020100"          # 城市编码，当前是上海
job_type = "1901"           # 职位类型，1901 表示全职
experience = "101"          # 工作经验，101 表示经验不限
# experience = None         # 不需要工作经验筛选时，改成 None
keyword = "python"          # 搜索关键词
```

运行节奏相关：

```python
max_rounds = 1
max_jobs_per_round = 120
jobs_per_refresh = 5
```

含义：

- `keyword`：搜索关键词，例如 `python`、`agent开发`。
- `city`：城市编码。
- `job_type`：职位类型编码，当前 `1901` 表示全职。
- `experience`：工作经验编码，当前 `101` 表示经验不限；设为 `None` 时不会拼接 `experience` 参数。
- `max_rounds`：完整任务轮数。通常保持 `1` 即可。
- `max_jobs_per_round`：每一轮最多处理多少个职位。
- `jobs_per_refresh`：处理多少个职位后刷新一次页面。
- `confirm_each_chat`：是否每次点击前询问确认。
- `keep_open_at_end`：结束前是否等待回车再关闭浏览器。
- `humanize_browser`：是否开启 CloakBrowser 的人类化鼠标/滚动模拟。

`target_url` 会根据 `base_url`、`city`、`job_type`、`experience`、`keyword` 自动生成，不需要手写整条搜索 URL。

当前默认生成的搜索参数相当于：

```text
city=101020100
jobType=1901
experience=101
query=python
```

当前默认运行效果：

```text
跑 1 轮
每轮最多处理 120 个职位
每处理 5 个职位刷新一次页面
```

## 项目结构

```text
main.py                 # 正式入口
start.bat               # Windows 启动脚本
zhipin_bot/
  bot.py                # 自动化主流程
  config.py             # 配置
  runner.py             # 运行封装和异常处理
  ui.py                 # 终端输入输出
```

## 本地文件

以下文件/目录是本地运行产物，不应提交：

```text
.uv-cache/
.venv/
auth.json
browser_profile/
artifacts/
__pycache__/
```

## 注意

请控制运行频率，并遵守目标网站的服务条款。这个项目用于本地学习和实验，不建议用于高频、批量或绕过限制的行为。
