from __future__ import annotations

import json
import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
from customer_segmentation import build_rfm  # noqa: E402

RAW = ROOT / "data" / "raw"
OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)

SOURCE_TABLES = [
    "customers",
    "events",
    "orders",
    "subscriptions",
    "subscription_monthly",
    "campaign_spend",
]
MODEL_SPECS = [
    ("funnel_summary", "01_funnel_analysis.sql", "stage_order"),
    ("funnel_by_channel", "02_funnel_by_channel.sql", "acquisition_channel"),
    ("cohort_retention", "03_cohort_retention.sql", "cohort_month, cohort_age_month"),
    ("subscription_revenue_monthly", "04_subscription_revenue.sql", "month_start"),
    ("customer_ltv", "05_customer_ltv.sql", "customer_id"),
    ("channel_efficiency", "06_channel_efficiency.sql", "month_start, acquisition_channel"),
]

connection = duckdb.connect(str(ROOT / "growth_analytics.duckdb"))
for table_name in SOURCE_TABLES:
    source_path = (RAW / f"{table_name}.csv").as_posix()
    connection.execute(
        f"create or replace table {table_name} as "
        f"select * from read_csv_auto('{source_path}', header=true)"
    )

for table_name, sql_file, order_by in MODEL_SPECS:
    sql = (ROOT / "sql" / sql_file).read_text(encoding="utf-8")
    connection.execute(f"create or replace table {table_name} as {sql}")
    destination = (OUT / f"{table_name}.csv").as_posix()
    connection.execute(
        f"copy (select * from {table_name} order by {order_by}) "
        f"to '{destination}' (header, delimiter ',')"
    )

orders = connection.execute("select * from orders order by order_id").df()
rfm = build_rfm(orders).sort_values("customer_id")
rfm.to_csv(OUT / "rfm_segments.csv", index=False)

funnel = connection.execute("select * from funnel_summary order by stage_order").df()
subscription = connection.execute(
    "select * from subscription_revenue_monthly order by month_start"
).df()
channel = connection.execute("select * from channel_efficiency").df()
customer_value = connection.execute("select * from customer_ltv").df()

visitors = int(funnel.loc[funnel.stage == "visit", "users"].iloc[0])
purchasers = int(funnel.loc[funnel.stage == "purchase", "users"].iloc[0])
latest = subscription.dropna(subset=["ending_mrr"]).iloc[-1]
total_spend = float(channel.spend.sum())
total_attributed_revenue = float(channel.attributed_revenue.fillna(0).sum())
total_purchasers = int(channel.purchasing_customers.fillna(0).sum())

summary = pd.DataFrame(
    [
        ["Customers", len(customer_value)],
        ["Visitors", visitors],
        ["Purchasing Customers", purchasers],
        ["Visit-to-Purchase Conversion", purchasers / visitors if visitors else 0],
        ["Observed Order Revenue", float(orders.revenue.sum())],
        ["Observed Subscription Revenue", float(customer_value.subscription_revenue.sum())],
        ["Observed Customer Value", float(customer_value.observed_customer_value.sum())],
        ["Latest MRR", float(latest.ending_mrr)],
        ["Latest ARR", float(latest.ending_arr)],
        ["Latest GRR", float(latest.grr) if pd.notna(latest.grr) else 0],
        ["Latest NRR", float(latest.nrr) if pd.notna(latest.nrr) else 0],
        ["Churn-Risk Customers", int(customer_value.churn_risk_flag.sum())],
        ["Overall Observed CAC", total_spend / total_purchasers if total_purchasers else 0],
        ["Overall Observed ROAS", total_attributed_revenue / total_spend if total_spend else 0],
    ],
    columns=["metric_name", "metric_value"],
)
summary.to_csv(OUT / "growth_kpi_summary.csv", index=False)

quality = connection.execute((ROOT / "sql" / "07_validation.sql").read_text(encoding="utf-8")).df()
quality.to_csv(OUT / "data_quality_report.csv", index=False)
failed = quality[quality.status != "PASS"]

result = {
    "source_tables": len(SOURCE_TABLES),
    "models_built": len(MODEL_SPECS),
    "rfm_customers": len(rfm),
    "quality_checks": len(quality),
    "failed_checks": len(failed),
}
print(json.dumps(result, indent=2))
connection.close()
if len(failed):
    raise SystemExit(f"Quality checks failed:\n{failed}")
