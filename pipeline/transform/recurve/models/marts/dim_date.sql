select
    cast(strftime(cast(date_spine.date_day as date), '%Y%m%d') as integer) as date_key,
    cast(date_spine.date_day as date) as date_day,
    cast(date_trunc('month', date_spine.date_day) as date) as month_start,
    cast(date_trunc('quarter', date_spine.date_day) as date) as quarter_start,
    extract(year from date_spine.date_day) as calendar_year,
    extract(month from date_spine.date_day) as month_number,
    extract(day from date_spine.date_day) as day_number
from generate_series(
    date '2024-01-01',
    date '2026-06-30',
    interval '1 day'
) as date_spine (date_day)
