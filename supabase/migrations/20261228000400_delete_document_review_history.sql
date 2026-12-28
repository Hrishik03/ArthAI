-- Replace the function used by the existing BEFORE DELETE trigger.
create or replace function public.remove_document_concepts()
returns trigger language plpgsql security definer set search_path = '' as $$
begin
    perform pg_advisory_xact_lock(hashtextextended(old.user_id::text, 0));

    -- Concept cards and their history cascade from document-specific mastery.
    delete from public.mastery m
    where m.user_id = old.user_id and m.item_type = 'concept'
      and exists (
          select from public.sections s
          where s.user_id = old.user_id and s.document_id = old.id
            and split_part(m.item_key, ':', 1) = s.id::text
      );

    -- Remove history for words linked only to this document. Preserve shared
    -- history, and keep vocabulary mastery and the current review schedule.
    delete from public.review_rating_receipts r
    using public.review_cards c
    where r.user_id = old.user_id and c.user_id = old.user_id
      and c.id = r.card_id and c.item_type = 'vocabulary'
      and exists (
          select from public.learning_events e
          join public.sections s on (s.user_id, s.id) = (e.user_id, e.section_id)
          where e.user_id = old.user_id and s.document_id = old.id
            and e.event_type = 'lookup' and e.term_or_concept_key = c.item_key
      )
      and not exists (
          select from public.learning_events e
          join public.sections s on (s.user_id, s.id) = (e.user_id, e.section_id)
          where e.user_id = old.user_id and s.document_id <> old.id
            and e.event_type = 'lookup' and e.term_or_concept_key = c.item_key
      );
    return old;
end;
$$;
