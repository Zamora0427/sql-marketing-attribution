# SQL marketing attribution dashboard

Paid search brought in more customers than field events. Which campaign brought in more revenue? Compare the original source of each sale with the marketing touches that get credit. All figures come from one fictional cohort.

**[Download the project](https://github.com/Zamora0427/sql-marketing-attribution/archive/refs/heads/main.zip)** · Extract the ZIP and open `index.html` in a modern browser. No sign-in, server or API keys.

![Acquisition dashboard highlighting the funnel and the campaign cost comparison](acquire.jpg)

## Follow 96 leads to 13 customers

In **Acquisition**, select **Paid search**. Four of 20 leads became customers, bringing in $17,290. **Field events** won three customers worth $21,720.01. Each win belongs to one original source, even when several campaigns touched the same deal.

Across all sources, 96 leads produced 48 qualified leads, 26 opportunities and 13 wins. That gives a 13.5% conversion rate. The $19,900 campaign spend divided by 13 wins gives a blended acquisition cost of $1,530.77. This excludes labor and overhead. An unknown cost or zero wins gives a dash.

## Explore the numbers

A $6,220.01 deal has three touches. Which channel gets the extra cent? In **Attribution**, select **Linear**, a 30-day window and **Email**. Deal D02 splits into $2,073.34, $2,073.34 and $2,073.33.

- Compare **First** and **Last** to see how credit moves between channels while total revenue stays at $65,555.01 for 13 fictional wins.
- Shorten the window to **7 days**. Deals with no qualifying touch remain under **Untracked**.
- Inspect **Display** and **Organic**. One has cost without revenue. The other has no recorded spend, so its return ratio is undefined.

[View the original deal path screenshot](preview.jpg)

## Recover a failed refresh

Open **Pipeline** and choose **Simulate bad batch**. At 09:00 the lead behind D02 loses its qualification flag. The SQL check blocks the write and keeps the 08:00 report. Choose **Retry corrected batch** to see the 09:05 recovery.

![Pipeline replay highlighting the retained report and the failed qualification check](pipeline.jpg)

```mermaid
flowchart TD
  A[Fictional leads, deals, touches and costs] --> B{SQL checks pass?}
  B -->|Yes| C[Original source funnel]
  B -->|Yes| D[Nine attribution views]
  C --> E{Revenue and spend reconcile?}
  D --> E
  B -->|No| F[Keep previous report]
  E -->|No| F
  E -->|Yes| G[Replace snapshot atomically]
  G --> H[Offline dashboard]
```

## Run the SQL

The browser opens the committed [report snapshot](results.js). To recompute it, use Python 3.11+ with SQLite 3.37+ and the standard library.

```sh
python report.py
python report.py --simulate
python -m unittest -v
```

[report.py](report.py) seeds an in-memory database using [schema.sql](schema.sql). The first command rebuilds the snapshot. The second replays the three simulated runs in a temporary folder and verifies that the repaired report matches the original byte for byte. The browser displays saved results. No background scheduler or live connection runs.

1. [credit.sql](credit.sql) joins events by person within the inclusive UTC window. A stable event ID breaks timestamp ties. Every won deal retains at least one row. The linear model divides integer cents and allocates remainders in time order.
2. [summary.sql](summary.sql) joins spend **after** aggregation. A campaign's cost appears once even if a deal had several touches. Credited deal counts overlap across channels. Only the distinct won-deal count is additive at the report level.
3. [acquisition.sql](acquisition.sql) groups leads by recorded origin before joining spend. [checks.sql](checks.sql) checks for missing inputs, invalid names or dates, broken references, duplicate closes and deals without qualified leads.
4. [Automated tests](test_report.py) cover the funnel, attribution rules, cost calculations, failed writes, recovery and snapshot freshness.

This exercise assumes one conversion per person and a fixed spend cohort. Attribution assigns credit under a rule. It cannot establish the incremental lift caused by a campaign.

## Project notes

Inspired by real-world marketing attribution and reporting challenges, including missing touchpoints, overlapping campaign credit and reconciling revenue. All records and outcomes are illustrative. No customer data, employer code or production configuration is included.

[Anthony Zamora’s portfolio](https://agency.zamoramarketing.com/marketing-portfolio?view=lab#utm) · [GitHub profile](https://github.com/Zamora0427)
