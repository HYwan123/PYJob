# CloakBrowser Zhipin Bot

一个基于 CloakBrowser / Playwright API 的 BOSS 直聘自动化实验项目。

当前脚本会打开指定的 BOSS 直聘职位搜索页，复用本地登录状态，遍历页面职位卡片，并自动点击职位详情里的“打招呼”按钮。默认只处理一轮，浏览器结束前会停住，方便观察页面状态。

## 环境

- Windows
- Python 3.11+
- uv

项目依赖写在 `pyproject.toml` 中，核心依赖是 `cloakbrowser`。

## 运行

推荐直接运行：

```powershell
.\start.bat
```

也可以手动执行：

```powershell
$env:UV_CACHE_DIR='C:\projects\python\cloakbrowser_test\.uv-cache'
uv run python -m main
```

首次运行 CloakBrowser 可能会下载 Chromium 二进制文件，需要等待一会儿。

## 登录状态

脚本使用 `auth.json` 保存 Playwright storage state。

- 如果存在 `auth.json`，会自动恢复登录状态。
- 如果不存在 `auth.json`，脚本会打开浏览器并要求手动登录；登录完成后回到终端按回车，登录状态会保存到 `auth.json`。

`auth.json` 可能包含登录凭据，已经加入 `.gitignore`，不要提交或分享。

## 配置

主要配置在 `zhipin_bot/config.py`：

```python
target_url = "https://www.zhipin.com/web/geek/jobs?city=101020100&jobType=1901&query=python"
max_rounds = 1
confirm_each_chat = False
keep_open_at_end = True
```

常改项：

- `target_url`：职位搜索页面 URL。
- `max_rounds`：处理轮数。
- `confirm_each_chat`：是否每次点击“打招呼”前询问确认。
- `keep_open_at_end`：脚本结束前是否等待回车再关闭浏览器。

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
