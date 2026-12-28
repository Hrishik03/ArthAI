create function public.document_learning(p_document uuid)
returns jsonb language plpgsql stable security definer set search_path = '' as $$
declare
    reader uuid := auth.uid();
begin
    if not exists (
        select from public.documents d
        where d.id = p_document and d.user_id = reader and d.import_state = 'ready'
    ) then
        raise sqlstate 'PT404';
    end if;

    return (
        with sections as (
            select s.id from public.sections s where s.user_id = reader and s.document_id = p_document
        ), terms as (
            select distinct e.term_or_concept_key as key
            from public.learning_events e join sections s on s.id = e.section_id
            where e.user_id = reader and e.event_type = 'lookup'
        ), cards as (
            select c.* from public.review_cards c where c.user_id = reader and (
                (c.item_type = 'concept' and exists (
                    select from sections s where s.id::text = split_part(c.item_key, ':', 1)
                )) or (c.item_type = 'vocabulary' and c.item_key in (select key from terms))
            )
        ), trend as (
            select t.created_at, a.section_id,
                round((select avg(value::numeric) * 50 from jsonb_each_text(t.concept_points)), 2) as percentage
            from public.attempts t
            join public.assessments a on (a.user_id, a.id) = (t.user_id, t.assessment_id)
            join sections s on s.id = a.section_id
            where t.user_id = reader
            order by t.created_at desc, t.id desc limit 12
        ), history as (
            select c.prompt, c.item_type, r.reviewed_at, r.quality, r.assisted,
                (r.result ->> 'due_at')::timestamptz as next_due_at, r.submission_key
            from public.review_rating_receipts r join cards c on c.id = r.card_id
            where r.user_id = reader
            order by r.reviewed_at desc, r.submission_key desc limit 10
        )
        select jsonb_build_object(
            'dashboard', jsonb_build_object(
                'section_count', (select count(*) from sections),
                'completed_sections', (select count(*) from public.reading_progress p join sections s
                    on s.id = p.section_id where p.user_id = reader and p.completed_at is not null),
                'mastered_words', (select count(*) from public.mastery m where m.user_id = reader
                    and m.item_type = 'vocabulary' and m.score >= 80 and m.independent_successes >= 2
                    and m.item_key in (select key from terms)),
                'due_reviews', (select count(*) from cards where due_at <= now()),
                'comprehension_trend', coalesce((select jsonb_agg(to_jsonb(t) order by t.created_at)
                    from trend t where t.percentage is not null), '[]'::jsonb)
            ),
            'cards', coalesce((select jsonb_agg(jsonb_build_object(
                'id', c.id, 'item_type', c.item_type, 'prompt', c.prompt, 'due_at', c.due_at
            ) order by c.due_at, c.id) from cards c where c.due_at <= now()), '[]'::jsonb),
            'next_due', (select min(due_at) from cards where due_at > now()),
            'history', coalesce((select jsonb_agg(to_jsonb(h) - 'submission_key'
                order by h.reviewed_at desc, h.submission_key desc) from history h), '[]'::jsonb)
        )
    );
end;
$$;

revoke all on function public.document_learning(uuid) from public, anon, authenticated;
grant execute on function public.document_learning(uuid) to authenticated;
