alter table public.review_rating_receipts add column reviewed_at timestamptz;

-- The rating function schedules each card exactly 24 hours per interval day.
update public.review_rating_receipts
set reviewed_at = (result ->> 'due_at')::timestamptz
    - make_interval(hours => 24 * (result ->> 'interval_days')::integer);

alter table public.review_rating_receipts
    alter column reviewed_at set default now(),
    alter column reviewed_at set not null;

create index review_rating_receipts_recent_idx
    on public.review_rating_receipts(user_id, reviewed_at desc, submission_key desc);

create function public.recent_reading_reviews()
returns table (
    prompt text, item_type text, reviewed_at timestamptz,
    quality smallint, assisted boolean, next_due_at timestamptz
)
language sql stable security definer set search_path = '' as $$
    select c.prompt, c.item_type, r.reviewed_at, r.quality, r.assisted,
           (r.result ->> 'due_at')::timestamptz
    from public.review_rating_receipts r
    join public.review_cards c on c.id = r.card_id and c.user_id = r.user_id
    where r.user_id = (select auth.uid())
    order by r.reviewed_at desc, r.submission_key desc
    limit 10
$$;

revoke all on function public.recent_reading_reviews() from public, anon, authenticated;
grant execute on function public.recent_reading_reviews() to authenticated;
