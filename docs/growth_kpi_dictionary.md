# Growth KPI Dictionary

This dictionary defines the synthetic revenue-growth analytics package. It is
portfolio evidence, not a production performance report.

| KPI | Formula | Grain | Business use | Validation note |
| --- | --- | --- | --- | --- |
| Visitors | Distinct customers reaching `visit` | Funnel stage, channel | Top-of-funnel volume | Event and customer identifiers are reconciled. |
| Signup rate | Ordered signups / visits | Funnel stage, channel | Acquisition quality | Signup must occur after visit. |
| Activation rate | Ordered activations / signups | Funnel stage, channel | Onboarding health | Activation must occur after signup. |
| Visit-to-purchase rate | Ordered purchasers / visitors | Funnel, channel | End-to-end conversion | Purchase must occur after trial. |
| Activity retention | Customers with an order or subscription MRR in month N / original acquired cohort | Acquisition cohort, age month | Logo activity health | The denominator is fixed and zero-activity months are materialized. |
| Retained revenue | Order revenue + subscription MRR observed for a cohort in month N | Cohort, age month | Cohort value trend | Non-negative and shown beside logo retention. |
| New MRR | Ending MRR where beginning MRR is zero | Calendar month | New recurring revenue | Mutually exclusive from expansion. |
| Expansion MRR | Increase for customers with beginning MRR greater than zero | Calendar month | Existing-customer growth | New MRR is excluded. |
| GRR | `(beginning - contraction - churn) / beginning` | Calendar month | Revenue durability | Bounded between 0 and 1. |
| NRR | `(beginning + expansion - contraction - churn) / beginning` | Calendar month | Existing-base growth | Excludes new MRR and reconciles to ending MRR. |
| Observed customer value | Order revenue + monthly subscription MRR observed in the data window | Customer | Value segmentation | It is not predictive lifetime value. |
| Churn-risk customer | Paying customer, no active subscription, and last observed activity older than 45 days | Customer | Lifecycle outreach | Threshold and as-of date are explicit fields. |
| CAC | Acquisition-period spend / customers from that cohort who purchased | Month, channel | Acquisition efficiency | This is observed cohort CAC, not incremental CAC. |
| Observed ROAS | All observed order revenue from the acquisition cohort / acquisition-period spend | Month, channel | Channel comparison | Cumulative observed attribution, not causal lift. |

## Segment rules

- `high_value`: observed customer value greater than or equal to 1,000.
- `paid`: observed customer value above zero but below 1,000.
- `activated_or_prospect`: signed up but has no observed revenue.
- `visitor_only`: visited but did not sign up.

## Decision safeguards

- Funnel stages require ordered prerequisites.
- Cohort retention uses the original cohort as a fixed denominator.
- MRR movement categories are mutually exclusive.
- GRR and NRR are reported separately so expansion cannot hide churn.
- CAC and ROAS are interpreted with the documented attribution window.
