#!/usr/bin/env python3
"""
Render.com entry point.

This file does three things:
1. Starts an HTTP server on the port Render assigns ($PORT, default 10000).
   Render requires the service to bind to $PORT and respond to HTTP — without
   it, Render marks the service as "failed to start" and kills it.
2. Starts the Telegram bot in the background (same asyncio event loop).
3. Syncs the SQLite database to a HF Dataset repo every 5 minutes so user
   data survives container restarts (Render free tier has no persistent disk).

Required environment variables (set as Render Environment Variables):
  - BOT_TOKEN    : Telegram bot token from @BotFather
  - ADMIN_IDS    : Comma-separated numeric admin user IDs

Optional (for database persistence across restarts):
  - HF_TOKEN     : Hugging Face access token (Write permission)
  - DB_REPO_ID   : Dataset repo ID, e.g. "Taha124d/db-downloaderr-bot"
"""
import asyncio
import logging
import os
import sys
import time
import shutil
import signal
from pathlib import Path

from aiohttp import web

# ─── Logging ───
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("entry")

# ─── Paths ───
DATA_DIR = Path(os.getenv("DATA_DIR", "/app/data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = DATA_DIR / "bot.sqlite3"

# ─── HTTP port (Render assigns this; default 10000) ───
PORT = int(os.getenv("PORT", "10000"))

# ─── DB persistence config ───
DB_REPO_ID = os.getenv("DB_REPO_ID", "").strip()
HF_TOKEN = os.getenv("HF_TOKEN", "").strip()

# ─── Shutdown flag ───
_shutting_down = False


# ═══════════════════════════════════════════════════════════════
#  Database persistence (HF Dataset repo sync)
# ═══════════════════════════════════════════════════════════════

def _sync_db_down_sync():
    """Download DB from HF Dataset repo (blocking, run in thread)."""
    from huggingface_hub import hf_hub_download
    downloaded = hf_hub_download(
        repo_id=DB_REPO_ID,
        filename="bot.sqlite3",
        repo_type="dataset",
        token=HF_TOKEN,
    )
    shutil.copy2(downloaded, DB_PATH)
    log.info("[db-sync] restored DB from %s", DB_REPO_ID)


async def sync_db_down():
    """Download DB from HF Dataset repo on startup."""
    if not DB_REPO_ID or not HF_TOKEN:
        log.info("[db-sync] disabled (set HF_TOKEN + DB_REPO_ID to enable)")
        return
    try:
        await asyncio.to_thread(_sync_db_down_sync)
    except Exception as e:
        log.info("[db-sync] no remote DB yet or download failed: %s", e)


def _sync_db_up_sync():
    """Upload DB to HF Dataset repo (blocking, run in thread)."""
    from huggingface_hub import upload_file
    import sqlite3, tempfile
    tmp = tempfile.NamedTemporaryFile(suffix=".sqlite3", delete=False)
    tmp.close()
    try:
        if DB_PATH.exists():
            src = sqlite3.connect(str(DB_PATH))
            dst = sqlite3.connect(tmp.name)
            src.backup(dst)
            dst.close()
            src.close()
        upload_file(
            path_or_fileobj=tmp.name,
            path_in_repo="bot.sqlite3",
            repo_id=DB_REPO_ID,
            repo_type="dataset",
            token=HF_TOKEN,
        )
        log.info("[db-sync] uploaded DB to %s", DB_REPO_ID)
    finally:
        try:
            os.unlink(tmp.name)
        except Exception:
            pass


async def sync_db_up():
    """Upload DB to HF Dataset repo."""
    if not DB_REPO_ID or not HF_TOKEN or not DB_PATH.exists():
        return
    try:
        await asyncio.to_thread(_sync_db_up_sync)
    except Exception as e:
        log.warning("[db-sync] upload failed: %s", e)


async def db_sync_loop():
    """Periodically upload DB (every 5 minutes)."""
    await asyncio.sleep(30)  # wait 30s after startup before first sync
    while not _shutting_down:
        await sync_db_up()
        await asyncio.sleep(300)  # 5 minutes


# ═══════════════════════════════════════════════════════════════
#  HTTP server (required by Render — must listen on $PORT)
# ═══════════════════════════════════════════════════════════════

async def health_handler(request):
    """Health check endpoint — returns 200 when the bot process is alive."""
    return web.json_response({
        "status": "ok",
        "bot": "running",
        "timestamp": int(time.time()),
    })


async def root_handler(request):
    """Root endpoint — simple info page."""
    html = """<!doctype html>
<html lang="fa" dir="rtl">
<head><meta charset="utf-8"><title>Telegram Downloader Bot</title>
<style>body{font-family:system-ui,sans-serif;text-align:center;padding:60px;background:#0d1117;color:#c9d1d9}
h1{color:#58a6ff}.ok{color:#3fb950;font-size:1.2em}</style></head>
<body>
<h1>📥 دانلودر بات تلگرام</h1>
<p class="ok">✅ بات در حال اجراست</p>
<p>این سرویس روی Render اجرا می‌شه. از بات داخل تلگرام استفاده کنید.</p>
<hr style="margin:30px 0;border:none;border-top:1px solid #30363d">
<p style="color:#8b949e">پینگ این آدرس با UptimeRobot برای بیدار ماندن سرویس:</p>
<code style="background:#161b22;padding:8px 12px;border-radius:6px">/health</code>
</body></html>"""
    return web.Response(text=html, content_type="text/html")


def create_web_app():
    app = web.Application()
    app.router.add_get("/health", health_handler)
    app.router.add_get("/", root_handler)
    return app


# ═══════════════════════════════════════════════════════════════
#  Bot runner
# ═══════════════════════════════════════════════════════════════

async def run_bot_forever():
    """Run the Telegram bot. Restart automatically on crash."""
    global _shutting_down

    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        log.error("❌ BOT_TOKEN تنظیم نشده! بات اجرا نمی‌شه.")
        log.error("   در Render → Environment → BOT_TOKEN را اضافه کنید.")
        return

    log.info("starting Telegram bot...")
    from bot.main import main as bot_main

    while not _shutting_down:
        try:
            await bot_main()
            log.info("bot main() exited normally (graceful shutdown)")
            _shutting_down = True
            break
        except asyncio.CancelledError:
            raise
        except SystemExit as e:
            log.error("bot called sys.exit(%s) — NOT restarting (check logs)", e.code)
            _shutting_down = True
            return
        except BaseException as e:
            log.error("bot crashed: %s", e, exc_info=True)
            log.info("restarting bot in 10s...")
        if not _shutting_down:
            await asyncio.sleep(10)


# ═══════════════════════════════════════════════════════════════
#  Signal handling
# ═══════════════════════════════════════════════════════════════

def _on_signal():
    global _shutting_down
    _shutting_down = True
    log.info("shutdown signal received, stopping gracefully...")


# ═══════════════════════════════════════════════════════════════
#  Main
# ═══════════════════════════════════════════════════════════════

async def amain():
    global _shutting_down

    log.info("═══════════════════════════════════════════════════")
    log.info("  Render entry point starting up")
    log.info("  PORT        = %s", PORT)
    log.info("  DATA_DIR    = %s", DATA_DIR)
    log.info("  DB_REPO_ID  = %s", DB_REPO_ID or "(not set)")
    log.info("  HF_TOKEN    = %s", "set" if HF_TOKEN else "(not set)")
    log.info("  BOT_TOKEN   = %s", "set" if os.getenv("BOT_TOKEN") else "(NOT SET!)")
    log.info("  ADMIN_IDS   = %s", os.getenv("ADMIN_IDS", "(not set)"))
    log.info("═══════════════════════════════════════════════════")

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, _on_signal)
        except (NotImplementedError, RuntimeError):
            pass

    # Restore DB from HF Dataset repo (if configured)
    await sync_db_down()

    # Start DB sync loop (uploads every 5 min)
    sync_task = asyncio.create_task(db_sync_loop())

    # Start bot in background
    bot_task = asyncio.create_task(run_bot_forever())

    # Start HTTP server on $PORT (Render requirement)
    app = create_web_app()
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", PORT)
    await site.start()
    log.info("✅ HTTP server listening on http://0.0.0.0:%s", PORT)
    log.info("   Health check: GET /health")

    try:
        while not _shutting_down:
            await asyncio.sleep(1)
    except asyncio.CancelledError:
        pass
    finally:
        log.info("shutting down...")
        await sync_db_up()
        sync_task.cancel()
        bot_task.cancel()
        try:
            await sync_task
        except asyncio.CancelledError:
            pass
        try:
            await bot_task
        except asyncio.CancelledError:
            pass
        await runner.cleanup()
        log.info("bye")


if __name__ == "__main__":
    try:
        asyncio.run(amain())
    except KeyboardInterrupt:
        pass
