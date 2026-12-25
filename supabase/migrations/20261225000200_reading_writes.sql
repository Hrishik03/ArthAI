-- Each operation derives its owner from the caller's Supabase session.
alter table public.reading_progress add column updated_at timestamptz not null default now();

create function public.save_reading_profile(p_language text, p_proficiency text, p_override text)
returns jsonb language plpgsql security definer set search_path = '' as $$
declare
    owner_id uuid := auth.uid();
    saved public.profiles;
begin
    if owner_id is null then raise insufficient_privilege; end if;
    if p_language is null or p_language !~ '^[a-z]{2,3}-[A-Z]{2}$' then
        raise invalid_parameter_value;
    end if;
    insert into public.profiles (user_id, language, proficiency, suggested_mode, override_mode)
    values (owner_id, p_language, p_proficiency,
        case p_proficiency when 'beginner' then 'guided'
            when 'intermediate' then 'assisted' else 'independent' end, p_override)
    on conflict (user_id) do update set language = excluded.language,
        proficiency = excluded.proficiency, override_mode = excluded.override_mode
    returning * into saved;
    return to_jsonb(saved) - 'user_id';
end;
$$;

create function public.import_reading_document(
    p_id uuid, p_title text, p_source text, p_sections text[]
) returns jsonb language plpgsql security definer set search_path = '' as $$
declare
    owner_id uuid := auth.uid();
    object_key text;
begin
    if owner_id is null then raise insufficient_privilege; end if;
    if p_id is null or p_title is null or char_length(p_title) > 200
        or coalesce(cardinality(p_sections), 0) not between 1 and 150
        or exists (select from unnest(p_sections) s where s is null or btrim(s) = '')
        or (select sum(char_length(s)) from unnest(p_sections) s) > 200000 then
        raise invalid_parameter_value;
    end if;
    if p_source = 'pdf' then
        object_key := owner_id::text || '/' || p_id::text || '.pdf';
        if not exists (select from storage.objects
            where bucket_id = 'arthai-documents' and name = object_key) then
            raise invalid_parameter_value;
        end if;
    end if;
    insert into public.documents (id, user_id, title, source_type, private_object_path, import_state)
    values (p_id, owner_id, p_title, p_source, object_key, 'ready');
    insert into public.sections (user_id, document_id, ordinal, text)
    select owner_id, p_id, position - 1, body
    from unnest(p_sections) with ordinality as parts(body, position);
    return jsonb_build_object('id', p_id, 'section_count', cardinality(p_sections));
end;
$$;

create function public.save_reading_progress(
    p_section uuid, p_revision integer, p_offset integer, p_completed boolean
) returns jsonb language plpgsql security definer set search_path = '' as $$
declare
    owner_id uuid := auth.uid();
    current_section public.sections;
    saved public.reading_progress;
begin
    if owner_id is null then raise insufficient_privilege; end if;
    select * into current_section from public.sections
        where id = p_section and user_id = owner_id for share;
    if not found then raise sqlstate 'PT404' using message = 'Section not found'; end if;
    if p_revision is distinct from current_section.revision then
        raise sqlstate 'PT409' using message = 'Section revision changed';
    end if;
    if p_offset is null or p_offset < 0 or p_offset > char_length(current_section.text)
        or p_completed is null then
        raise sqlstate 'PT422' using message = 'Invalid reading offset or completion';
    end if;
    insert into public.reading_progress (user_id, section_id, resume_offset, completed_at)
    values (owner_id, p_section, p_offset, case when p_completed then now() end)
    on conflict (user_id, section_id) do update set resume_offset = excluded.resume_offset,
        updated_at = now(),
        completed_at = case when p_completed
            then coalesce(reading_progress.completed_at, excluded.completed_at) end
    returning * into saved;
    return to_jsonb(saved) - 'user_id';
end;
$$;

revoke all on function public.save_reading_profile(text, text, text) from public, anon, authenticated;
revoke all on function public.import_reading_document(uuid, text, text, text[]) from public, anon, authenticated;
revoke all on function public.save_reading_progress(uuid, integer, integer, boolean) from public, anon, authenticated;
grant execute on function public.save_reading_profile(text, text, text) to authenticated;
grant execute on function public.import_reading_document(uuid, text, text, text[]) to authenticated;
grant execute on function public.save_reading_progress(uuid, integer, integer, boolean) to authenticated;

create function public.reading_resume(p_documents uuid[])
returns table(document_id uuid, section_id uuid)
language sql stable set search_path = '' as $$
    select distinct on (s.document_id) s.document_id, p.section_id
    from public.reading_progress p
    join public.sections s on (s.user_id, s.id) = (p.user_id, p.section_id)
    where p.user_id = (select auth.uid()) and s.document_id = any(p_documents)
    order by s.document_id, p.updated_at desc, p.section_id
$$;
revoke all on function public.reading_resume(uuid[]) from public, anon, authenticated;
grant execute on function public.reading_resume(uuid[]) to authenticated;
