-- Cohort retention and churn-risk pattern.
-- Portfolio lab example using synthetic product events, not production data.
-- Table assumed: user_events(event_id, user_id, event_date, acquisition_channel, account_segment, event_name, funnel_step, revenue_amount)

with first_signup as (
    select
        user_id,
        min(cast(event_date as date)) as signup_date,
        date_trunc('month', min(cast(event_date as date))) as signup_cohort_month
    from user_events
    where event_name = 'signup'
    group by 1
),

cohort_sizes as (
    select
        signup_cohort_month,
        count(distinct user_id) as cohort_users
    from first_signup
    group by 1
),

active_events as (
    select
        events.user_id,
        signups.signup_cohort_month,
        date_trunc('month', cast(events.event_date as date)) as activity_month,
        datediff(month, signups.signup_cohort_month, date_trunc('month', cast(events.event_date as date))) as months_since_signup,
        sum(events.revenue_amount) as revenue_amount
    from user_events as events
    join first_signup as signups
        on events.user_id = signups.user_id
    where events.event_name in ('activation', 'trial_started', 'paid_conversion', 'product_active', 'expansion')
    group by 1, 2, 3, 4
),

retention as (
    select
        active_events.signup_cohort_month,
        active_events.months_since_signup,
        count(distinct active_events.user_id) as active_users,
        sum(active_events.revenue_amount) as retained_revenue
    from active_events
    group by 1, 2
)

select
    retention.signup_cohort_month,
    retention.months_since_signup,
    cohort_sizes.cohort_users,
    retention.active_users,
    retention.active_users * 1.0 / nullif(cohort_sizes.cohort_users, 0) as logo_retention_rate,
    retention.retained_revenue
from retention
join cohort_sizes
    on retention.signup_cohort_month = cohort_sizes.signup_cohort_month
where retention.months_since_signup >= 0
order by 1, 2;

-- Customer segmentation and churn-risk view.
with user_rollup as (
    select
        user_id,
        min(case when event_name = 'signup' then cast(event_date as date) end) as signup_date,
        min(case when event_name = 'paid_conversion' then cast(event_date as date) end) as paid_conversion_date,
        max(case when event_name in ('activation', 'trial_started', 'paid_conversion', 'product_active', 'expansion') then cast(event_date as date) end) as last_active_date,
        max(acquisition_channel) as acquisition_channel,
        max(account_segment) as account_segment,
        sum(revenue_amount) as lifetime_revenue
    from user_events
    group by 1
)
select
    user_id,
    acquisition_channel,
    account_segment,
    signup_date,
    paid_conversion_date,
    last_active_date,
    lifetime_revenue,
    case
        when lifetime_revenue >= 1000 then 'high_value'
        when lifetime_revenue > 0 then 'paid'
        when signup_date is not null then 'activated_or_prospect'
        else 'visitor_only'
    end as revenue_segment,
    case
        when paid_conversion_date is null then 'not_paid'
        when datediff(day, last_active_date, cast('2026-04-30' as date)) > 45 then 'churn_risk'
        else 'active_paid'
    end as lifecycle_status
from user_rollup;

-- Validation query: paid conversion should not occur before signup or trial when those steps exist.
with step_dates as (
    select
        user_id,
        min(case when funnel_step = 'visit' then cast(event_date as date) end) as visit_date,
        min(case when funnel_step = 'signup' then cast(event_date as date) end) as signup_date,
        min(case when funnel_step = 'activation' then cast(event_date as date) end) as activation_date,
        min(case when funnel_step = 'trial' then cast(event_date as date) end) as trial_date,
        min(case when funnel_step = 'paid' then cast(event_date as date) end) as paid_date
    from user_events
    group by 1
)
select *
from step_dates
where (signup_date is not null and visit_date is not null and signup_date < visit_date)
    or (activation_date is not null and signup_date is not null and activation_date < signup_date)
    or (trial_date is not null and activation_date is not null and trial_date < activation_date)
    or (paid_date is not null and trial_date is not null and paid_date < trial_date);
