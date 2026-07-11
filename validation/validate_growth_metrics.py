from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "outputs"
SUMMARY_PATH = ROOT / "validation" / "VALIDATION_SUMMARY.md"

customers = pd.read_csv(RAW / "customers.csv", parse_dates=["acquired_date"])
events = pd.read_csv(RAW / "events.csv", parse_dates=["event_timestamp"])
orders = pd.read_csv(RAW / "orders.csv", parse_dates=["order_date"])
subscriptions = pd.read_csv(
    RAW / "subscriptions.csv", parse_dates=["subscription_start", "subscription_end"]
)
subscription_monthly = pd.read_csv(RAW / "subscription_monthly.csv", parse_dates=["month_start"])
campaign = pd.read_csv(RAW / "campaign_spend.csv", parse_dates=["month_start"])

funnel = pd.read_csv(OUT / "funnel_summary.csv").sort_values("stage_order")
funnel_channel = pd.read_csv(OUT / "funnel_by_channel.csv")
cohort = pd.read_csv(OUT / "cohort_retention.csv", parse_dates=["cohort_month", "activity_month"])
subscription = pd.read_csv(OUT / "subscription_revenue_monthly.csv", parse_dates=["month_start"])
customer_value = pd.read_csv(
    OUT / "customer_ltv.csv",
    parse_dates=["acquired_date", "first_order_date", "last_order_date", "last_event_date", "as_of_date"],
)
channel = pd.read_csv(OUT / "channel_efficiency.csv", parse_dates=["month_start"])
rfm = pd.read_csv(OUT / "rfm_segments.csv", parse_dates=["last_order_date"])
kpis = pd.read_csv(OUT / "growth_kpi_summary.csv")
quality = pd.read_csv(OUT / "data_quality_report.csv")

checks: list[dict[str, str]] = []


def add(name: str, passed: bool, detail: str) -> None:
    checks.append(
        {
            "check_name": name,
            "status": "PASS" if bool(passed) else "FAIL",
            "detail": detail,
        }
    )


def close(left: float, right: float, tolerance: float = 0.01) -> bool:
    return bool(abs(float(left) - float(right)) <= tolerance)


# Source contracts.
add("customers_unique", customers.customer_id.is_unique, "One source row per customer.")
add("events_unique", events.event_id.is_unique, "Event identifiers are unique.")
add("orders_unique", orders.order_id.is_unique, "Order identifiers are unique.")
add(
    "subscriptions_unique",
    subscriptions.subscription_id.is_unique,
    "Subscription identifiers are unique.",
)
add(
    "source_references_valid",
    events.customer_id.isin(customers.customer_id).all()
    and orders.customer_id.isin(customers.customer_id).all()
    and subscriptions.customer_id.isin(customers.customer_id).all()
    and subscription_monthly.customer_id.isin(customers.customer_id).all(),
    "Every event, order and subscription references a known customer.",
)
add("source_revenue_non_negative", orders.revenue.ge(0).all(), "Order revenue is non-negative.")
add("source_mrr_non_negative", subscription_monthly.mrr.ge(0).all(), "MRR is non-negative.")

customer_dimensions = customers.set_index("customer_id")[["acquisition_channel", "region"]]
event_dimensions = events.join(customer_dimensions, on="customer_id", rsuffix="_customer")
add(
    "event_dimensions_match_customer",
    event_dimensions.acquisition_channel.eq(event_dimensions.acquisition_channel_customer).all()
    and event_dimensions.region.eq(event_dimensions.region_customer).all(),
    "Event channel and region match the governed customer dimensions.",
)

# Ordered funnel from source events.
stage_names = ["visit", "signup", "activation", "trial", "purchase", "repeat_purchase"]
first_events = (
    events[events.event_name.isin(stage_names)]
    .pivot_table(index="customer_id", columns="event_name", values="event_timestamp", aggfunc="min")
    .reindex(columns=stage_names)
)
source_stage_counts = []
reached = first_events["visit"].notna()
source_stage_counts.append(int(reached.sum()))
for previous, current in zip(stage_names, stage_names[1:]):
    reached = reached & first_events[current].notna() & (first_events[current] > first_events[previous])
    source_stage_counts.append(int(reached.sum()))
add(
    "funnel_matches_source_sequence",
    funnel.users.astype(int).tolist() == source_stage_counts,
    "Published stage counts equal ordered first-event counts from the source.",
)
add(
    "funnel_monotonic",
    funnel.users.diff().fillna(0).le(0).all(),
    "Ordered funnel populations never increase.",
)
add(
    "funnel_conversion_range",
    funnel.conversion_from_top.dropna().between(0, 1).all()
    and funnel.conversion_from_previous.dropna().between(0, 1).all(),
    "Funnel conversion ratios remain between zero and one.",
)
channel_stage_columns = ["visitors", "signups", "activated_users", "trial_users", "purchasers"]
add(
    "channel_funnel_reconciles",
    all(
        int(funnel_channel[column].sum()) == int(funnel.users.iloc[index])
        for index, column in enumerate(channel_stage_columns)
    ),
    "Channel funnel totals reconcile to the governed funnel summary.",
)
add(
    "funnel_purchasers_reconcile_orders",
    int(funnel.loc[funnel.stage == "purchase", "users"].iloc[0])
    == orders.customer_id.nunique(),
    "Purchasers equal distinct customers with observed orders.",
)

# Cohort contracts.
add(
    "cohort_grain_unique",
    not cohort.duplicated(["cohort_month", "activity_month"]).any(),
    "One row exists per cohort and activity month.",
)
contiguous = True
for _, group in cohort.groupby("cohort_month"):
    ages = sorted(group.cohort_age_month.astype(int).tolist())
    contiguous = contiguous and ages == list(range(0, max(ages) + 1))
add(
    "cohort_grid_complete",
    contiguous,
    "Each cohort has a contiguous age grid, including zero-activity months.",
)
add(
    "cohort_denominator_fixed",
    cohort.groupby("cohort_month").cohort_size.nunique().eq(1).all(),
    "The original acquired cohort remains the denominator at every age.",
)
add(
    "cohort_activity_bounded",
    cohort.active_customers.le(cohort.cohort_size).all(),
    "Active customers never exceed cohort size.",
)
add(
    "cohort_retention_exact",
    np.allclose(
        cohort.retention_rate,
        cohort.active_customers / cohort.cohort_size,
        rtol=0,
        atol=1e-12,
    ),
    "Retention is active customers divided by the fixed cohort size.",
)
add(
    "cohort_revenue_non_negative",
    cohort[["order_revenue", "subscription_revenue", "retained_revenue"]].ge(0).all().all(),
    "All cohort revenue components are non-negative.",
)
add(
    "cohort_revenue_components_reconcile",
    np.allclose(
        cohort.retained_revenue,
        cohort.order_revenue + cohort.subscription_revenue,
        rtol=0,
        atol=0.01,
    ),
    "Retained revenue equals order plus subscription revenue.",
)

# Recompute mutually exclusive MRR movements from source snapshots.
monthly = (
    subscription_monthly.groupby(["month_start", "customer_id"], as_index=False).mrr.sum()
)
ending = monthly.rename(columns={"mrr": "ending_mrr"})
beginning = monthly.rename(columns={"mrr": "beginning_mrr"}).copy()
beginning["month_start"] = beginning["month_start"] + pd.offsets.MonthBegin(1)
movement_rows = ending.merge(beginning, on=["month_start", "customer_id"], how="outer").fillna(0)
movement_rows = movement_rows[movement_rows.month_start.le(monthly.month_start.max())]
movement_rows["new_mrr"] = np.where(
    (movement_rows.beginning_mrr == 0) & (movement_rows.ending_mrr > 0),
    movement_rows.ending_mrr,
    0,
)
movement_rows["expansion_mrr"] = np.where(
    (movement_rows.beginning_mrr > 0)
    & (movement_rows.ending_mrr > movement_rows.beginning_mrr),
    movement_rows.ending_mrr - movement_rows.beginning_mrr,
    0,
)
movement_rows["contraction_mrr"] = np.where(
    (movement_rows.beginning_mrr > movement_rows.ending_mrr)
    & (movement_rows.ending_mrr > 0),
    movement_rows.beginning_mrr - movement_rows.ending_mrr,
    0,
)
movement_rows["churned_mrr"] = np.where(
    (movement_rows.beginning_mrr > 0) & (movement_rows.ending_mrr == 0),
    movement_rows.beginning_mrr,
    0,
)
expected_movements = (
    movement_rows.groupby("month_start", as_index=False)[
        [
            "beginning_mrr",
            "new_mrr",
            "expansion_mrr",
            "contraction_mrr",
            "churned_mrr",
            "ending_mrr",
        ]
    ]
    .sum()
    .sort_values("month_start")
)
actual_movements = subscription.sort_values("month_start")
movement_columns = [
    "beginning_mrr",
    "new_mrr",
    "expansion_mrr",
    "contraction_mrr",
    "churned_mrr",
    "ending_mrr",
]
add(
    "subscription_movements_match_source",
    len(expected_movements) == len(actual_movements)
    and np.allclose(
        expected_movements[movement_columns],
        actual_movements[movement_columns],
        rtol=0,
        atol=0.01,
    ),
    "New, expansion, contraction and churn are mutually exclusive and source-reconciled.",
)
add(
    "subscription_movement_identity",
    actual_movements.movement_reconciliation_delta.abs().lt(0.01).all(),
    "Beginning plus movements reconciles to ending MRR.",
)
add(
    "subscription_retention_rules",
    actual_movements.grr.dropna().between(0, 1.000001).all()
    and actual_movements.nrr.dropna().ge(0).all(),
    "GRR is bounded and NRR is non-negative.",
)

# Customer value, risk and RFM.
add(
    "customer_value_grain",
    customer_value.customer_id.is_unique and len(customer_value) == len(customers),
    "Customer value has one row for every source customer.",
)
add(
    "customer_order_revenue_reconciles",
    close(customer_value.order_revenue.sum(), orders.revenue.sum()),
    "Customer order revenue reconciles to source orders.",
)
add(
    "customer_subscription_revenue_reconciles",
    close(customer_value.subscription_revenue.sum(), subscription_monthly.mrr.sum()),
    "Customer subscription revenue reconciles to monthly MRR snapshots.",
)
add(
    "customer_value_components_reconcile",
    np.allclose(
        customer_value.observed_customer_value,
        customer_value.order_revenue + customer_value.subscription_revenue,
        rtol=0,
        atol=0.01,
    ),
    "Observed customer value equals order plus subscription revenue.",
)
add(
    "growth_segments_populated",
    customer_value.growth_segment.isin(
        ["high_value", "paid", "activated_or_prospect", "visitor_only"]
    ).all(),
    "Every customer receives a governed growth segment.",
)
add(
    "churn_risk_requires_value_and_no_active_subscription",
    (
        customer_value.loc[customer_value.churn_risk_flag, "observed_customer_value"].gt(0).all()
        and customer_value.loc[customer_value.churn_risk_flag, "active_subscription_count"].eq(0).all()
    ),
    "Churn-risk customers have observed value and no active subscription.",
)
add(
    "rfm_grain_reconciles",
    rfm.customer_id.is_unique and len(rfm) == orders.customer_id.nunique(),
    "RFM has one row per purchasing customer.",
)
add(
    "rfm_monetary_reconciles",
    close(rfm.monetary.sum(), orders.revenue.sum()),
    "RFM monetary value reconciles to order revenue.",
)

# Acquisition efficiency.
add(
    "channel_efficiency_grain",
    not channel.duplicated(["month_start", "acquisition_channel"]).any(),
    "One row exists per acquisition month and channel.",
)
add(
    "channel_acquisitions_reconcile",
    int(channel.acquired_customers.fillna(0).sum()) == len(customers),
    "Acquired customer totals reconcile to the customer source.",
)
add(
    "channel_purchasers_reconcile",
    int(channel.purchasing_customers.fillna(0).sum()) == orders.customer_id.nunique(),
    "Purchasing customer totals reconcile to distinct order customers.",
)
add(
    "channel_revenue_reconciles",
    close(channel.attributed_revenue.fillna(0).sum(), orders.revenue.sum()),
    "Attributed order revenue reconciles to source order revenue.",
)
valid_cac = channel.purchasing_customers.fillna(0).gt(0)
valid_roas = channel.spend.gt(0)
add(
    "channel_ratio_formulas",
    np.allclose(
        channel.loc[valid_cac, "cac"],
        channel.loc[valid_cac, "spend"] / channel.loc[valid_cac, "purchasing_customers"],
        rtol=0,
        atol=1e-9,
    )
    and np.allclose(
        channel.loc[valid_roas, "roas"],
        channel.loc[valid_roas, "attributed_revenue"].fillna(0)
        / channel.loc[valid_roas, "spend"],
        rtol=0,
        atol=1e-9,
    ),
    "CAC and observed ROAS use their governed denominators.",
)

# KPI and database quality reports.
kpi_map = dict(zip(kpis.metric_name, kpis.metric_value))
add(
    "kpi_summary_reconciles",
    close(kpi_map["Observed Order Revenue"], orders.revenue.sum())
    and close(kpi_map["Observed Subscription Revenue"], subscription_monthly.mrr.sum())
    and int(kpi_map["Purchasing Customers"]) == orders.customer_id.nunique()
    and close(kpi_map["Latest MRR"], subscription.sort_values("month_start").iloc[-1].ending_mrr),
    "Executive KPI summary reconciles to governed sources and marts.",
)
add(
    "database_quality_report_passes",
    quality.status.eq("PASS").all(),
    "Every in-database quality gate passed.",
)

report = pd.DataFrame(checks)
report.to_csv(OUT / "growth_validation_report.csv", index=False)
failed = report[report.status != "PASS"]

latest_subscription = subscription.sort_values("month_start").iloc[-1]
summary = f"""# Validation Summary

- Source customers: {len(customers):,}
- Source events: {len(events):,}
- Source orders: {len(orders):,}
- Subscription snapshots: {len(subscription_monthly):,}
- Purchasing customers: {orders.customer_id.nunique():,}
- Observed order revenue: ${orders.revenue.sum():,.2f}
- Latest MRR: ${latest_subscription.ending_mrr:,.2f}
- Latest GRR: {latest_subscription.grr:.2%}
- Latest NRR: {latest_subscription.nrr:.2%}
- Churn-risk customers: {int(customer_value.churn_risk_flag.sum()):,}
- Validation checks: {len(report)}
- Failed checks: {len(failed)}
"""
SUMMARY_PATH.write_text(summary, encoding="utf-8")

print(json.dumps({"checks": len(report), "failed": len(failed)}, indent=2))
if len(failed):
    raise SystemExit(f"Validation failed:\n{failed.to_string(index=False)}")
