create or replace function public.apply_assessment_learning()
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
        -- Anchor each current revision to its first graded attempt.
        order by a.section_id, t.created_at asc, t.id asc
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
            'first-attempt-v1', 'adaptation:' || new.id);
    end if;
    return new;
end;
$$;
