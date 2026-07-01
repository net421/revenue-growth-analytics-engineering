-- Revenue growth funnel analytics pattern.
-- Portfolio lab example using synthetic product events, not production data.
-- Table assumed: user_events(event_id, user_id, event_date, acquisition_channel, account_segment, event_name, funnel_step, revenue_amount)

with funnel_steps as (
    select 1 as step_number, 'visit' as funnel_step
    union all select 2, 'signup'
    union all select 3, 'activation'
    union all select 4, 'trial'
    union all select 5, 'paid'
),

first_step_events as (
    select
        user_id,
        acquisition_channel,
        account_segment,
        funnel_step,
        min(cast(event_date as date)) as first_step_date
    from user_events
    where funnel_step in ('visit', 'signup', 'activation', 'trial', 'paid')
    group by 1, 2, 3, 4
),

step_counts as (
    select
        steps.step_number,
        steps.funnel_step,
        count(distinct events.user_id) as users
    from funnel_steps as steps
    left join first_step_events as events
        on steps.funnel_step = events.funnel_step
    group by 1, 2
),

funnel_rates as (
    select
        step_number,
        funnel_step,
        users,
        lag(users) over (order by step_number) as prior_step_users,
        first_value(users) over (order by step_number) as top_step_users
    from step_counts
)

select
    step_number,
    funnel_step,
    users,
    users * 1.0 / nullif(prior_step_users, 0) as conversion_from_prior_step,
    users * 1.0 / nullif(top_step_users, 0) as conversion_from_top
from funnel_rates
order by step_number;

-- Channel-level funnel diagnostic.
with first_step_events as (
    select
        user_id,
        acquisition_channel,
        funnel_step,
        min(cast(event_date as date)) as first_step_date
    from user_events
    where funnel_step in ('visit', 'signup', 'activation', 'trial', 'paid')
    group by 1, 2, 3
),
channel_rollup as (
    select
        acquisition_channel,
        count(distinct case when funnel_step = 'visit' then user_id end) as visitors,
        count(distinct case when funnel_step = 'signup' then user_id end) as signups,
        count(distinct case when funnel_step = 'activation' then user_id end) as activated_users,
        count(distinct case when funnel_step = 'trial' then user_id end) as trials,
        count(distinct case when funnel_step = 'paid' then user_id end) as paid_customers
    from first_step_events
    group by 1
)
select
    acquisition_channel,
    visitors,
    signups,
    activated_users,
    trials,
    paid_customers,
    signups * 1.0 / nullif(visitors, 0) as visitor_to_signup_rate,
    paid_customers * 1.0 / nullif(visitors, 0) as visitor_to_paid_rate
from channel_rollup
order by visitor_to_paid_rate desc;

-- Validation queries should return zero rows before dashboard consumption.

-- 1. Event grain should be unique.
select event_id, count(*) as row_count
from user_events
group by 1
having count(*) > 1;

-- 2. Funnel steps should come from the approved ordered set or be blank for non-funnel activity.
select *
from user_events
where coalesce(funnel_step, '') <> ''
    and funnel_step not in ('visit', 'signup', 'activation', 'trial', 'paid');

-- 3. Revenue should be non-negative and only appear on revenue-bearing events.
select *
from user_events
where revenue_amount < 0
    or (
        revenue_amount > 0
        and event_name not in ('paid_conversion', 'product_active', 'expansion')
    );
