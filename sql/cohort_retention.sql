-- Cohort retention example

with first_seen as (
    select user_id, min(event_date) as cohort_date
    from user_events
    group by 1
),
activity as (
    select
        e.user_id,
        f.cohort_date,
        date_diff('month', f.cohort_date, e.event_date) as months_since_cohort
    from user_events e
    join first_seen f using (user_id)
)
select
    cohort_date,
    months_since_cohort,
    count(distinct user_id) as active_users
from activity
group by 1, 2;
