from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(os.environ.get("GROWTH_RAW_DIR", ROOT / "data" / "raw"))
OUT.mkdir(parents=True, exist_ok=True)

rng = np.random.default_rng(421)
START = pd.Timestamp("2025-01-01")
END = pd.Timestamp("2026-06-30")
CHANNELS = ["Paid Search", "Organic", "Partner", "Email", "Paid Social"]
REGIONS = ["North America", "LATAM", "Europe", "APAC"]
SEGMENTS = ["SMB", "Mid-Market", "Enterprise"]
PLAN_MRR = {"Basic": 49.0, "Pro": 149.0, "Enterprise": 499.0}

customers: list[list[object]] = []
events: list[list[object]] = []
orders: list[list[object]] = []
subscriptions: list[list[object]] = []

for i in range(1, 3201):
    customer_id = f"C{i:05d}"
    acquired = START + pd.Timedelta(days=int(rng.integers(0, (END - START).days + 1)))
    channel = rng.choice(CHANNELS, p=[0.28, 0.25, 0.14, 0.16, 0.17])
    region = rng.choice(REGIONS, p=[0.38, 0.22, 0.22, 0.18])
    segment = rng.choice(SEGMENTS, p=[0.58, 0.30, 0.12])
    company_size = {
        "SMB": int(rng.integers(5, 100)),
        "Mid-Market": int(rng.integers(100, 800)),
        "Enterprise": int(rng.integers(800, 6000)),
    }[segment]
    customers.append([customer_id, acquired.date(), channel, region, segment, company_size])

    signup = rng.random() < {
        "Paid Search": 0.42,
        "Organic": 0.50,
        "Partner": 0.58,
        "Email": 0.47,
        "Paid Social": 0.36,
    }[channel]
    activation = signup and rng.random() < (0.80 if segment == "Enterprise" else 0.72)
    trial = activation and rng.random() < 0.76
    purchase = trial and rng.random() < {"SMB": 0.40, "Mid-Market": 0.54, "Enterprise": 0.62}[segment]

    timestamp = acquired + pd.Timedelta(hours=int(rng.integers(0, 24)))
    events.append([f"E{len(events) + 1:07d}", customer_id, "visit", timestamp, channel, region])
    for reached, event_name, low, high in [
        (signup, "signup", 1, 72),
        (activation, "activation", 1, 96),
        (trial, "trial", 2, 120),
        (purchase, "purchase", 4, 168),
    ]:
        if reached:
            timestamp += pd.Timedelta(hours=int(rng.integers(low, high)))
            events.append(
                [f"E{len(events) + 1:07d}", customer_id, event_name, timestamp, channel, region]
            )

    if purchase:
        order_count = 1 + int(rng.poisson(1.6))
        for order_index in range(order_count):
            days_left = max(1, (END - timestamp.normalize()).days + 1)
            order_date = min(
                timestamp.normalize() + pd.Timedelta(days=int(rng.integers(0, days_left))),
                END,
            )
            base = {"SMB": 180, "Mid-Market": 650, "Enterprise": 2200}[segment]
            revenue = round(float(rng.lognormal(np.log(base), 0.55)), 2)
            product = rng.choice(
                ["Analytics Starter", "Growth Pro", "Enterprise Suite", "Services"]
            )
            orders.append(
                [
                    f"O{len(orders) + 1:07d}",
                    customer_id,
                    order_date.date(),
                    revenue,
                    product,
                    channel,
                    region,
                ]
            )
            if order_index == 1:
                events.append(
                    [
                        f"E{len(events) + 1:07d}",
                        customer_id,
                        "repeat_purchase",
                        pd.Timestamp(order_date) + pd.Timedelta(hours=12),
                        channel,
                        region,
                    ]
                )

        if rng.random() < {"SMB": 0.55, "Mid-Market": 0.68, "Enterprise": 0.78}[segment]:
            probabilities = (
                [0.52, 0.36, 0.12]
                if segment == "SMB"
                else ([0.22, 0.58, 0.20] if segment == "Mid-Market" else [0.05, 0.28, 0.67])
            )
            plan = rng.choice(list(PLAN_MRR), p=probabilities)
            subscription_start = timestamp.normalize()
            possible_lifetime = max(1, int((END - subscription_start).days / 30))
            lifetime = min(possible_lifetime, max(1, int(rng.geometric(0.08))))
            candidate_end = subscription_start + pd.DateOffset(months=lifetime)
            active = candidate_end > END or rng.random() < 0.30
            subscription_end = pd.NaT if active else min(candidate_end, END)
            subscriptions.append(
                [
                    f"S{len(subscriptions) + 1:06d}",
                    customer_id,
                    plan,
                    subscription_start.date(),
                    "" if pd.isna(subscription_end) else pd.Timestamp(subscription_end).date(),
                    PLAN_MRR[plan],
                    "active" if pd.isna(subscription_end) else "churned",
                    channel,
                    region,
                ]
            )

customers_df = pd.DataFrame(
    customers,
    columns=[
        "customer_id",
        "acquired_date",
        "acquisition_channel",
        "region",
        "customer_segment",
        "company_size",
    ],
).sort_values("customer_id")
events_df = pd.DataFrame(
    events,
    columns=[
        "event_id",
        "customer_id",
        "event_name",
        "event_timestamp",
        "acquisition_channel",
        "region",
    ],
).sort_values("event_id")
orders_df = pd.DataFrame(
    orders,
    columns=[
        "order_id",
        "customer_id",
        "order_date",
        "revenue",
        "product",
        "acquisition_channel",
        "region",
    ],
).sort_values("order_id")
subscriptions_df = pd.DataFrame(
    subscriptions,
    columns=[
        "subscription_id",
        "customer_id",
        "plan",
        "subscription_start",
        "subscription_end",
        "base_mrr",
        "status",
        "acquisition_channel",
        "region",
    ],
).sort_values("subscription_id")

campaign_rows: list[list[object]] = []
for month in pd.date_range(START, END, freq="MS"):
    for channel in CHANNELS:
        base = {
            "Paid Search": 85000,
            "Organic": 12000,
            "Partner": 45000,
            "Email": 18000,
            "Paid Social": 65000,
        }[channel]
        spend = round(float(max(1000, rng.normal(base, base * 0.12))), 2)
        impressions = int(spend * rng.uniform(20, 50))
        clicks = int(impressions * rng.uniform(0.012, 0.045))
        campaign_rows.append([month.date(), channel, spend, impressions, clicks])
campaign_df = pd.DataFrame(
    campaign_rows,
    columns=["month_start", "acquisition_channel", "spend", "impressions", "clicks"],
).sort_values(["month_start", "acquisition_channel"])

monthly_rows: list[list[object]] = []
for row in subscriptions_df.itertuples(index=False):
    first_month = pd.Timestamp(row.subscription_start).to_period("M").to_timestamp()
    last_date = END if row.subscription_end == "" else pd.Timestamp(row.subscription_end)
    current_mrr = float(row.base_mrr)
    for month_index, month in enumerate(
        pd.date_range(first_month, last_date.to_period("M").to_timestamp(), freq="MS")
    ):
        if month_index:
            movement = rng.choice(["flat", "expand", "contract"], p=[0.82, 0.11, 0.07])
            if movement == "expand":
                current_mrr *= float(rng.uniform(1.05, 1.25))
            elif movement == "contract":
                current_mrr *= float(rng.uniform(0.75, 0.95))
        monthly_rows.append(
            [
                row.subscription_id,
                row.customer_id,
                month.date(),
                round(current_mrr, 2),
                row.plan,
                row.acquisition_channel,
                row.region,
                1,
            ]
        )
monthly_df = pd.DataFrame(
    monthly_rows,
    columns=[
        "subscription_id",
        "customer_id",
        "month_start",
        "mrr",
        "plan",
        "acquisition_channel",
        "region",
        "active_flag",
    ],
).sort_values(["month_start", "subscription_id"])

frames = {
    "customers": customers_df,
    "events": events_df,
    "orders": orders_df,
    "subscriptions": subscriptions_df,
    "subscription_monthly": monthly_df,
    "campaign_spend": campaign_df,
}
for name, frame in frames.items():
    frame.to_csv(OUT / f"{name}.csv", index=False)

print(
    {
        "customers": len(customers_df),
        "events": len(events_df),
        "orders": len(orders_df),
        "subscriptions": len(subscriptions_df),
        "subscription_monthly": len(monthly_df),
        "campaign_spend": len(campaign_df),
    }
)
