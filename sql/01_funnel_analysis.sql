with first_events as (
    select customer_id,
      min(case when event_name='visit' then event_timestamp end) as visit_ts,
      min(case when event_name='signup' then event_timestamp end) as signup_ts,
      min(case when event_name='activation' then event_timestamp end) as activation_ts,
      min(case when event_name='trial' then event_timestamp end) as trial_ts,
      min(case when event_name='purchase' then event_timestamp end) as purchase_ts,
      min(case when event_name='repeat_purchase' then event_timestamp end) as repeat_purchase_ts
    from events group by 1
), qualified as (
    select customer_id,
      visit_ts is not null as reached_visit,
      signup_ts>visit_ts as reached_signup,
      activation_ts>signup_ts as reached_activation,
      trial_ts>activation_ts as reached_trial,
      purchase_ts>trial_ts as reached_purchase,
      repeat_purchase_ts>purchase_ts as reached_repeat_purchase
    from first_events
), stage_counts as (
    select 1 as stage_order,'visit' as stage,count(*) filter(where reached_visit) as users from qualified
    union all select 2,'signup',count(*) filter(where reached_signup) from qualified
    union all select 3,'activation',count(*) filter(where reached_activation) from qualified
    union all select 4,'trial',count(*) filter(where reached_trial) from qualified
    union all select 5,'purchase',count(*) filter(where reached_purchase) from qualified
    union all select 6,'repeat_purchase',count(*) filter(where reached_repeat_purchase) from qualified
)
select stage_order,stage,users,
  lag(users) over(order by stage_order) as previous_stage_users,
  users::double/nullif(lag(users) over(order by stage_order),0) as conversion_from_previous,
  users::double/nullif(first_value(users) over(order by stage_order),0) as conversion_from_top
from stage_counts order by stage_order
