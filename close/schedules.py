"""Month-end schedules. Each function takes source tables and the month being closed, and returns a DataFrame.

All amounts are numbers (formatting happens in the Excel writer), so schedules can be tested and reconciled.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .config import Policy


def _m(ts) -> pd.Series:
    return pd.to_datetime(ts).dt.to_period("M").dt.to_timestamp()


def _window(close_month: str, months: int) -> pd.DatetimeIndex:
    end = pd.Timestamp(close_month)
    return pd.date_range(end - pd.DateOffset(months=months - 1), end, freq="MS")


# 1 ---------------------------------------------------------------------------------------------------------------
def revenue_cogs_summary(d: dict, close_month: str, months: int = 13) -> pd.DataFrame:
    """Revenue and COGS by stream for the last 13 months (rows: line items, columns: months)."""
    win = _window(close_month, months)
    web = d["web_orders"].assign(month=_m(d["web_orders"]["ship_date"]))
    add = d["addon_orders"].assign(month=_m(d["addon_orders"]["ship_date"]))
    box = d["box_orders"].assign(month=_m(d["box_orders"]["ownership_transfer_date"]))
    lines = {
        "Web orders – revenue": web.groupby("month")["revenue"].sum(),
        "Web orders – COGS": web.groupby("month")["cogs"].sum(),
        "Subscription add-ons – revenue": add.groupby("month")["revenue"].sum(),
        "Subscription add-ons – COGS": add.groupby("month")["cogs"].sum(),
        "Subscription boxes – revenue (net charged)": box.groupby("month")["net_amount_charged"].sum(),
        "Subscription boxes – COGS": box.groupby("month")["cogs"].sum(),
    }
    out = pd.DataFrame(lines).reindex(win).fillna(0).T
    out.columns = [c.strftime("%Y-%m") for c in out.columns]
    return out


# 2 ---------------------------------------------------------------------------------------------------------------
def return_reserve(d: dict, close_month: str, policy: Policy = Policy()) -> pd.DataFrame:
    """Accrual for web orders that may still be returned: a % of this month's and last month's revenue and COGS."""
    cur = pd.Timestamp(close_month)
    prev = cur - pd.DateOffset(months=1)
    web = d["web_orders"].assign(month=_m(d["web_orders"]["ship_date"]))
    g = web[web["month"].isin([prev, cur])].groupby("month")[["revenue", "cogs"]].sum()
    rate_rev = {cur: policy.return_reserve_revenue[0], prev: policy.return_reserve_revenue[1]}
    rate_cogs = {cur: policy.return_reserve_cogs[0], prev: policy.return_reserve_cogs[1]}
    out = pd.DataFrame({
        "revenue": g["revenue"], "revenue_rate": [rate_rev[m] for m in g.index],
        "cogs": g["cogs"], "cogs_rate": [rate_cogs[m] for m in g.index]})
    out["revenue_reserve"] = out["revenue"] * out["revenue_rate"]
    out["cogs_reserve"] = out["cogs"] * out["cogs_rate"]
    out.index = [m.strftime("%Y-%m") for m in out.index]
    out.loc["Total"] = [out["revenue"].sum(), np.nan, out["cogs"].sum(), np.nan, out["revenue_reserve"].sum(), out["cogs_reserve"].sum()]
    return out


# 3 ---------------------------------------------------------------------------------------------------------------
def styling_fee_deferral(d: dict, close_month: str) -> pd.DataFrame:
    """Styling fees charged by month-end for boxes whose ownership transfers next month are deferred (not yet revenue)."""
    nxt = pd.Timestamp(close_month) + pd.DateOffset(months=1)
    box = d["box_orders"].assign(month=_m(d["box_orders"]["ownership_transfer_date"]))
    b = box[box["month"] == nxt]
    charged = b["styling_fee_charged_before_month_end"] > 0
    return pd.DataFrame({"boxes_transferring_next_month": [len(b)], "boxes_with_fee_already_charged": [int(charged.sum())],
                         "styling_fee_deferred": [b["styling_fee_charged_before_month_end"].sum()]},
                        index=[nxt.strftime("%Y-%m")])


# 4 ---------------------------------------------------------------------------------------------------------------
def box_revenue_estimate(d: dict, close_month: str, policy: Policy = Policy(), months: int = 10) -> pd.DataFrame:
    """Subscription-box revenue = amount charged so far + estimated receivable (charges still to come).

    Receivable, average of two methods vs. the trailing average of mature months:
      M1 = items sent x (avg charge per item - this month's charge per item)
      M2 = initial charges x (avg follow-up-charge % - this month's follow-up-charge %)
    """
    win = _window(close_month, months)
    box = d["box_orders"].assign(month=_m(d["box_orders"]["ownership_transfer_date"]))
    g = box[box["month"].isin(win)].groupby("month").agg(
        items=("items_in_box", "sum"), net_charged=("net_amount_charged", "sum"), keep_charge=("keep_charge", "sum"),
        styling_fee=("styling_fee_charged", "sum"), subsequent=("subsequent_charges", "sum"), box_cogs=("cogs", "sum"))
    g["charge_per_item"] = g["net_charged"] / g["items"]
    g["subsequent_pct"] = g["subsequent"] / (g["keep_charge"] + g["styling_fee"])
    mature = g.iloc[: policy.trailing_months_ar]              # oldest months: charging is complete
    g["receivable_m1"] = g["items"] * (mature["charge_per_item"].mean() - g["charge_per_item"])
    g["receivable_m2"] = (g["keep_charge"] + g["styling_fee"]) * (mature["subsequent_pct"].mean() - g["subsequent_pct"])
    g["receivable_est"] = g[["receivable_m1", "receivable_m2"]].mean(axis=1)
    add = d["addon_orders"].assign(month=_m(d["addon_orders"]["ship_date"])).groupby("month")[["revenue", "cogs"]].sum()
    g = g.join(add.rename(columns={"revenue": "addon_revenue", "cogs": "addon_cogs"}))
    g["revenue_est"] = g["net_charged"] + g["receivable_est"] + g["addon_revenue"]
    g["cogs_est"] = g["box_cogs"] + g["addon_cogs"]
    g.index = [m.strftime("%Y-%m") for m in g.index]
    return g[["items", "net_charged", "charge_per_item", "subsequent_pct", "receivable_m1", "receivable_m2",
              "receivable_est", "addon_revenue", "revenue_est", "cogs_est"]]


# 5 ---------------------------------------------------------------------------------------------------------------
def store_credit_movements(d: dict, close_month: str, policy: Policy = Policy()) -> pd.DataFrame:
    """Store credit issued (auto-charge, refunds) and used in the month, excluding test accounts."""
    sc = d["store_credit"]
    sc = sc[~sc["customer_id"].isin(policy.excluded_customers)]
    sc = sc[_m(sc["created_date"]) == pd.Timestamp(close_month)]
    out = sc.groupby("source")["amount"].sum().reindex(["auto_charge", "refund", "order"]).fillna(0)
    out = out.rename({"auto_charge": "issued – member auto-charge", "refund": "issued – refunds", "order": "used on orders"})
    out.loc["net change in balance"] = out.sum()
    return out.to_frame("amount")


# 6 ---------------------------------------------------------------------------------------------------------------
def loyalty_liability(d: dict, close_month: str, policy: Policy = Policy()) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Loyalty liability = point balances ($ equivalent) x trailing-12-month redemption rate, by balance bracket.

    Redemption rate per bracket = $ of points redeemed in the last 12 months / $ of balances 12 months ago.
    Returns (liability table, redemption-rate table).
    """
    cur = pd.Timestamp(close_month)
    ly = cur - pd.DateOffset(months=12)
    bal = d["loyalty_balances"]
    bal = bal[~bal["customer_id"].isin(policy.excluded_customers)]

    def bracket(points):
        return np.minimum(np.floor(points / policy.points_per_bracket), policy.max_bracket).astype(int)

    def dollars(points):
        return np.floor(points / policy.points_per_bracket) * policy.value_per_bracket

    last_year = bal[bal["month"] == ly].set_index("customer_id")["points_balance"]
    red = d["loyalty_redemptions"]
    red = red[(red["month"] > ly) & (red["month"] <= cur)].groupby("customer_id")["points_redeemed"].sum()
    rr = pd.DataFrame({"balance_ly": dollars(last_year), "bracket": bracket(last_year)})
    rr["redeemed_t12m"] = dollars(red.reindex(rr.index, fill_value=0))
    rates = rr.groupby("bracket")[["balance_ly", "redeemed_t12m"]].sum()
    rates.loc["Total"] = rates.sum()
    rates["redemption_rate_t12m"] = rates["redeemed_t12m"] / rates["balance_ly"].replace(0, np.nan)

    now = bal[bal["month"] == cur]
    lt = pd.DataFrame({"bracket": bracket(now["points_balance"]), "balance": dollars(now["points_balance"])}).groupby("bracket").sum()
    lt["redemption_rate_t12m"] = rates["redemption_rate_t12m"]
    lt["liability"] = lt["balance"] * lt["redemption_rate_t12m"].fillna(0)
    lt.loc["Total"] = [lt["balance"].sum(), lt["liability"].sum() / lt["balance"].sum(), lt["liability"].sum()]
    return lt, rates


# 7 ---------------------------------------------------------------------------------------------------------------
def gift_card_sales(d: dict, close_month: str, months: int = 13) -> pd.DataFrame:
    g = d["gift_cards"].assign(month=_m(d["gift_cards"]["created_date"]))
    out = g[g["month"].isin(_window(close_month, months))].pivot_table(index="month", columns="channel", values="amount", aggfunc="sum", fill_value=0)
    out["total"] = out.sum(axis=1)
    out.index = [m.strftime("%Y-%m") for m in out.index]
    return out


def run_all(d: dict, close_month: str, policy: Policy = Policy()) -> dict[str, pd.DataFrame]:
    loyalty, rates = loyalty_liability(d, close_month, policy)
    return {
        "revenue_cogs": revenue_cogs_summary(d, close_month),
        "return_reserve": return_reserve(d, close_month, policy),
        "styling_fee": styling_fee_deferral(d, close_month),
        "box_revenue": box_revenue_estimate(d, close_month, policy),
        "store_credit": store_credit_movements(d, close_month, policy),
        "loyalty": loyalty, "loyalty_rates": rates,
        "gift_cards": gift_card_sales(d, close_month),
    }
