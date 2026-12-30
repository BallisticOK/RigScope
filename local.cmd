@echo off
setlocal
cd /d "%~dp0"
set COOKIE_SECURE=false
set REGISTRATION=open
set DATABASE_URL=sqlite:///rigscope.db
uv run alembic upgrade head && uv run uvicorn main:app --host 127.0.0.1 --port 18765 --no-proxy-headers
