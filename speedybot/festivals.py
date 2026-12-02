"""Scheduled discounts for new purchases and renewals."""

import time


AUDIENCES = {
    "ALL": "همهٔ کاربران",
    "FIRST": "خرید اول",
    "TRIAL": "کاربران تست بدون خرید",
}
SCOPES = {"NEW": "خرید جدید", "RENEWAL": "تمدید", "BOTH": "خرید و تمدید"}
CHECKOUT_TTL = 3600
COUNTED_ORDER = (
    "(status IN ('PENDING','PROCESSING','ISSUE','APPROVED') "
    "OR (status='AWAITING_RECEIPT' AND created_at>=?))"
)


def init_schema(conn):
    conn.execute(
        """CREATE TABLE IF NOT EXISTS festivals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            discount_type TEXT NOT NULL CHECK(discount_type IN ('PERCENT','FIXED')),
            value INTEGER NOT NULL CHECK(value>0),
            audience TEXT NOT NULL CHECK(audience IN ('ALL','FIRST','TRIAL')),
            scope TEXT NOT NULL CHECK(scope IN ('NEW','RENEWAL','BOTH')),
            starts_at INTEGER NOT NULL,
            ends_at INTEGER NOT NULL CHECK(ends_at>starts_at),
            max_uses INTEGER NOT NULL CHECK(max_uses>=0),
            per_user_limit INTEGER NOT NULL CHECK(per_user_limit>=0),
            enabled INTEGER NOT NULL DEFAULT 1
        )"""
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS transactions_festival_user ON transactions(festival_id,user_id) "
        "WHERE festival_id IS NOT NULL"
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS transactions_user_kind_status ON transactions(user_id,kind,status)"
    )


def eligible_offers(conn, user_id, kind, now=None):
    """Find campaigns available to this buyer at the time of the quote or sale."""
    if kind not in ("NEW", "RENEWAL"):
        return []
    now = int(time.time()) if now is None else now
    cutoff = now - CHECKOUT_TTL
    return conn.execute(
        f"""SELECT f.* FROM festivals f
            WHERE f.enabled=1 AND f.starts_at<=? AND f.ends_at>?
              AND f.scope IN (?, 'BOTH')
              AND (f.audience='ALL' OR (
                   ?='NEW' AND NOT EXISTS (
                       SELECT 1 FROM transactions
                       WHERE user_id=? AND kind='NEW' AND {COUNTED_ORDER}
                   )
                   AND (f.audience='FIRST' OR EXISTS (
                       SELECT 1 FROM trial_services WHERE user_id=? AND status IN ('ACTIVE','EXPIRED')
                   ))
              ))
              AND (f.max_uses=0 OR f.max_uses>(
                   SELECT COUNT(*) FROM transactions WHERE festival_id=f.id AND {COUNTED_ORDER}
              ))
              AND (f.per_user_limit=0 OR f.per_user_limit>(
                   SELECT COUNT(*) FROM transactions WHERE festival_id=f.id AND user_id=? AND {COUNTED_ORDER}
              ))
            ORDER BY f.id""",
        (now, now, kind, kind, user_id, cutoff, user_id, cutoff, user_id, cutoff),
    ).fetchall()


def best_offer(offers, price):
    if price <= 1:
        return 0, None
    best_amount, best = 0, None
    for row in offers:
        value = row["value"]
        amount = (price * value + 50) // 100 if row["discount_type"] == "PERCENT" else value
        amount = min(amount, price - 1)
        if amount > best_amount:
            best_amount, best = amount, row
    return best_amount, best


def wallet_callback(data, quote):
    return f"{data}:{quote[0]}" if quote else data
