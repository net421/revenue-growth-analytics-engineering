from __future__ import annotations

import hashlib
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"


def test_funnel_matches_ordered_source_population() -> None:
    funnel = pd.read_csv(OUT / "funnel_summary.csv").sort_values("stage_order")
    assert funnel.users.diff().fillna(0).le(0).all()
    assert funnel.conversion_from_top.dropna().between(0, 1).all()


def test_cohort_grid_is_dense_and_fixed_denominator() -> None:
    cohort = pd.read_csv(OUT / "cohort_retention.csv")
    assert not cohort.duplicated(["cohort_month", "activity_month"]).any()
    assert cohort.groupby("cohort_month").cohort_size.nunique().eq(1).all()
    for _, group in cohort.groupby("cohort_month"):
        ages = sorted(group.cohort_age_month.astype(int).tolist())
        assert ages == list(range(max(ages) + 1))


def test_subscription_movements_reconcile() -> None:
    subscription = pd.read_csv(OUT / "subscription_revenue_monthly.csv")
    assert subscription.movement_reconciliation_delta.abs().lt(0.01).all()
    assert subscription.grr.dropna().between(0, 1.000001).all()
    assert subscription.nrr.dropna().ge(0).all()


def test_customer_value_reconciles() -> None:
    customer = pd.read_csv(OUT / "customer_ltv.csv")
    assert customer.customer_id.is_unique
    assert np.allclose(
        customer.observed_customer_value,
        customer.order_revenue + customer.subscription_revenue,
        rtol=0,
        atol=0.01,
    )


def test_rfm_grain_and_value() -> None:
    rfm = pd.read_csv(OUT / "rfm_segments.csv")
    orders = pd.read_csv(ROOT / "data" / "raw" / "orders.csv")
    assert rfm.customer_id.is_unique
    assert len(rfm) == orders.customer_id.nunique()
    assert abs(rfm.monetary.sum() - orders.revenue.sum()) < 0.01


def test_acquisition_outputs_reconcile() -> None:
    channel = pd.read_csv(OUT / "channel_efficiency.csv")
    customers = pd.read_csv(ROOT / "data" / "raw" / "customers.csv")
    orders = pd.read_csv(ROOT / "data" / "raw" / "orders.csv")
    assert int(channel.acquired_customers.fillna(0).sum()) == len(customers)
    assert int(channel.purchasing_customers.fillna(0).sum()) == orders.customer_id.nunique()
    assert abs(channel.attributed_revenue.fillna(0).sum() - orders.revenue.sum()) < 0.01


def test_visual_evidence_exists() -> None:
    for filename in ["funnel_overview.png", "mrr_trend.png", "channel_roas.png"]:
        path = ROOT / "screenshots" / filename
        assert path.exists()
        assert path.stat().st_size > 10_000


def test_csv_outputs_are_reproducible() -> None:
    csv_paths = sorted(OUT.glob("*.csv"))
    before = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in csv_paths}
    subprocess.run([sys.executable, "python/run_growth_pipeline.py"], cwd=ROOT, check=True)
    subprocess.run([sys.executable, "validation/validate_growth_metrics.py"], cwd=ROOT, check=True)
    after = {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(OUT.glob("*.csv"))
    }
    assert before == after
