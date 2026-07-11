with monthly as (
    select cast(month_start as date) as metric_month, customer_id, sum(mrr) as mrr
    from subscription_monthly
    group by 1, 2
),
bounds as (
    select max(metric_month) as max_month from monthly
),
keys as (
    select metric_month, customer_id from monthly
    union
    select (metric_month + interval 1 month)::date as metric_month, customer_id
    from monthly, bounds
    where (metric_month + interval 1 month)::date <= max_month
),
paired as (
    select
        k.metric_month,
        k.customer_id,
        coalesce(prev.mrr, 0) as beginning_mrr,
        coalesce(curr.mrr, 0) as ending_mrr
    from keys k
    left join monthly curr
      on curr.metric_month = k.metric_month
     and curr.customer_id = k.customer_id
    left join monthly prev
      on prev.metric_month = (k.metric_month - interval 1 month)::date
     and prev.customer_id = k.customer_id
),
movements as (
    select
        metric_month,
        customer_id,
        beginning_mrr,
        ending_mrr,
        case when beginning_mrr = 0 and ending_mrr > 0 then ending_mrr else 0 end as new_mrr,
        case when beginning_mrr > 0 and ending_mrr > beginning_mrr
             then ending_mrr - beginning_mrr else 0 end as expansion_mrr,
        case when beginning_mrr > ending_mrr and ending_mrr > 0
             then beginning_mrr - ending_mrr else 0 end as contraction_mrr,
        case when beginning_mrr > 0 and ending_mrr = 0 then beginning_mrr else 0 end as churned_mrr
    from paired
),
monthly_summary as (
    select
        metric_month as month_start,
        round(sum(beginning_mrr), 2) as beginning_mrr,
        round(sum(new_mrr), 2) as new_mrr,
        round(sum(expansion_mrr), 2) as expansion_mrr,
        round(sum(contraction_mrr), 2) as contraction_mrr,
        round(sum(churned_mrr), 2) as churned_mrr,
        round(sum(ending_mrr), 2) as ending_mrr
    from movements
    group by 1
)
select
    month_start,
    beginning_mrr,
    new_mrr,
    expansion_mrr,
    contraction_mrr,
    churned_mrr,
    ending_mrr,
    round(ending_mrr * 12, 2) as ending_arr,
    round((beginning_mrr - contraction_mrr - churned_mrr) / nullif(beginning_mrr, 0), 12) as grr,
    round((beginning_mrr + expansion_mrr - contraction_mrr - churned_mrr) / nullif(beginning_mrr, 0), 12) as nrr,
    round(beginning_mrr + new_mrr + expansion_mrr - contraction_mrr - churned_mrr - ending_mrr, 2)
        as movement_reconciliation_delta
from monthly_summary
order by month_start
