@echo off
setlocal

cd /d "%~dp0"
set "UV_CACHE_DIR=%CD%\.uv-cache"

uv run python -m main

pause
