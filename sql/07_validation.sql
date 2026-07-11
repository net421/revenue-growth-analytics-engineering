select 'event_id_unique' as check_name,
       case when count(*) = count(distinct event_id) then 'PASS' else 'FAIL' end as status
from events
union all
select 'order_id_unique',
       case when count(*) = count(distinct order_id) then 'PASS' else 'FAIL' end
from orders
union all
select 'subscription_id_unique',
       case when count(*) = count(distinct subscription_id) then 'PASS' else 'FAIL' end
from subscriptions
union all
select 'event_customer_references',
       case when count(*) = 0 then 'PASS' else 'FAIL' end
from events e left join customers c using (customer_id)
where c.customer_id is null
union all
select 'order_customer_references',
       case when count(*) = 0 then 'PASS' else 'FAIL' end
from orders o left join customers c using (customer_id)
where c.customer_id is null
union all
select 'revenue_non_negative',
       case when min(revenue) >= 0 then 'PASS' else 'FAIL' end
from orders
union all
select 'funnel_monotonic',
       case when bool_and(users <= coalesce(previous_stage_users, users)) then 'PASS' else 'FAIL' end
from funnel_summary
union all
select 'retention_valid_range',
       case when min(retention_rate) >= 0 and max(retention_rate) <= 1 then 'PASS' else 'FAIL' end
from cohort_retention
union all
select 'grr_valid_range',
       case when min(grr) >= 0 and max(grr) <= 1.000001 then 'PASS' else 'FAIL' end
from subscription_revenue_monthly
where grr is not null
union all
select 'nrr_non_negative',
       case when min(nrr) >= 0 then 'PASS' else 'FAIL' end
from subscription_revenue_monthly
where nrr is not null
union all
select 'mrr_movements_reconcile',
       case when max(abs(movement_reconciliation_delta)) < 0.01 then 'PASS' else 'FAIL' end
from subscription_revenue_monthly
union all
select 'customer_value_reconciles',
       case when abs(
           (select sum(observed_customer_value) from customer_ltv)
           - (select sum(revenue) from orders)
           - (select sum(mrr) from subscription_monthly)
       ) < 0.01 then 'PASS' else 'FAIL' end
