with first_events as (
    select
        c.customer_id,
        c.acquisition_channel,
        min(case when e.event_name = 'visit' then e.event_timestamp end) as visit_ts,
        min(case when e.event_name = 'signup' then e.event_timestamp end) as signup_ts,
        min(case when e.event_name = 'activation' then e.event_timestamp end) as activation_ts,
        min(case when e.event_name = 'trial' then e.event_timestamp end) as trial_ts,
        min(case when e.event_name = 'purchase' then e.event_timestamp end) as purchase_ts
    from customers c
    left join events e using (customer_id)
    group by 1, 2
)
select
    acquisition_channel,
    count(*) filter (where visit_ts is not null) as visitors,
    count(*) filter (where signup_ts > visit_ts) as signups,
    count(*) filter (where activation_ts > signup_ts) as activated_users,
    count(*) filter (where trial_ts > activation_ts) as trial_users,
    count(*) filter (where purchase_ts > trial_ts) as purchasers,
    purchasers::double / nullif(visitors, 0) as visit_to_purchase_rate
from first_events
group by 1
order by acquisition_channel
