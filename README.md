# SQL marketing attribution dashboard

Paid search brought in more customers than field events. Which campaign brought in more revenue? Compare the original source of each sale with the marketing touches that get credit. All figures come from one fictional cohort.

![AZ · Business Automation Playbooks · SQL Marketing Attribution](banner.svg)

**[Download Interactive Demo](https://github.com/Zamora0427/sql-marketing-attribution/raw/refs/heads/main/demo.zip)** · Unzip and open `sql-marketing-attribution.html`. Choose **Quick tour** to jump to each control. The sample runs locally with fictional data.

**[Download the toolkit](https://github.com/Zamora0427/sql-marketing-attribution/archive/refs/heads/main.zip)** · Extract the ZIP and open `index.html` in a modern browser. No sign-in, server or API keys.

![Acquisition dashboard highlighting the funnel and the campaign cost comparison](acquire.jpg)

## Reusable solution: trustworthy campaign reporting

**When to use it:** CRM revenue, lead counts and campaign spend disagree across reports. Multiple marketing touches inflate sales, source names do not match, or a failed refresh publishes incomplete figures.

**What to adapt:** Reuse [schema.sql](schema.sql), [credit.sql](credit.sql), [summary.sql](summary.sql), [acquisition.sql](acquisition.sql), [checks.sql](checks.sql) and [report.py](report.py) as a starting point. Replace fictional fixtures with approved, access-controlled sources. The existing engine runs locally against one simplified cohort, not a live data warehouse.

### Implementation worksheet

| Input | Example starting point |
| --- | --- |
| Source systems | CRM deal and contact exports; ad-platform spend export; campaign touch log |
| Join keys | Stable person, deal, event and campaign IDs; documented crosswalk |
| Reporting grain | One lead per person, one outcome per deal, one spend row per campaign/cohort |
| Reporting rules | Original lead source, first/last/linear credit, attribution window, currency and time zone |
| Output | Funnel, counts, revenue, cost per acquired customer, spend, untracked touches and refresh health |
| Quality gates | Unique keys, valid timestamps, complete inputs, no doubled spend/revenue, stable prior snapshot |

### Implementation steps

1. Confirm the business definitions for lead, qualified lead, opportunity, won deal, acquisition cost and revenue. Document the source of truth, date windows and whether costs include labor and overhead.
2. Map authorized exports to the four normalized tables. Validate identities, data grain, currency conversion and repeat-conversion rules; retain unmatched records for review instead of silently dropping them.
3. Compute the original-source funnel separately from attribution credit. Reconcile won-deal revenue under each model, aggregate before joining spend, and label zero/unknown spend accurately.
4. Add data-quality checks and a staged refresh. Reconcile against the CRM and ad-platform totals before promoting a report; preserve the last valid report on a failed batch.
5. Run the sample tests, then add cases reflecting the actual business. Validate a sanitized historical cohort and measure discrepancies before proposing a controlled rollout.

### Copy-and-paste implementation prompt

Paste this standalone sample prompt into your preferred coding assistant with the code downloaded. Replace bracketed placeholders. The example itself needs no AI connection.

```text
Help me build a reliable marketing attribution and revenue reporting
system for [business]. The inputs are [CRM or warehouse],
[ad platforms], and [approved export or event sources].
Our reports disagree on leads, conversions, revenue and acquisition cost.

Use this repository's SQLite schema, SQL models, validation checks
and Python reporting pipeline as a reference. Start in planning mode.
Inspect the available schema and redacted sample data. Confirm actual
lead/deal/event/campaign keys, reporting grain, currency, time zone,
event eligibility, attribution window and repeat-conversion policy.
Do not assume fictional fixture rules fit our data.

Return a source-to-target mapping, data dictionary, SQL for the
original-source funnel and first/last/linear attribution, cost and
revenue reconciliation, missing-source reporting and a refresh strategy.
Prevent join multiplication; preserve untracked revenue and unknown
cost; distinguish the blended acquisition cost from full CAC.
Do not describe attribution credit as causal lift.

Build against a read-only or isolated test dataset, using
[SQL dialect and approved deployment stack]. Add reproducible tests
for duplicate joins, missing touches, multiple deals, zero or unknown
spend, currency/date boundaries, totals and failed refresh recovery.
Compare against approved CRM and ad-platform totals and document every
difference. Show setup, monitoring and rollback instructions.
Do not alter live data, dashboards, jobs or credentials until I
approve the validated implementation.
```

### Acceptance checklist

- Each actual won deal contributes revenue once overall; credit under each model reconciles to the same total.
- Spend appears once per defined campaign/cohort. Missing cost or no wins is labeled rather than presented as a misleading ratio.
- Untracked revenue and unresolved identity mappings are visible.
- Failed validation preserves the last known-good snapshot; a corrected run recovers.
- Stakeholders approve the data definitions and reconcile a real authorized sample before release.

## Rebuild with your own fictional cohort

Open `index.html` for the **Bundled snapshot**. To try different numbers, edit copies of [sample-costs.csv](sample-costs.csv) and [sample-leads.csv](sample-leads.csv). Use fictional values only. No personal fields or live exports. Run from the project folder with Python 3.11+ and SQLite 3.37+.

```sh
python report.py --csv sample-costs.csv sample-leads.csv
```

Open **rebuilt.html** in the same folder and refresh it after edits. **Rebuilt from CSV** identifies the last successful local build. It uses the same SQL queries, checks, nine views and simulated recovery as the bundled report. The file replaces the previous CSV report only after validation and reconciliation. The original snapshot stays separate. Neither page monitors files or runs a scheduler.

**Try it.** The supplied files produce 8 leads, 3 wins and $8,200.01. Change S001 revenue from `280000` to `300000` and rebuild. The total rises to $8,400.01. Repeat a lead code to see the build stop. Reopen the last good report, correct the code and rerun. Add `--simulate` to test recovery without writing a file.

| CSV column | Accepted sample values |
| --- | --- |
| campaign, spend_cents | One row per campaign in the supplied cost file. Keep all six names, including zero-spend channels. |
| lead, source | Unique code S001–S999. Source is a listed campaign or blank for Untracked. |
| stage, revenue_cents | `new`, `qualified`, `lost` or `won`. Only wins have positive revenue. All other rows use zero. |
| touches | Up to 12 campaign and age pairs separated by a vertical bar, e.g. `Paid search@20\|Email@1`. Ages are whole days from 0 to 99 before June 30, 2025 at noon UTC. Input order breaks ties. Blank means no known touch. |

Keep the exact UTF-8 headers. Use integer cents from 0 to 999999999 without currency symbols or leading zeros. Each file is limited to 250,000 bytes. Include at least one closed deal and one touch somewhere in the cohort. Every deal uses the same fictional close time. The walkthrough below uses the bundled example.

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

## Example scope

Inspired by real-world marketing attribution and reporting challenges, including missing touchpoints, overlapping campaign credit and reconciling revenue. All records and outcomes are illustrative. No customer data, employer code or production configuration is included.

[Anthony Zamora’s portfolio](https://agency.zamoramarketing.com/marketing-portfolio?view=lab#utm) · [GitHub profile](https://github.com/Zamora0427)

## Check the download

In the full project folder, run `python -m unittest -v test_demo` with Python 3.10 or newer. It compares the single-file demo with the source and checks the tour links. After editing the included files, run `python test_demo.py --build` to refresh the ZIP. No dependencies or network connection are needed.

## Related playbooks

- [Inspect a missing delivery receipt upstream](https://github.com/Zamora0427/crm-integration-lab) · CRM Integration Lab
- [Compare account fit with evidence quality](https://github.com/Zamora0427/ai-sales-intelligence-engine) · AI Sales Intelligence
