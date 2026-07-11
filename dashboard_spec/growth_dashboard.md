# Growth Dashboard Specification

## Pages

1. **Executive Growth** — visitors, purchasers, conversion, observed revenue,
   ending MRR/ARR, GRR, NRR, overall observed CAC and ROAS.
2. **Funnel** — ordered stage counts and channel conversion.
3. **Cohort Retention** — complete cohort-age grid with logo activity retention
   and retained revenue.
4. **Subscription Revenue** — beginning, new, expansion, contraction, churn,
   ending MRR and the movement reconciliation delta.
5. **Customer Value and RFM** — observed value, growth segment, churn-risk flag
   and RFM segment.
6. **Acquisition Efficiency** — spend, acquired customers, purchasers, CAC,
   observed ROAS and click-through rate.

## Required controls

- Acquisition date and cohort month.
- Channel, region and customer segment.
- Product and subscription plan.
- Growth segment, RFM segment and churn-risk flag.

## Governance requirements

Every page displays metric definitions, data freshness, the synthetic-data
label and attribution assumptions. Ratio tiles use guarded division. GRR and
NRR appear together. Cohort views materialize zero-activity months rather than
silently dropping them.
