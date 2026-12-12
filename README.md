# Month-end close automation

Automates the recurring month-end close schedules of a direct-to-consumer apparel retailer (e-commerce + subscription boxes + loyalty program) and writes them to **one review-ready Excel workbook** with a journal-entry summary.

> All data in this repository is **synthetic** (`close/data.py`). The SQL in `sql/` shows the warehouse queries with placeholder project/dataset names. No company data, names or credentials are included.

## What it produces

`python run_close.py --month 2026-11` → `output/close_2026-11.xlsx`

| Sheet | Schedule | Method |
|---|---|---|
| Summary | Journal entries | Dr/Cr lines and amounts for the accountant to book |
| Return reserve | Refund liability & returns asset | Shipped revenue × x% (this month) / y% (last month); COGS × z% / w% |
| Styling fee deferral | Deferred revenue | Styling fees charged before month-end for boxes whose ownership transfers next month |
| Box revenue estimate | Subscription-box receivable | Average of two estimation methods vs. the trailing N-month mature average |
| Store credit | Liability roll-forward | Issued / used store credit by reason (auto-charge, refund, order) |
| Loyalty liability | Deferred revenue – loyalty | Points balance in P-point brackets (capped at K), $V per bracket, × trailing-12-month redemption rate per bracket |
| Revenue & COGS 13M | Analytical review | 13 months of revenue/COGS by stream |
| E-gift cards | Gift-card liability | E-gift card sales of the month |

All policy assumptions (x, y, z, w, N, P, V, K) live in `close/config.py` (`Policy` dataclass), so a policy change is a one-line edit, not a notebook hunt. **The values in the repository are illustrative placeholders, not any company's actual policy.**

## Workflow

```mermaid
flowchart LR
    A[("Data warehouse<br/>orders, boxes, store credit,<br/>loyalty, gift cards")] -->|"sql/*.sql, close month"| B["Python schedules<br/>close/schedules.py"]
    P["Policy assumptions<br/>close/config.py"] --> B
    B --> C{"Checks<br/>pytest + CI"}
    C --> D["Excel workbook<br/>one sheet per schedule"]
    D --> E["Journal-entry summary<br/>Dr / Cr per entry"]
    E --> F["Accountant review<br/>and booking"]
```

In production the loaders run the SQL against the warehouse; here `close/data.py` generates tables with the same shape.

## What it produces (synthetic data)

![Month-end entries](docs/close_entries.png)

The subscription-box receivable comes from months whose boxes are still being charged. Older months settle close to zero, which validates the method:

![Box receivable](docs/box_receivable.png)

The loyalty liability is concentrated in the capped top bracket, so the redemption-rate assumption for that bracket matters most:

![Loyalty liability](docs/loyalty_liability.png)

Regenerate the charts with `python make_charts.py`.

## Improvements over the original notebook

- **Parameterised close month** instead of `CURRENT_DATE` – any past month can be re-run and audited.
- **One workbook** with a summary sheet instead of many separate exports.
- Numbers stay **numeric** with Excel formats (not formatted strings), so reviewers can sum and pivot.
- Removed deprecated `DataFrame.append`; fixed a missing-key error when a month had no styling fees.
- Excluded test/internal accounts moved to config.
- **No credentials in code** – authentication via environment / application-default credentials.
- Unit tests on every accounting rule + CI on each push.

## Run

```bash
pip install -r requirements.txt
python run_close.py --month 2026-11
pytest -q
```

## Structure

```
close/
  config.py      # policy rates and parameters
  data.py        # synthetic source tables
  schedules.py   # one function per close schedule
  workbook.py    # Excel output + journal-entry summary
sql/             # warehouse queries (placeholders)
tests/           # accounting-rule tests
run_close.py     # CLI entry point
```

## Tech

Python · pandas · NumPy · XlsxWriter · Matplotlib · SQL (BigQuery) · pytest · GitHub Actions
