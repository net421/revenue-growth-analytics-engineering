import pandas as pd


def segment_customers(customers: pd.DataFrame) -> pd.DataFrame:
    return customers.assign(
        revenue_segment=pd.cut(
            customers["lifetime_revenue"],
            bins=[-1, 100, 1000, float("inf")],
            labels=["low", "medium", "high"]
        )
    )
