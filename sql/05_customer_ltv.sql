with order_metrics as (
    select
        customer_id,
        min(order_date) as first_order_date,
        max(order_date) as last_order_date,
        count(*) as order_count,
        sum(revenue) as observed_order_revenue
    from orders
    group by 1
),
subscription_metrics as (
    select customer_id, sum(mrr) as observed_subscription_revenue
    from subscription_monthly
    group by 1
),
active_subscriptions as (
    select customer_id, count(*) filter (where status = 'active') as active_subscription_count
    from subscriptions
    group by 1
),
event_metrics as (
    select
        customer_id,
        max(cast(event_timestamp as timestamp)) as last_event_timestamp,
        max(case when event_name = 'signup' then 1 else 0 end) as signed_up,
        max(case when event_name = 'activation' then 1 else 0 end) as activated
    from events
    group by 1
),
as_of as (
    select greatest(
        (select max(cast(event_timestamp as date)) from events),
        (select max(cast(order_date as date)) from orders),
        (select max(cast(month_start as date)) from subscription_monthly)
    ) as as_of_date
),
combined as (
    select
        c.customer_id,
        c.acquired_date,
        c.acquisition_channel,
        c.region,
        c.customer_segment,
        o.first_order_date,
        o.last_order_date,
        coalesce(o.order_count, 0) as order_count,
        coalesce(o.observed_order_revenue, 0) as order_revenue,
        coalesce(s.observed_subscription_revenue, 0) as subscription_revenue,
        coalesce(o.observed_order_revenue, 0) + coalesce(s.observed_subscription_revenue, 0)
            as observed_customer_value,
        cast(e.last_event_timestamp as date) as last_event_date,
        coalesce(a.active_subscription_count, 0) as active_subscription_count,
        coalesce(e.signed_up, 0) as signed_up,
        coalesce(e.activated, 0) as activated,
        x.as_of_date
    from customers c
    left join order_metrics o using (customer_id)
    left join subscription_metrics s using (customer_id)
    left join active_subscriptions a using (customer_id)
    left join event_metrics e using (customer_id)
    cross join as_of x
)
select
    *,
    case
        when observed_customer_value >= 1000 then 'high_value'
        when observed_customer_value > 0 then 'paid'
        when signed_up = 1 then 'activated_or_prospect'
        else 'visitor_only'
    end as growth_segment,
    case
        when observed_customer_value > 0
         and active_subscription_count = 0
         and greatest(
             coalesce(last_order_date, date '1900-01-01'),
             coalesce(last_event_date, date '1900-01-01')
         ) < as_of_date - interval 45 day
        then true else false
    end as churn_risk_flag
from combined
order by customer_id
