with acquisition as (
    select
        date_trunc('month', acquired_date)::date as month_start,
        acquisition_channel,
        count(*) as acquired_customers
    from customers
    group by 1, 2
),
purchasers as (
    select
        date_trunc('month', c.acquired_date)::date as month_start,
        c.acquisition_channel,
        count(distinct o.customer_id) as purchasing_customers,
        coalesce(sum(o.revenue), 0) as attributed_revenue
    from customers c
    left join orders o using (customer_id)
    group by 1, 2
)
select
    s.month_start,
    s.acquisition_channel,
    s.spend,
    s.impressions,
    s.clicks,
    coalesce(a.acquired_customers, 0) as acquired_customers,
    coalesce(p.purchasing_customers, 0) as purchasing_customers,
    coalesce(p.attributed_revenue, 0) as attributed_revenue,
    s.spend / nullif(coalesce(p.purchasing_customers, 0), 0) as cac,
    coalesce(p.attributed_revenue, 0) / nullif(s.spend, 0) as roas,
    coalesce(p.purchasing_customers, 0)::double
        / nullif(coalesce(a.acquired_customers, 0), 0) as acquired_to_purchase_rate,
    s.clicks::double / nullif(s.impressions, 0) as click_through_rate
from campaign_spend s
left join acquisition a using (month_start, acquisition_channel)
left join purchasers p using (month_start, acquisition_channel)
order by s.month_start, s.acquisition_channel
