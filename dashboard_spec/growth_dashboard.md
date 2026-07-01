# Revenue Growth Dashboard Spec

## Audience

Growth leaders, revenue operations, product analytics, lifecycle marketing, and analytics engineering reviewers.

## Dashboard Purpose

Show where users drop from acquisition to paid conversion, which cohorts retain, which channels produce revenue, and which paid customers need churn-risk follow-up.

## KPI Tiles

| Tile | Calculation | Decision Supported |
| --- | --- | --- |
| Visitors | Distinct users at visit step | Acquisition volume |
| Visitor-To-Paid Rate | Paid customers / visitors | End-to-end funnel efficiency |
| Paid Customers | Distinct users at paid step | Monetization progress |
| Total Revenue | Sum of revenue events | Revenue contribution |
| Churn-Risk Customers | Paid users inactive for more than 45 days | Lifecycle intervention |
| High-Value Customers | Users with lifetime revenue >= 1000 | Expansion and retention priority |

## Views

- Funnel conversion by acquisition channel and account segment.
- Cohort retention heatmap by signup month and months since signup.
- Revenue retention by signup cohort.
- Customer segmentation table with lifetime revenue and lifecycle status.
- Churn-risk list with last active date, channel, segment, and revenue.

## Filters

- Acquisition channel
- Account segment
- Signup cohort month
- Lifecycle status
- Revenue segment

## Validation Criteria

- `event_id` is unique.
- Funnel steps are restricted to `visit`, `signup`, `activation`, `trial`, and `paid`.
- Revenue is non-negative and only appears on revenue-bearing events.
- Funnel dates do not move backward for each user.
- Retention uses explicit active event definitions.

## Stakeholder Notes

- Do not compare channel quality using visitors alone; inspect visitor-to-paid rate and revenue together.
- Logo retention and revenue retention should be shown side by side so expansion does not hide customer loss.
- Churn-risk thresholds should be tuned with business context before production use.
