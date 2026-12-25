create table public.profiles (
    user_id uuid primary key references auth.users(id) on delete cascade,
    language text not null check (btrim(language) <> ''),
    proficiency text not null check (proficiency in ('beginner','intermediate','advanced')),
    suggested_mode text not null default 'guided' check (suggested_mode in ('guided','assisted','independent')),
    override_mode text check (override_mode in ('guided','assisted','independent'))
);

create table public.documents (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users(id) on delete cascade,
    title text not null check (btrim(title) <> ''),
    source_type text not null check (source_type in ('pdf','paste')),
    private_object_path text unique,
    import_state text not null default 'pending' check (import_state in ('pending','ready','failed')),
    created_at timestamptz not null default now(),
    unique (user_id, id),
    check ((source_type = 'paste' and private_object_path is null)
        or (source_type = 'pdf' and private_object_path is not null
            and private_object_path = user_id::text || '/' || id::text || '.pdf'))
);

create table public.sections (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null,
    document_id uuid not null,
    ordinal integer not null check (ordinal >= 0),
    text text not null check (btrim(text) <> ''),
    revision integer not null default 1 check (revision > 0),
    unique (user_id, id),
    unique (document_id, ordinal),
    foreign key (user_id, document_id) references public.documents(user_id, id) on delete cascade
);

create table public.reading_progress (
    user_id uuid not null,
    section_id uuid not null,
    resume_offset integer not null default 0 check (resume_offset >= 0),
    completed_at timestamptz,
    primary key (user_id, section_id),
    foreign key (user_id, section_id) references public.sections(user_id, id) on delete cascade
);

create table public.learning_events (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null,
    section_id uuid not null,
    term_or_concept_key text not null,
    event_type text not null,
    outcome jsonb not null,
    rule_version text not null,
    created_at timestamptz not null default now(),
    submission_key text not null,
    unique (user_id, submission_key),
    foreign key (user_id, section_id) references public.sections(user_id, id) on delete cascade
);

create table public.assessments (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null,
    section_id uuid not null,
    revision integer not null check (revision > 0),
    questions jsonb not null check (jsonb_typeof(questions) = 'array'),
    rubric jsonb not null check (jsonb_typeof(rubric) = 'object'),
    unique (user_id, id),
    foreign key (user_id, section_id) references public.sections(user_id, id) on delete cascade
);

create table public.attempts (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null,
    assessment_id uuid not null,
    answer_language text not null,
    confirmed_text text not null check (btrim(confirmed_text) <> ''),
    concept_points jsonb not null check (jsonb_typeof(concept_points) = 'object'),
    feedback text not null,
    submission_key text not null,
    created_at timestamptz not null default now(),
    unique (user_id, submission_key),
    foreign key (user_id, assessment_id) references public.assessments(user_id, id) on delete cascade
);

create table public.mastery (
    user_id uuid not null references auth.users(id) on delete cascade,
    item_type text not null check (item_type in ('vocabulary','concept')),
    item_key text not null,
    score integer not null check (score between 0 and 100),
    independent_successes integer not null default 0 check (independent_successes >= 0),
    last_observed_at timestamptz not null default now(),
    primary key (user_id, item_type, item_key)
);

create table public.review_cards (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null,
    item_type text not null,
    item_key text not null,
    repetitions integer not null default 0 check (repetitions >= 0),
    ease numeric not null default 2.5 check (ease >= 1.3),
    interval_days integer not null default 0 check (interval_days >= 0),
    due_at timestamptz not null default now(),
    unique (user_id, item_type, item_key),
    foreign key (user_id, item_type, item_key)
        references public.mastery(user_id, item_type, item_key) on delete cascade
);

create index sections_owner_document_idx on public.sections(user_id, document_id);
create index learning_events_owner_section_idx on public.learning_events(user_id, section_id);
create index assessments_owner_section_idx on public.assessments(user_id, section_id);
create index attempts_owner_assessment_idx on public.attempts(user_id, assessment_id);
create index review_cards_owner_due_idx on public.review_cards(user_id, due_at);

-- Clients can read their own data. Backend write paths will enforce the learning rules.

alter table public.profiles enable row level security;
revoke all on public.profiles from public, anon, authenticated;
grant select, insert, update, delete on public.profiles to service_role;
grant select on public.profiles to authenticated;
create policy profiles_read_own on public.profiles
    for select to authenticated using (user_id = (select auth.uid()));

alter table public.documents enable row level security;
revoke all on public.documents from public, anon, authenticated;
grant select, insert, update, delete on public.documents to service_role;
grant select on public.documents to authenticated;
create policy documents_read_own on public.documents
    for select to authenticated using (user_id = (select auth.uid()));

alter table public.sections enable row level security;
revoke all on public.sections from public, anon, authenticated;
grant select, insert, update, delete on public.sections to service_role;
grant select on public.sections to authenticated;
create policy sections_read_own on public.sections
    for select to authenticated using (user_id = (select auth.uid()));

alter table public.reading_progress enable row level security;
revoke all on public.reading_progress from public, anon, authenticated;
grant select, insert, update, delete on public.reading_progress to service_role;
grant select on public.reading_progress to authenticated;
create policy reading_progress_read_own on public.reading_progress
    for select to authenticated using (user_id = (select auth.uid()));

alter table public.learning_events enable row level security;
revoke all on public.learning_events from public, anon, authenticated;
grant select, insert, update, delete on public.learning_events to service_role;
grant select on public.learning_events to authenticated;
create policy learning_events_read_own on public.learning_events
    for select to authenticated using (user_id = (select auth.uid()));

alter table public.assessments enable row level security;
revoke all on public.assessments from public, anon, authenticated;
grant select, insert, update, delete on public.assessments to service_role;
grant select (id, user_id, section_id, revision, questions) on public.assessments to authenticated;
create policy assessments_read_own on public.assessments
    for select to authenticated using (user_id = (select auth.uid()));

alter table public.attempts enable row level security;
revoke all on public.attempts from public, anon, authenticated;
grant select, insert, update, delete on public.attempts to service_role;
grant select on public.attempts to authenticated;
create policy attempts_read_own on public.attempts
    for select to authenticated using (user_id = (select auth.uid()));

alter table public.mastery enable row level security;
revoke all on public.mastery from public, anon, authenticated;
grant select, insert, update, delete on public.mastery to service_role;
grant select on public.mastery to authenticated;
create policy mastery_read_own on public.mastery
    for select to authenticated using (user_id = (select auth.uid()));

alter table public.review_cards enable row level security;
revoke all on public.review_cards from public, anon, authenticated;
grant select, insert, update, delete on public.review_cards to service_role;
grant select on public.review_cards to authenticated;
create policy review_cards_read_own on public.review_cards
    for select to authenticated using (user_id = (select auth.uid()));

-- Upload through the Storage API. PDF objects are immutable and owner-scoped.
insert into storage.buckets (id, name, public, allowed_mime_types)
values ('arthai-documents', 'arthai-documents', false, array['application/pdf']);

create policy arthai_pdf_read on storage.objects
    for select to authenticated
    using (bucket_id = 'arthai-documents' and (storage.foldername(name))[1] = (select auth.uid())::text);

create policy arthai_pdf_upload on storage.objects
    for insert to authenticated
    with check (
        bucket_id = 'arthai-documents'
        and (storage.foldername(name))[1] = (select auth.uid())::text
        and name ~ '^[0-9a-f-]{36}/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}[.]pdf$'
    );

create policy arthai_pdf_delete on storage.objects
    for delete to authenticated
    using (bucket_id = 'arthai-documents' and (storage.foldername(name))[1] = (select auth.uid())::text);
