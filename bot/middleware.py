import time

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup

from . import config
from .db import db

_cache: dict = {}  # uid -> (banned, ts)
_notified: dict = {}


def invalidate(uid):
    _cache.pop(uid, None)


class Gate(BaseMiddleware):
    async def __call__(self, handler, event, data):
        user = data.get("event_from_user")
        chat = data.get("event_chat")
        if user and not user.is_bot:
            now = time.time()
            hit = _cache.get(user.id)
            if not hit or now - hit[1] > 60:
                try:
                    banned = await db.touch_user(user)
                    if chat and chat.type in ("group", "supergroup"):
                        await db.touch_chat(chat)
                except Exception:
                    banned = hit[0] if hit else False
                _cache[user.id] = (banned, now)
            banned = _cache[user.id][0]
            if user.id not in config.ADMIN_IDS:
                if banned:
                    if isinstance(event, CallbackQuery):
                        await event.answer("⛔ ارباب، دسترسی شما مسدود شده.", show_alert=True)
                    return
                try:
                    maint = (await db.get_kv("maintenance", "0")) == "1"
                except Exception:
                    maint = False
                if maint:
                    if now - _notified.get(user.id, 0) > 300:
                        _notified[user.id] = now
                        try:
                            msg = "🔧 بات در حالت تعمیر است؛ لطفاً بعداً مراجعه کنید."
                            if isinstance(event, CallbackQuery):
                                await event.answer(msg, show_alert=True)
                            elif hasattr(event, "answer"):
                                await event.answer(msg)
                        except Exception:
                            pass
                    elif isinstance(event, CallbackQuery):
                        try: await event.answer("بات در حال تعمیر است.", show_alert=True)
                        except Exception: pass
                    return
            # Required-channel membership gate; admins remain able to configure the bot.
            if user.id not in config.ADMIN_IDS:
                try:
                    enabled = (await db.get_kv("force_join_enabled", "0")) == "1"
                    channels = await db.required_channels() if enabled else []
                    missing = []
                    bot = data.get("bot")
                    for ch in channels:
                        try:
                            member = await bot.get_chat_member(ch["chat_id"], user.id)
                            if member.status in ("left", "kicked"):
                                missing.append(ch)
                        except Exception:
                            # Misconfigured/private channel or bot without admin/member visibility:
                            # fail closed and expose the configured join URL to the user.
                            missing.append(ch)
                    if missing:
                        rows = [[InlineKeyboardButton(text=f"عضویت در {ch['title'][:45]}",
                                                      url=ch["invite_url"])] for ch in missing]
                        rows.append([InlineKeyboardButton(text="✅ بررسی عضویت", callback_data="join:check")])
                        markup = InlineKeyboardMarkup(inline_keyboard=rows)
                        msg = "برای استفاده از ربات، ابتدا در کانال‌های زیر عضو شوید و سپس بررسی عضویت را بزنید."
                        if isinstance(event, CallbackQuery):
                            await event.answer("ابتدا در کانال‌های اجباری عضو شوید.", show_alert=True)
                        elif hasattr(event, "answer"):
                            await event.answer(msg, reply_markup=markup)
                        return
                except Exception:
                    # DB/Telegram errors are logged by outer error handler; never bypass access policy.
                    if isinstance(event, CallbackQuery):
                        await event.answer("بررسی عضویت موقتاً ممکن نیست.", show_alert=True)
                    return
        return await handler(event, data)
