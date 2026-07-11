from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
SCREENSHOTS = ROOT / "screenshots"
SCREENSHOTS.mkdir(exist_ok=True)

funnel = pd.read_csv(OUT / "funnel_summary.csv").sort_values("stage_order")
fig, axis = plt.subplots(figsize=(9, 5))
axis.bar(funnel["stage"], funnel["users"])
axis.set_title("Ordered Revenue Funnel")
axis.set_ylabel("Customers")
axis.tick_params(axis="x", rotation=25)
fig.tight_layout()
fig.savefig(SCREENSHOTS / "funnel_overview.png", dpi=160)
plt.close(fig)

subscription = pd.read_csv(OUT / "subscription_revenue_monthly.csv")
subscription["month_start"] = pd.to_datetime(subscription["month_start"])
fig, axis = plt.subplots(figsize=(9, 5))
axis.plot(subscription["month_start"], subscription["ending_mrr"], marker="o", label="Ending MRR")
axis.plot(subscription["month_start"], subscription["new_mrr"], label="New MRR")
axis.plot(subscription["month_start"], subscription["churned_mrr"], label="Churned MRR")
axis.set_title("Subscription Revenue Movements")
axis.set_ylabel("MRR")
axis.legend()
fig.tight_layout()
fig.savefig(SCREENSHOTS / "mrr_trend.png", dpi=160)
plt.close(fig)

channel = pd.read_csv(OUT / "channel_efficiency.csv")
summary = (
    channel.groupby("acquisition_channel", as_index=False)
    .agg(spend=("spend", "sum"), attributed_revenue=("attributed_revenue", "sum"))
)
summary["observed_roas"] = summary["attributed_revenue"] / summary["spend"]
summary = summary.sort_values("observed_roas", ascending=False)
fig, axis = plt.subplots(figsize=(9, 5))
axis.bar(summary["acquisition_channel"], summary["observed_roas"])
axis.set_title("Observed ROAS by Acquisition Channel")
axis.set_ylabel("Attributed revenue / spend")
axis.tick_params(axis="x", rotation=25)
fig.tight_layout()
fig.savefig(SCREENSHOTS / "channel_roas.png", dpi=160)
plt.close(fig)

print({"images": 3})
