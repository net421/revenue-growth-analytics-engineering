-- Funnel analytics example

select
    funnel_step,
    count(distinct user_id) as users,
    count(distinct user_id) * 1.0 / max(count(distinct user_id)) over () as conversion_from_top
from user_events
group by funnel_step
order by funnel_step;
