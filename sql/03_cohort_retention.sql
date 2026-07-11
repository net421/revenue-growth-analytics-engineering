with cohorts as (
    select
        customer_id,
        date_trunc('month', acquired_date)::date as cohort_month
    from customers
),
order_activity as (
    select
        customer_id,
        date_trunc('month', order_date)::date as activity_month,
        sum(revenue) as order_revenue
    from orders
    group by 1, 2
),
subscription_activity as (
    select
        customer_id,
        cast(month_start as date) as activity_month,
        sum(mrr) as subscription_revenue
    from subscription_monthly
    group by 1, 2
),
customer_activity as (
    select
        coalesce(o.customer_id, s.customer_id) as customer_id,
        coalesce(o.activity_month, s.activity_month) as activity_month,
        coalesce(o.order_revenue, 0) as order_revenue,
        coalesce(s.subscription_revenue, 0) as subscription_revenue
    from order_activity o
    full outer join subscription_activity s
      on o.customer_id = s.customer_id
     and o.activity_month = s.activity_month
),
cohort_sizes as (
    select cohort_month, count(*) as cohort_size
    from cohorts
    group by 1
),
calendar as (
    select month_start::date as activity_month
    from generate_series(
        (select min(cohort_month) from cohorts),
        (select max(activity_month) from customer_activity),
        interval 1 month
    ) as months(month_start)
),
cohort_grid as (
    select
        s.cohort_month,
        c.activity_month,
        date_diff('month', s.cohort_month, c.activity_month) as cohort_age_month,
        s.cohort_size
    from cohort_sizes s
    cross join calendar c
    where c.activity_month >= s.cohort_month
),
cohort_activity as (
    select
        c.cohort_month,
        a.activity_month,
        count(distinct a.customer_id) as active_customers,
        round(sum(a.order_revenue), 2) as order_revenue,
        round(sum(a.subscription_revenue), 2) as subscription_revenue
    from cohorts c
    join customer_activity a using (customer_id)
    where a.activity_month >= c.cohort_month
    group by 1, 2
)
select
    g.cohort_month,
    g.activity_month,
    g.cohort_age_month,
    g.cohort_size,
    coalesce(a.active_customers, 0) as active_customers,
    round(coalesce(a.active_customers, 0)::double / nullif(g.cohort_size, 0), 12) as retention_rate,
    round(coalesce(a.order_revenue, 0), 2) as order_revenue,
    round(coalesce(a.subscription_revenue, 0), 2) as subscription_revenue,
    round(coalesce(a.order_revenue, 0) + coalesce(a.subscription_revenue, 0), 2) as retained_revenue
from cohort_grid g
left join cohort_activity a
  on g.cohort_month = a.cohort_month
 and g.activity_month = a.activity_month
order by g.cohort_month, g.cohort_age_month
