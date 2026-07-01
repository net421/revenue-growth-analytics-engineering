# Growth KPI Dictionary

This dictionary defines the synthetic revenue growth analytics artifact. It is lab evidence, not a production performance report.

| KPI | Formula | Grain | Business Use | Validation Note |
| --- | --- | --- | --- | --- |
| Visitors | Distinct users with `funnel_step = 'visit'` | Funnel step, channel | Top-of-funnel volume | Event ids must be unique. |
| Signup Rate | Signups / visitors | Funnel, channel | Acquisition quality | Signup date should not precede visit date. |
| Activation Rate | Activated users / signups | Funnel, channel, segment | Product onboarding health | Activation date should not precede signup date. |
| Trial Start Rate | Trial users / activated users | Funnel, channel, segment | Sales/product handoff | Trial date should not precede activation date. |
| Visitor-To-Paid Rate | Paid customers / visitors | Funnel, channel | End-to-end conversion | Paid date should not precede trial when trial exists. |
| Logo Retention Rate | Active users in month N / cohort users | Signup cohort month | Retention health | Active events are defined explicitly in code and SQL. |
| Retained Revenue | Revenue from active users in cohort month N | Signup cohort month | Revenue retention | Revenue must be non-negative. |
| Lifetime Revenue | Sum of revenue events by user | User | Customer value segmentation | Revenue should only appear on paid, active, or expansion events. |
| Churn-Risk Customers | Paid customers with no active event in more than 45 days | User | Lifecycle intervention list | Threshold is a lab assumption as of `2026-04-30`. |

## Segmentation Rules

- `high_value`: lifetime revenue greater than or equal to 1000.
- `paid`: lifetime revenue greater than 0 but below 1000.
- `activated_or_prospect`: signed up but no revenue yet.
- `visitor_only`: visited but did not sign up.

## Review Criteria

- Funnel steps are ordered and conversion math uses guarded division.
- Cohort retention uses signup month as the cohort anchor.
- Revenue retention is shown next to logo retention.
- Churn-risk logic is documented as an assumption, not a universal truth.
