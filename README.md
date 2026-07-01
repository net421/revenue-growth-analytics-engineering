# Revenue Growth Analytics Engineering

A portfolio lab for funnel analysis, cohort analysis, retention/churn logic, customer segmentation and revenue analytics.

This is a synthetic analytics engineering lab, not a production system. It demonstrates how growth data can be validated, modeled, and packaged for stakeholder decision-making.

## Featured Artifact: Validated Growth Analytics Model

| File | What it proves |
| --- | --- |
| `data/user_events_sample.csv` | Synthetic product and revenue events with funnel, channel, segment, activity, and expansion edge cases. |
| `python/customer_segmentation.py` | Executable standard-library analysis for funnel conversion, cohort retention, churn risk, segmentation, and validation. |
| `sql/funnel_analysis.sql` | Warehouse-style funnel SQL with ordered steps, conversion rates, and validation checks. |
| `sql/cohort_retention.sql` | Cohort retention, revenue retention, and churn-risk SQL patterns. |
| `docs/growth_kpi_dictionary.md` | KPI formulas, grain, assumptions, and review criteria. |
| `dashboard_spec/growth_dashboard.md` | BI-ready dashboard requirements for funnel, retention, segment, and churn views. |
| `stakeholder_summary/revenue_growth_summary.md` | Hiring-manager-readable business readout template and current lab findings. |

## Local Validation

```bash
python python/customer_segmentation.py
```

Expected output includes:

- 47 synthetic events
- 10 visitors
- 5 paid conversions
- 5 validation checks
- funnel, cohort retention, segment, and churn-risk summaries

## Skill Evidence

- Funnel analytics and conversion-rate logic
- Cohort retention and revenue retention
- Churn-risk segmentation
- Acquisition channel and customer segment analysis
- SQL CTEs, windows, guarded division, and validation queries
- Python validation pipeline with no external dependency requirement
