# SQL marketing attribution dashboard

A $6,220.01 deal has three touches. Which channel gets the extra cent? Select **Linear**, a 30-day window and **Email**. Deal D02 splits into $2,073.34, $2,073.34 and $2,073.33.

**[Download the project](https://github.com/Zamora0427/sql-marketing-attribution/archive/refs/heads/main.zip)** · Extract the ZIP and open `index.html` in a modern browser. No sign-in, server or API keys.

![Attribution dashboard comparing channels and reconciling the three touches of deal D02](preview.jpg)

## Explore the numbers

- Compare **First** and **Last** to see how credit moves between channels while total revenue stays at $65,555.01 for 13 fictional wins.
- Shorten the window to **7 days**. Deals with no qualifying touch remain under **Untracked**.
- Inspect **Display** and **Organic**. One has cost without revenue. The other has no recorded spend, so its return ratio is undefined.

```mermaid
flowchart LR
  E[Touches] --> P[Eligible paths]
  D[Won deals] --> P
  P --> C[Credit in cents]
  C --> A[Aggregate by campaign]
  S[Campaign spend] --> A
  A --> R[Nine reconciled views]
  R --> H[Offline dashboard]
```

## Run the SQL

The browser opens the committed [report snapshot](results.js). To recompute it, use Python 3.11+ with SQLite 3.37+ and the standard library.

```sh
python report.py
python -m unittest -v
```

[report.py](report.py) seeds an in-memory database using [schema.sql](schema.sql). Change a fictional journey there and rerun the report to explore another case.

1. [credit.sql](credit.sql) joins events by person within the inclusive UTC window. A stable event ID breaks timestamp ties. Every won deal retains at least one row. The linear model divides integer cents and allocates remainders in time order.
2. [summary.sql](summary.sql) joins spend **after** aggregation. A campaign's cost appears once even if a deal had several touches. Credited deal counts overlap across channels. Only the distinct won-deal count is additive at the report level.
3. [Eight tests](test_report.py) cover every model and window, event duplication, cent conservation per deal, missing touches, zero spend, date boundaries and snapshot freshness.

This exercise assumes one conversion per person and a fixed spend cohort. Attribution assigns credit under a rule. It cannot establish the incremental lift caused by a campaign.

## Project notes

Inspired by real-world marketing attribution and reporting challenges, including missing touchpoints, overlapping campaign credit and reconciling revenue. All records and outcomes are illustrative. No customer data, employer code or production configuration is included.

[Anthony Zamora’s portfolio](https://agency.zamoramarketing.com/marketing-portfolio?view=lab#utm) · [GitHub profile](https://github.com/Zamora0427)
