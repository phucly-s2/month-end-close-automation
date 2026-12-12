import numpy as np
import pandas as pd
import pytest

from close.config import Policy
from close.data import generate
from close.schedules import (box_revenue_estimate, loyalty_liability, return_reserve, run_all,
                             store_credit_movements, styling_fee_deferral)

M = "2026-11-01"


@pytest.fixture(scope="module")
def data():
    return generate(M)


def test_return_reserve_applies_policy_rates():
    web = pd.DataFrame({"ship_date": pd.to_datetime(["2026-10-15", "2026-11-10"]), "revenue": [1000.0, 2000.0], "cogs": [300.0, 600.0]})
    p = Policy(return_reserve_revenue=(0.10, 0.05), return_reserve_cogs=(0.20, 0.10))
    rr = return_reserve({"web_orders": web}, M, p)
    assert rr.loc["Total", "revenue_reserve"] == pytest.approx(1000 * 0.05 + 2000 * 0.10)
    assert rr.loc["Total", "cogs_reserve"] == pytest.approx(300 * 0.10 + 600 * 0.20)


def test_styling_fee_deferral_only_counts_next_month_boxes():
    boxes = pd.DataFrame({"ownership_transfer_date": pd.to_datetime(["2026-11-20", "2026-12-03", "2026-12-10"]),
                          "styling_fee_charged_before_month_end": [20.0, 20.0, 0.0]})
    out = styling_fee_deferral({"box_orders": boxes}, M)
    assert out["styling_fee_deferred"].iloc[0] == 20.0 and out["boxes_transferring_next_month"].iloc[0] == 2


def test_box_receivable_is_zero_on_average_for_mature_months_and_positive_for_recent(data):
    b = box_revenue_estimate(data, M)
    assert abs(b["receivable_est"].iloc[:4].mean()) < 0.01 * b["net_charged"].iloc[:4].mean()
    assert b["receivable_est"].iloc[-1] > 0


def test_loyalty_liability_math():
    p = Policy(points_per_bracket=100, value_per_bracket=10.0, max_bracket=8)
    bal = pd.DataFrame({"month": pd.to_datetime(["2025-11-01", "2025-11-01", "2026-11-01", "2026-11-01"]),
                        "customer_id": [1, 2, 1, 2], "points_balance": [500.0, 1200.0, 500.0, 1200.0]})
    red = pd.DataFrame({"month": pd.to_datetime(["2026-03-01"]), "customer_id": [1], "points_redeemed": [200.0]})
    lt, rates = loyalty_liability({"loyalty_balances": bal, "loyalty_redemptions": red}, M, p)
    # customer 1: bracket 5, $50 balance, redeemed $20 -> 40%; customer 2: capped at bracket 8, nothing redeemed
    assert rates.loc[5, "redemption_rate_t12m"] == pytest.approx(0.40)
    assert rates.loc[8, "redemption_rate_t12m"] == 0
    assert lt.loc["Total", "liability"] == pytest.approx(50 * 0.40)


def test_excluded_accounts_and_full_run(data):
    sc = store_credit_movements(data, M)
    assert sc.loc["net change in balance", "amount"] == pytest.approx(sc["amount"].iloc[:3].sum())
    s = run_all(data, M)
    assert not np.isinf(s["loyalty"].to_numpy(dtype=float)).any()
