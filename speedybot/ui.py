from html import escape

from . import context as C
from . import festivals
from .storage import backfill_categories


def main_menu():
    t = C.CORE.types
    m = t.ReplyKeyboardMarkup(resize_keyboard=True, is_persistent=True)
    buttons = []
    if C.menu_visible("buy"):
        buttons.append(C.reply("🛍 مشاهده و خرید پلان‌ها", "buy"))
    if C.menu_visible("account"):
        buttons.append(C.reply("👤 حساب کاربری", "account"))
    if C.menu_visible("trial") and C.CORE.trial_enabled():
        buttons.append(C.reply("🎁 دریافت تست رایگان", "trial"))
    if C.menu_visible("affiliate"):
        buttons.append(t.KeyboardButton("🤝 همکاری در فروش"))
    if C.menu_visible("guide"):
        buttons.append(C.reply("📲 راهنمای اتصال", "guide"))
    if C.menu_visible("faq"):
        buttons.append(t.KeyboardButton("📚 راهنما و سوالات"))
    if C.menu_visible("rewards"):
        buttons.append(t.KeyboardButton("🎟 کد هدیه / تخفیف"))
    if C.menu_visible("feedback") and C.setting("feedback_enabled", "1") == "1":
        buttons.append(t.KeyboardButton("⭐ نظر و امتیاز"))
    if C.menu_visible("support"):
        buttons.append(C.reply("📞 پشتیبانی", "support"))

    for i in range(0, len(buttons), 2):
        m.row(*buttons[i : i + 2])
    return m


def admin_menu():
    t = C.CORE.types
    m = t.InlineKeyboardMarkup(row_width=2)
    rows = [
        (
            C.inline("📊 گزارش فروش", callback_data="admin:stats", style_name="primary"),
            C.inline("📦 پلان‌ها", callback_data="admin:plans", style_name="primary"),
        ),
        (
            C.inline("🗂 دسته‌بندی پلان‌ها", callback_data="plus:categories", style_name="primary"),
            C.inline("🗑 حذف پلان/دسته", callback_data="fix:delete", style_name="danger"),
        ),
        (
            C.inline("🧪 تست و Inboundها", callback_data="fix:inbounds", style_name="primary"),
            C.inline("🎯 تست اختصاصی", callback_data="plus:trialoverrides", style_name="primary"),
        ),
        (
            C.inline("👥 Groups", callback_data="admin:groups"),
            C.inline("📈 CRM", callback_data="admin:crm", style_name="primary"),
        ),
        (
            C.inline("⭐ بازخورد مشتری", callback_data="plus:feedback", style_name="primary"),
            C.inline("📣 پیام هدفمند", callback_data="plus:broadcast", style_name="primary"),
        ),
        (
            C.inline("🎟 کد و پاداش", callback_data="admin:rewards"),
            C.inline("🤝 همکاری در فروش", callback_data="admin:affiliate"),
        ),
        (
            C.inline("🎉 جشنواره‌های فروش", callback_data="fest:admin", style_name="primary"),
        ),
        (
            C.inline("📲 راهنمای اتصال", callback_data="admin:guides"),
            C.inline("🟢 وضعیت فروش", callback_data="plus:mode", style_name="success"),
        ),
        (
            C.inline("🚫 لیست سیاه", callback_data="plus:blacklist", style_name="danger"),
            C.inline("🔐 احراز و عضویت", callback_data="admin:security"),
        ),
        (
            C.inline("👑 مدیران", callback_data="admin:admins"),
            C.inline("🔔 اعلان سرویس", callback_data="admin:notifications"),
        ),
        (
            C.inline("🖥 وضعیت سرور", callback_data="admin:server_status"),
            C.inline("💾 بکاپ", callback_data="admin:ops"),
        ),
        (
            C.inline("🛟 Snapshot پنل", callback_data="plus:snapshot", style_name="danger"),
            C.inline("🧾 Audit Log", callback_data="plus:audit"),
        ),
        (
            C.inline("🏷 برند و منوی مشتری", callback_data="custom:panel", style_name="primary"),
            C.inline("☁️ سرور مجازی ساعتی", callback_data="custom:hosting", style_name="success"),
        ),
        (
            C.inline("🌐 پنل و دامنه (.env)", callback_data="admin:xui_config", style_name="primary"),
            C.inline("💳 حساب واریز", callback_data="admin:bank_config"),
        ),
        (
            C.inline("🎨 ظاهر و دکمه‌ها", callback_data="plus:ui", style_name="primary", emoji_key="admin"),
            C.inline("📝 متن‌ها و FAQ", callback_data="admin:content"),
        ),
        (
            C.inline("👤 غیرفعال‌کردن کاربر", callback_data="admin:delete_user", style_name="danger"),
            C.inline("🔌 حذف از پنل", callback_data="admin:delete_sub", style_name="danger"),
        ),
        (
            C.inline("↩️ بروزرسانی منو", callback_data="plus:home"),
        ),
    ]
    for row in rows:
        m.row(*row)
    return m


def admin_home():
    c = C.db()
    users = c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    pending = c.execute("SELECT COUNT(*) FROM transactions WHERE status IN ('PENDING','ISSUE')").fetchone()[0]
    blocks = c.execute("SELECT COUNT(*) FROM user_blocks WHERE active=1").fetchone()[0]
    fb = c.execute("SELECT COUNT(*),COALESCE(AVG(rating),0) FROM customer_feedback").fetchone()
    c.close()
    mt = {"NORMAL": "🟢 عادی", "SALES_PAUSED": "🟠 فروش متوقف", "MAINTENANCE": "🔴 تعمیرات"}[C.mode()]
    return "\n".join(
        [
            f"🛠 <b>{escape(C.brand_name())} Control Center</b>",
            "━━━━━━━━━━━━━━━━",
            f"⚙️ حالت سیستم: <b>{mt}</b>",
            f"🎁 تست رایگان: <b>{'🟢 فعال' if C.CORE.trial_enabled() else '🔴 غیرفعال'}</b>",
            f"👥 کاربران: <b>{int(users):,}</b>",
            f"⏳ نیازمند بررسی: <b>{int(pending)}</b>",
            f"🚫 مسدود: <b>{int(blocks)}</b>",
            f"⭐ رضایت: <b>{float(fb[1]):.1f}/5 ({int(fb[0])})</b>",
            "━━━━━━━━━━━━━━━━",
            "یکی از بخش‌های زیر را انتخاب کنید.",
        ]
    )


def categories_markup():
    backfill_categories()
    c = C.db()
    rows = c.execute(
        "SELECT c.*,COUNT(p.id) n FROM plan_categories c "
        "LEFT JOIN plans p ON p.category_id=c.id AND p.active=1 "
        "WHERE c.active=1 GROUP BY c.id HAVING n>0 ORDER BY c.sort_order,c.id"
    ).fetchall()
    c.close()
    m = C.CORE.types.InlineKeyboardMarkup(row_width=1)
    for r in rows:
        m.add(
            C.inline(
                f"🗂 {r['name']}  •  {r['n']} پلان",
                callback_data=f"plus:shopcat:{r['id']}",
                style_name="primary",
            )
        )
    return m, rows


def send_category(chat_id, uid, cid):
    backfill_categories()
    c = C.db()
    cat = c.execute("SELECT name FROM plan_categories WHERE id=? AND active=1", (int(cid),)).fetchone()
    plans = c.execute(
        "SELECT * FROM plans WHERE active=1 AND category_id=? ORDER BY sort_order,id", (int(cid),)
    ).fetchall()
    bal = c.execute("SELECT COALESCE(balance,0) FROM users WHERE id=?", (int(uid),)).fetchone()
    c.close()
    if not cat or not plans:
        C.BOT.send_message(chat_id, "⛔️ در این دسته پلان فعالی نیست.", reply_markup=main_menu())
        return
    balance = int(bal[0] or 0) if bal else 0
    out = [f"🗂 <b>{escape(str(cat['name']))}</b>", "━━━━━━━━━━━━━━━━"]
    m = C.CORE.types.InlineKeyboardMarkup(row_width=1)
    prices = C.CORE.festival_prices(uid, plans)
    for p in plans:
        offer = prices.get(p["id"])
        price = offer[0] if offer else int(p["price"])
        promotion = f"\n│ 🎉 {escape(offer[1])} · قیمت عادی {int(p['price']):,} تومان" if offer else ""
        vol = "نامحدود" if float(p["volume_gb"] or 0) <= 0 else f"{float(p['volume_gb']):g} GB"
        ip = "بدون محدودیت" if int(p["ip_limit"] or 0) <= 0 else f"{int(p['ip_limit'])} IP"
        out.append(
            f"\n📦 <b>{escape(str(p['name']))}</b>\n├ 💵 <b>{price:,}</b> تومان{promotion}"
            f"\n├ 📅 {int(p['days'])} روز\n├ 📊 {vol}\n└ 👥 {ip}"
        )
        m.add(
            C.inline(
                f"🛒 خرید {p['name'][:30]} • {price:,}",
                callback_data=f"buy:{p['id']}",
                style_name="success",
                emoji_key="buy",
            )
        )
        if balance >= price:
            m.add(
                C.inline(
                    f"👛 کیف پول • {p['name'][:28]}",
                    callback_data=festivals.wallet_callback(f"walletbuy:{p['id']}", offer),
                    style_name="primary",
                )
            )
    m.add(C.inline("↩️ دسته‌بندی‌ها", callback_data="plus:shop", style_name="primary"))
    out.append(f"\n━━━━━━━━━━━━━━━━\n👛 موجودی: <b>{balance:,} تومان</b>")
    C.BOT.send_message(chat_id, "\n".join(out), parse_mode="HTML", reply_markup=m)
