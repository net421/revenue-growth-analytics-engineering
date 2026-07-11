from __future__ import annotations
import pandas as pd

def build_rfm(orders: pd.DataFrame) -> pd.DataFrame:
    orders=orders.copy()
    orders["order_date"]=pd.to_datetime(orders["order_date"])
    analysis_date=orders["order_date"].max()+pd.Timedelta(days=1)
    rfm=orders.groupby("customer_id",as_index=False).agg(
        last_order_date=("order_date","max"),
        frequency=("order_id","nunique"),
        monetary=("revenue","sum"))
    rfm["recency_days"]=(analysis_date-rfm["last_order_date"]).dt.days
    rfm["r_score"]=pd.qcut(rfm["recency_days"].rank(method="first"),5,labels=[5,4,3,2,1]).astype(int)
    rfm["f_score"]=pd.qcut(rfm["frequency"].rank(method="first"),5,labels=[1,2,3,4,5]).astype(int)
    rfm["m_score"]=pd.qcut(rfm["monetary"].rank(method="first"),5,labels=[1,2,3,4,5]).astype(int)
    rfm["rfm_score"]=rfm["r_score"]*100+rfm["f_score"]*10+rfm["m_score"]
    def label(r):
        if r.r_score>=4 and r.f_score>=4 and r.m_score>=4:return "Champions"
        if r.r_score>=4 and r.f_score>=3:return "Loyal"
        if r.r_score>=4 and r.f_score<=2:return "Promising"
        if r.r_score<=2 and r.f_score>=4:return "At Risk High Value"
        if r.r_score<=2 and r.f_score<=2:return "Hibernating"
        return "Needs Attention"
    rfm["segment"]=rfm.apply(label,axis=1)
    return rfm
