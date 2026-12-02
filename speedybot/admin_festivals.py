"""Telegram management for scheduled sales campaigns."""

import time
from contextlib import closing
from datetime import datetime, timedelta, timezone
from html import escape

from . import context as C
from . import festivals


TEHRAN = timezone(timedelta(hours=3, minutes=30))
PAGE_SIZE = 8
CREATE_GUIDE = (
    "مشخصات جشنواره را در شش خط بفرستید. زمان‌ها به وقت تهران و تاریخ‌ها میلادی هستند.\n\n"
    "۱. نام جشنواره (حداکثر ۶۰ حرف)\n"
    "۲. نوع و مقدار تخفیف: <code>percent 20</code> یا <code>fixed 50000</code> (تومان)\n"
    "۳. مخاطب و عملیات: <code>all</code> همه، <code>first</code> خرید اول، <code>trial</code> کاربران تست؛ "
    "سپس <code>new</code> خرید، <code>renewal</code> تمدید یا <code>both</code> هر دو. "
    "برای خرید اول و کاربران تست فقط <code>new</code> مجاز است.\n"
    "۴. شروع: <code>now</code> برای شروع فوری یا <code>YYYY-MM-DD HH:MM</code>\n"
    "۵. پایان: <code>YYYY-MM-DD HH:MM</code> یا تعداد روز از شروع، مثل <code>7d</code>\n"
    "۶. سقف کل و سقف هر کاربر (به همین ترتیب؛ صفر یعنی نامحدود)\n\n"
    "<b>نمونه با شروع فوری و پایان هفت روز بعد</b>\n"
    "<pre>جشنواره خرید اول\npercent 20\nfirst new\nnow\n7d\n100 1</pre>\n"
    "پس از ثبت، جشنواره طبق زمان تعیین‌شده اجرا می‌شود."
)


def _parse_campaign(text, now):
    lines = text.strip().splitlines()
    if len(lines) != 6:
        raise ValueError("اطلاعات را در شش خط بفرستید.")
    title, discount, targeting, start, end, limits = (line.strip() for line in lines)
    if not 1 <= len(title) <= 60:
        raise ValueError("نام جشنواره باید ۱ تا ۶۰ حرف باشد.")
    try:
        discount_type, value = discount.upper().split()
        audience, scope = targeting.upper().split()
        value = int(value)
        total, per_user = map(int, limits.split())
    except ValueError:
        raise ValueError("نوع، مقدار، مخاطب، عملیات و سقف‌ها را طبق نمونه وارد کنید.") from None
    if not ((discount_type == "PERCENT" and 1 <= value <= 99)
            or (discount_type == "FIXED" and 1 <= value <= 10**12)):
        raise ValueError("تخفیف درصدی باید ۱ تا ۹۹ و مبلغ ثابت باید ۱ تا ۱٬۰۰۰٬۰۰۰٬۰۰۰٬۰۰۰ تومان باشد.")
    if audience not in festivals.AUDIENCES or scope not in festivals.SCOPES or (audience != "ALL" and scope != "NEW"):
        raise ValueError("مخاطب و عملیات را بررسی کنید. خرید اول و کاربران تست فقط برای خرید جدید هستند.")
    if not 0 <= total <= 10**9 or not 0 <= per_user <= 10**9:
        raise ValueError("هر سقف باید بین صفر و یک میلیارد باشد.")
    try:
        starts_at = now if start.lower() == "now" else _timestamp(start)
        if end.lower().endswith("d"):
            days = int(end[:-1])
            if not 1 <= days <= 365:
                raise ValueError
            ends_at = starts_at + days * 86400
        else:
            ends_at = _timestamp(end)
    except (ValueError, OverflowError, OSError):
        raise ValueError("تاریخ و ساعت را مثل نمونه وارد کنید. مدت بر حسب روز باید ۱ تا ۳۶۵ باشد.") from None
    if ends_at <= max(starts_at, now):
        raise ValueError("پایان جشنواره باید بعد از زمان شروع و زمان فعلی باشد.")
    return title, discount_type, value, audience, scope, starts_at, ends_at, total, per_user


def _timestamp(value):
    return int(datetime.strptime(value, "%Y-%m-%d %H:%M").replace(tzinfo=TEHRAN).timestamp())


def _time_label(timestamp):
    return datetime.fromtimestamp(timestamp, TEHRAN).strftime("%Y-%m-%d %H:%M")


def _status(row, now):
    if row["ends_at"] <= now:
        return "⚪ پایان‌یافته"
    if not row["enabled"]:
        return "⏸ متوقف"
    return "🗓 زمان‌بندی‌شده" if row["starts_at"] > now else "🟢 فعال"


def _list(chat_id, page):
    with closing(C.db()) as conn:
        rows = conn.execute(
            "SELECT id,title,starts_at,ends_at,enabled FROM festivals ORDER BY id DESC LIMIT ? OFFSET ?",
            (PAGE_SIZE + 1, page * PAGE_SIZE),
        ).fetchall()
    now = int(time.time())
    markup = C.CORE.types.InlineKeyboardMarkup(row_width=1)
    markup.add(C.inline("➕ ساخت جشنواره", callback_data="fest:create", style_name="success"))
    for row in rows[:PAGE_SIZE]:
        markup.add(C.inline(f"{row['title']} · {_status(row, now)}", callback_data=f"fest:show:{row['id']}"))
    navigation = []
    if page > 0:
        navigation.append(C.inline("صفحه قبل", callback_data=f"fest:list:{page - 1}"))
    if len(rows) > PAGE_SIZE:
        navigation.append(C.inline("صفحه بعد", callback_data=f"fest:list:{page + 1}"))
    if navigation:
        markup.row(*navigation)
    markup.add(C.inline("↩️ پنل مدیریت", callback_data="plus:home"))
    body = "برای دیدن شرایط، آمار و توقف جشنواره، آن را انتخاب کنید." if rows else "هنوز جشنواره‌ای ثبت نشده است."
    C.BOT.send_message(chat_id, f"🎉 <b>جشنواره‌های فروش</b>\n\n{body}", parse_mode="HTML", reply_markup=markup)


def _show(chat_id, festival_id):
    now = int(time.time())
    with closing(C.db()) as conn:
        row = conn.execute("SELECT * FROM festivals WHERE id=?", (festival_id,)).fetchone()
        stats = conn.execute(
            f"""SELECT COUNT(*) AS used,
                    COUNT(CASE WHEN status='APPROVED' THEN 1 END) AS approved,
                    COALESCE(SUM(CASE WHEN status='APPROVED' THEN discount_amount ELSE 0 END), 0) AS savings
                FROM transactions WHERE festival_id=? AND {festivals.COUNTED_ORDER}""",
            (festival_id, now - festivals.CHECKOUT_TTL),
        ).fetchone()
    markup = C.CORE.types.InlineKeyboardMarkup(row_width=1)
    if not row:
        _list(chat_id, 0)
        return
    used = stats["used"]
    approved = stats["approved"]
    discount = f"{row['value']}٪" if row["discount_type"] == "PERCENT" else f"{row['value']:,} تومان"
    if row["ends_at"] > now:
        label = "⏸ توقف جشنواره" if row["enabled"] else "▶️ از سرگیری جشنواره"
        desired = 0 if row["enabled"] else 1
        markup.add(C.inline(label, callback_data=f"fest:set:{festival_id}:{desired}"))
    markup.add(C.inline("↩️ جشنواره‌ها", callback_data="fest:admin"))
    C.BOT.send_message(
        chat_id,
        f"🎉 <b>{escape(row['title'])}</b>\n"
        f"{_status(row, now)} · #{festival_id}\n\n"
        f"🎟 تخفیف: <b>{discount}</b>\n"
        f"👥 مخاطب: {festivals.AUDIENCES[row['audience']]}\n"
        f"🛒 عملیات: {festivals.SCOPES[row['scope']]}\n"
        f"🕒 تهران: {_time_label(row['starts_at'])} تا {_time_label(row['ends_at'])}\n"
        f"🎫 سقف کل: {row['max_uses'] or 'نامحدود'} · هر کاربر: {row['per_user_limit'] or 'نامحدود'}\n\n"
        f"✅ خرید موفق: {approved:,} · ⏳ رزروشده: {used - approved:,}\n"
        f"💰 تخفیف خریدهای موفق: {stats['savings']:,} تومان",
        parse_mode="HTML", reply_markup=markup,
    )


def create(message):
    from .admin_ux import _send_wizard

    actor = message.from_user.id
    try:
        campaign = _parse_campaign(message.text or "", int(time.time()))
    except ValueError as exc:
        _send_wizard(message.chat.id, actor, "ساخت جشنواره", f"❌ {escape(str(exc))}\n\n{CREATE_GUIDE}", create)
        return
    with closing(C.db()) as conn, conn:
        cur = conn.execute(
            """INSERT INTO festivals
               (title,discount_type,value,audience,scope,starts_at,ends_at,max_uses,per_user_limit)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            campaign,
        )
        festival_id = cur.lastrowid
    C.audit("FESTIVAL_CREATED", actor, festival_id, campaign[0])
    _show(message.chat.id, festival_id)


def callback(call):
    actor, chat_id = call.from_user.id, call.message.chat.id
    if not C.is_admin(actor):
        C.BOT.answer_callback_query(call.id, "دسترسی مدیریت لازم است.", show_alert=True)
        return
    C.BOT.answer_callback_query(call.id)
    _, action, *args = call.data.split(":")
    if action == "admin":
        _list(chat_id, 0)
    elif action == "list":
        _list(chat_id, int(args[0]))
    elif action == "show":
        _show(chat_id, int(args[0]))
    elif action == "set":
        festival_id, enabled = map(int, args)
        with closing(C.db()) as conn, conn:
            changed = conn.execute(
                "UPDATE festivals SET enabled=? WHERE id=? AND enabled<>? AND ends_at>?",
                (enabled, festival_id, enabled, int(time.time())),
            ).rowcount
        if changed:
            C.audit("FESTIVAL_ENABLED" if enabled else "FESTIVAL_PAUSED", actor, festival_id)
        _show(chat_id, festival_id)
