grant delete on public.documents to authenticated;

create policy documents_delete_own on public.documents
    for delete to authenticated using (user_id = (select auth.uid()));

-- Concept keys include the section ID. Vocabulary mastery is shared across documents.
create function public.remove_document_concepts()
returns trigger language plpgsql security definer set search_path = '' as $$
begin
    delete from public.mastery m
    where m.user_id = old.user_id and m.item_type = 'concept'
      and exists (
          select from public.sections s
          where s.user_id = old.user_id and s.document_id = old.id
            and split_part(m.item_key, ':', 1) = s.id::text
      );
    return old;
end;
$$;

revoke all on function public.remove_document_concepts() from public, anon, authenticated;

create trigger documents_remove_concepts before delete on public.documents
    for each row execute function public.remove_document_concepts();
