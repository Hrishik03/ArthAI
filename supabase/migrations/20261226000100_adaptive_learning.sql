alter table public.review_cards add column prompt text;
update public.review_cards set prompt = item_key;
alter table public.review_cards alter column prompt set not null;

create table public.review_rating_receipts (
    user_id uuid not null references auth.users(id) on delete cascade,
    submission_key uuid not null,
    card_id uuid not null references public.review_cards(id) on delete cascade,
    quality smallint not null check (quality between 0 and 5),
    assisted boolean not null,
    result jsonb not null,
    primary key (user_id, submission_key)
);
alter table public.review_rating_receipts enable row level security;
revoke all on public.review_rating_receipts from public, anon, authenticated;
create index review_rating_receipts_card_idx on public.review_rating_receipts(card_id);

create function public.record_reading_lookup(
    p_section uuid, p_revision integer, p_start integer, p_end integer
) returns boolean language plpgsql security definer set search_path = '' as $$
declare
    reader uuid := auth.uid();
    section_row public.sections;
    selection text;
    term text;
begin
    if reader is null then raise insufficient_privilege; end if;
    select * into section_row from public.sections
        where id = p_section and user_id = reader for share;
    if not found then raise sqlstate 'PT404'; end if;
    if p_revision is distinct from section_row.revision then raise sqlstate 'PT409'; end if;
    if p_start is null or p_end is null or p_start < 0 or p_end <= p_start
        or p_end > char_length(section_row.text) or p_end - p_start > 500 then
        raise sqlstate 'PT422';
    end if;
    selection := substring(section_row.text from p_start + 1 for p_end - p_start);
    if btrim(selection) = '' then raise sqlstate 'PT422'; end if;
    if selection ~ '^[A-Za-z]{2,40}$'
        and (p_start = 0 or substring(section_row.text from p_start for 1) !~ '[A-Za-z]')
        and substring(section_row.text from p_end + 1 for 1) !~ '[A-Za-z]' then
        term := lower(selection collate "C");
    end if;
    insert into public.learning_events (
        user_id, section_id, term_or_concept_key, event_type, outcome, rule_version, submission_key
    ) values (
        reader, p_section, coalesce(term, 'selection'), 'lookup',
        jsonb_build_object('revision', p_revision), 'b07-v1', 'lookup:' || gen_random_uuid()
    );
    if term is not null then
        insert into public.mastery (user_id, item_type, item_key, score)
        values (reader, 'vocabulary', term, 40) on conflict do nothing;
        insert into public.review_cards (user_id, item_type, item_key, prompt)
        values (reader, 'vocabulary', term, 'What does “' || term || '” mean?')
        on conflict do nothing;
    end if;
    return true;
end;
$$;

create function public.apply_assessment_learning()
returns trigger language plpgsql security definer set search_path = '' as $$
declare
    assessment public.assessments;
    entry record;
    concept_key text;
    question text;
    suggestion text;
    adjusted text;
    section_count integer;
    strong_count integer;
    weak_count integer;
    words integer;
    mastered integer;
begin
    select * into strict assessment from public.assessments
        where (user_id, id) = (new.user_id, new.assessment_id);
    if not exists (select from public.sections where user_id = new.user_id
        and id = assessment.section_id and revision = assessment.revision for share) then
        raise sqlstate 'PT409' using message = 'Section revision changed';
    end if;
    perform pg_advisory_xact_lock(hashtextextended(new.user_id::text, 0));
    question := assessment.questions -> 0 ->> 'text';
    for entry in
        select (criterion ->> 'concept') as concept, points.value::integer as score
        from jsonb_array_elements(assessment.rubric -> 'criteria') with ordinality as criteria(criterion, ordinal)
        join jsonb_each_text(new.concept_points) as points on points.key = criteria.ordinal::text
        order by criteria.ordinal
    loop
        concept_key := assessment.section_id::text || ':' || assessment.revision || ':'
            || md5(lower(btrim(entry.concept)));
        insert into public.mastery (user_id, item_type, item_key, score)
        values (new.user_id, 'concept', concept_key, 50 * entry.score)
        on conflict (user_id, item_type, item_key) do update
            set score = excluded.score, last_observed_at = now();
        insert into public.review_cards (user_id, item_type, item_key, prompt, due_at)
        values (new.user_id, 'concept', concept_key, question,
            now() + case when entry.score = 2 then interval '1 day' else interval '0 days' end)
        on conflict do nothing;
    end loop;

    select suggested_mode into suggestion from public.profiles where user_id = new.user_id for update;
    -- Retaking a section must not move the reader another step for the same evidence.
    if suggestion is null or exists (
        select from public.attempts old_attempt join public.assessments old_assessment
            on (old_assessment.user_id, old_assessment.id) = (old_attempt.user_id, old_attempt.assessment_id)
        where old_attempt.user_id = new.user_id and old_attempt.id <> new.id
            and old_assessment.section_id = assessment.section_id
            and old_assessment.revision = assessment.revision
    ) then return new; end if;

    with recent_sections as (
        select distinct on (a.section_id) a.section_id, a.revision, t.concept_points, t.created_at, t.id
        from public.attempts t join public.assessments a
            on (a.user_id, a.id) = (t.user_id, t.assessment_id)
        join public.sections s on (s.user_id, s.id, s.revision) = (a.user_id, a.section_id, a.revision)
        where t.user_id = new.user_id
        order by a.section_id, t.created_at desc, t.id desc
    ), latest as (
        select
            (select avg(value::numeric) / 2 from jsonb_each_text(r.concept_points)) as score,
            (select count(*) from public.learning_events e where
                e.user_id = new.user_id and e.section_id = r.section_id
                and e.event_type = 'lookup' and e.outcome ->> 'revision' = r.revision::text) as lookups
        from recent_sections r order by r.created_at desc, r.id desc limit 2
    )
    select count(*), count(*) filter (where score >= 0.8 and lookups <= 1),
        count(*) filter (where score < 0.5 or lookups >= 3)
    into section_count, strong_count, weak_count from latest;
    if section_count <> 2 then return new; end if;

    select count(*), count(*) filter (where score >= 80 and independent_successes >= 2)
        into words, mastered from public.mastery where user_id = new.user_id and item_type = 'vocabulary';
    adjusted := suggestion;
    if strong_count = 2 and words > 0 and mastered * 2 >= words then
        adjusted := case suggestion when 'guided' then 'assisted' else 'independent' end;
    elsif weak_count = 2 then
        adjusted := case suggestion when 'independent' then 'assisted' else 'guided' end;
    end if;
    if adjusted <> suggestion then
        update public.profiles set suggested_mode = adjusted where user_id = new.user_id;
        insert into public.learning_events (
            user_id, section_id, term_or_concept_key, event_type, outcome, rule_version, submission_key
        ) values (new.user_id, assessment.section_id, 'reading_mode', 'adaptation',
            jsonb_build_object('from', suggestion, 'to', adjusted, 'strong_sections', strong_count,
                'weak_sections', weak_count, 'observed_words', words, 'mastered_words', mastered),
            'b07-v1', 'adaptation:' || new.id);
    end if;
    return new;
end;
$$;

create trigger attempts_apply_learning after insert on public.attempts
    for each row execute function public.apply_assessment_learning();

create function public.rate_reading_review(p_card uuid, p_key uuid, p_quality integer, p_assisted boolean)
returns jsonb language plpgsql security definer set search_path = '' as $$
declare
    reader uuid := auth.uid();
    receipt public.review_rating_receipts;
    card public.review_cards;
    result jsonb;
    gap integer;
    next_ease numeric;
begin
    if reader is null then raise insufficient_privilege; end if;
    if p_key is null or p_quality is null or p_quality not between 0 and 5 or p_assisted is null then
        raise sqlstate 'PT422';
    end if;
    perform pg_advisory_xact_lock(hashtextextended(reader::text, 0));
    select * into receipt from public.review_rating_receipts
        where user_id = reader and submission_key = p_key;
    if found then
        if (receipt.card_id, receipt.quality, receipt.assisted) is distinct from (p_card, p_quality, p_assisted) then
            raise sqlstate 'PT409';
        end if;
        return receipt.result;
    end if;
    select * into card from public.review_cards where user_id = reader and id = p_card for update;
    if not found then raise sqlstate 'PT404'; end if;
    if card.due_at > now() then raise sqlstate 'PT409'; end if;

    gap := case when p_quality < 3 or card.repetitions = 0 then 1
        when card.repetitions = 1 then 6
        else least(36500, round(card.interval_days * card.ease))::integer end;
    next_ease := greatest(1.3, card.ease + 0.1 - (5 - p_quality) * (0.08 + (5 - p_quality) * 0.02));
    update public.review_cards set
        repetitions = case when p_quality < 3 then 0 else card.repetitions + 1 end,
        ease = next_ease, interval_days = gap, due_at = now() + make_interval(hours => 24 * gap)
    where id = p_card returning * into card;

    update public.mastery set
        score = greatest(0, least(100, score + case when p_quality < 3 then -15
            when p_assisted then 5 else 20 end)),
        independent_successes = independent_successes + case when p_quality >= 3 and not p_assisted then 1 else 0 end,
        last_observed_at = now()
    where (user_id, item_type, item_key) = (reader, card.item_type, card.item_key);

    result := jsonb_build_object('id', card.id, 'interval_days', card.interval_days,
        'repetitions', card.repetitions, 'ease', card.ease, 'due_at', card.due_at);
    insert into public.review_rating_receipts values (reader, p_key, p_card, p_quality, p_assisted, result);
    return result;
end;
$$;

create function public.reading_dashboard()
returns jsonb language sql stable set search_path = '' as $$
    with trend as (
        select t.created_at, a.section_id,
            round((select avg(value::numeric) * 50 from jsonb_each_text(t.concept_points)), 2) as percentage
        from public.attempts t join public.assessments a
            on (a.user_id, a.id) = (t.user_id, t.assessment_id)
        where t.user_id = (select auth.uid())
        order by t.created_at desc, t.id desc limit 12
    )
    select jsonb_build_object(
        'section_count', (select count(*) from public.sections where user_id = (select auth.uid())),
        'completed_sections', (select count(*) from public.reading_progress
            where user_id = (select auth.uid()) and completed_at is not null),
        'mastered_words', (select count(*) from public.mastery where user_id = (select auth.uid())
            and item_type = 'vocabulary' and score >= 80 and independent_successes >= 2),
        'due_reviews', (select count(*) from public.review_cards where user_id = (select auth.uid()) and due_at <= now()),
        'comprehension_trend', coalesce((select jsonb_agg(to_jsonb(trend) order by created_at)
            from trend where percentage is not null), '[]'::jsonb)
    )
$$;

revoke all on function public.record_reading_lookup(uuid, integer, integer, integer) from public, anon, authenticated;
revoke all on function public.apply_assessment_learning() from public, anon, authenticated;
revoke all on function public.rate_reading_review(uuid, uuid, integer, boolean) from public, anon, authenticated;
revoke all on function public.reading_dashboard() from public, anon, authenticated;
grant execute on function public.record_reading_lookup(uuid, integer, integer, integer) to authenticated;
grant execute on function public.rate_reading_review(uuid, uuid, integer, boolean) to authenticated;
grant execute on function public.reading_dashboard() to authenticated;
