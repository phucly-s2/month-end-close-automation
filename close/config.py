"""Accounting policy parameters. Kept in one place so Accounting can review and change them without touching code.

The values below are ILLUSTRATIVE PLACEHOLDERS, not any company's actual policy. Replace them with your own."""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Policy:
    # Returns on web orders: reserve x% / y% of this month's / last month's revenue, z% / w% of COGS
    return_reserve_revenue: tuple = (0.03, 0.015)  # (x, y)
    return_reserve_cogs: tuple = (0.06, 0.025)     # (z, w)
    # Subscription boxes: receivable estimate uses trailing averages over N mature months
    trailing_months_ar: int = 4                    # N
    # Loyalty program: P points = one reward worth $V; balances bucketed in P-point brackets, capped at bracket K
    points_per_bracket: int = 100                  # P
    value_per_bracket: float = 5.00                # V
    max_bracket: int = 12                          # K
    # Test / internal accounts excluded from customer balances
    excluded_customers: tuple = field(default_factory=lambda: (999_999,))
    company_name: str = "Example Retail Co."
