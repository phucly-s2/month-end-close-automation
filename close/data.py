"""Synthetic source tables shaped like a retailer's data warehouse. No company data is used.

Tables (one DataFrame each):
- web_orders: one row per shipped web order (members and pay-as-you-go), revenue and COGS
- box_orders: one row per subscription box, with charges by type and the ownership-transfer date
- addon_orders: subscription members' non-box purchases
- store_credit: store-credit ledger (credits issued by auto-charge or refunds, credits used)
- loyalty_ledger: loyalty points balance history per customer
- gift_cards: e-gift card sales
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import Policy


def _months(close_month: str, back: int) -> pd.DatetimeIndex:
    end = pd.Timestamp(close_month)
    return pd.date_range(end - pd.DateOffset(months=back), end, freq="MS")


def generate(close_month: str = "2026-11-01", seed: int = 4, policy: Policy = Policy()) -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    months = _months(close_month, 24)
    season = {1: 0.9, 2: 1.15, 3: 0.95, 4: 0.95, 5: 1.0, 6: 0.9, 7: 0.85, 8: 0.9, 9: 0.95, 10: 1.0, 11: 1.35, 12: 1.4}

    web = []
    for m in months:
        n = int(rng.normal(9000, 600) * season[m.month])
        days = rng.integers(0, m.days_in_month, n)
        rev = rng.gamma(4, 18, n).round(2)
        web.append(pd.DataFrame({"order_id": rng.integers(1e8, 9e8, n), "ship_date": m + pd.to_timedelta(days, "D"),
                                 "channel": rng.choice(["member", "pay_as_you_go"], n, p=[0.7, 0.3]),
                                 "revenue": rev, "cogs": (rev * rng.uniform(0.25, 0.35, n)).round(2)}))
    web = pd.concat(web, ignore_index=True)

    boxes = []
    box_months = months.append(pd.DatetimeIndex([months[-1] + pd.DateOffset(months=1)]))   # + boxes transferring next month
    for i, m in enumerate(box_months):
        n = int(rng.normal(2500, 200))
        items = rng.choice([6, 7, 8], n, p=[0.2, 0.6, 0.2])
        keep = np.clip(rng.normal(0.38 - 0.002 * max(0, i - 18), 0.1, n), 0, 1)   # recent months: charges not complete yet
        kr = (items * 42 * keep).round(2)
        fee = np.full(n, 20.0)
        later = 1 - min(1.0, max(len(months) - 1 - i, 0) / 3)   # the last ~3 months still have charges to come
        subsequent = (kr * rng.uniform(0.05, 0.12, n) * (1 - later)).round(2)
        boxes.append(pd.DataFrame({
            "box_id": rng.integers(1e8, 9e8, n), "ownership_transfer_date": m + pd.to_timedelta(rng.integers(0, m.days_in_month, n), "D"),
            "items_in_box": items, "styling_fee_charged": fee, "keep_charge": kr,
            "subsequent_charges": subsequent, "cogs": (kr * 0.28 + items * 1.2).round(2),
            "styling_fee_charged_before_month_end": np.where(rng.random(n) < 0.35, fee, 0.0)}))
    boxes = pd.concat(boxes, ignore_index=True)
    boxes["net_amount_charged"] = boxes[["styling_fee_charged", "keep_charge", "subsequent_charges"]].sum(axis=1)

    addons = pd.DataFrame({"ship_date": web["ship_date"].sample(6000, random_state=1).values,
                           "revenue": rng.gamma(3, 15, 6000).round(2)})
    addons["cogs"] = (addons["revenue"] * 0.3).round(2)

    sc = []
    for m in months:
        for source, mean, sign in [("auto_charge", 160_000, 1), ("refund", 60_000, 1), ("order", 180_000, -1)]:
            k = 400
            sc.append(pd.DataFrame({"created_date": m + pd.to_timedelta(rng.integers(0, 28, k), "D"),
                                    "customer_id": rng.integers(1, 200_000, k), "source": source,
                                    "amount": sign * rng.gamma(4, mean / k / 4, k).round(2)}))
    store_credit = pd.concat(sc, ignore_index=True)

    # loyalty: month-end balance snapshots per customer, and points redeemed
    cust = 30_000
    bal = rng.gamma(1.4, 380, cust).round(-1)
    snaps, used = [], []
    for m in months:
        chunk = 5 * policy.points_per_bracket
        redeem = np.where(bal >= chunk, chunk * (rng.random(cust) < np.minimum(0.002 + bal / 150000, 0.05)), 0)
        earn = rng.poisson(0.12, cust) * policy.points_per_bracket
        bal = np.maximum(bal - redeem + earn, 0)
        used.append(pd.DataFrame({"month": m, "customer_id": np.arange(1, cust + 1), "points_redeemed": redeem}))
        snaps.append(pd.DataFrame({"month": m, "customer_id": np.arange(1, cust + 1), "points_balance": bal.copy()}))
    loyalty = pd.concat(snaps, ignore_index=True)
    redemptions = pd.concat(used, ignore_index=True)
    redemptions = redemptions[redemptions["points_redeemed"] > 0]

    gift = pd.DataFrame({"created_date": pd.to_datetime(rng.choice(web["ship_date"].values, 3000)),
                         "channel": rng.choice(["member", "pay_as_you_go", "subscription"], 3000, p=[0.5, 0.3, 0.2]),
                         "amount": rng.choice([25, 50, 75, 100], 3000, p=[0.3, 0.4, 0.15, 0.15]).astype(float)})
    return {"web_orders": web, "box_orders": boxes, "addon_orders": addons, "store_credit": store_credit,
            "loyalty_balances": loyalty, "loyalty_redemptions": redemptions, "gift_cards": gift}
