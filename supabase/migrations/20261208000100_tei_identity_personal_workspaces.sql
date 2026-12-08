-- TEI identity and personal research-workspace foundation.
-- This migration is intentionally additive. It does not alter Supabase Auth,
-- existing market data, or production secrets.

create table if not exists public.user_profiles (
  user_id uuid primary key references auth.users (id) on delete cascade,
  display_name text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint user_profiles_display_name_length
    check (display_name is null or char_length(display_name) between 1 and 120)
);

create table if not exists public.research_workspaces (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references auth.users (id) on delete cascade,
  name text not null,
  slug text not null,
  description text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint research_workspaces_name_length check (char_length(name) between 1 and 120),
  constraint research_workspaces_slug_format check (slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'),
  constraint research_workspaces_owner_slug_unique unique (owner_id, slug)
);

create table if not exists public.research_projects (
  id uuid primary key default gen_random_uuid(),
  workspace_id uuid not null references public.research_workspaces (id) on delete restrict,
  owner_id uuid not null references auth.users (id) on delete cascade,
  title text not null,
  project_type text not null default 'investment_research',
  status text not null default 'draft',
  description text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint research_projects_title_length check (char_length(title) between 1 and 200),
  constraint research_projects_type_check check (
    project_type in ('investment_research', 'issuer_analysis', 'valuation', 'portfolio', 'academic_research', 'other')
  ),
  constraint research_projects_status_check check (status in ('draft', 'active', 'archived')),
  constraint research_projects_id_owner_unique unique (id, owner_id)
);

create table if not exists public.research_project_revisions (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null,
  owner_id uuid not null references auth.users (id) on delete cascade,
  revision_number integer not null,
  content jsonb not null,
  change_summary text,
  created_at timestamptz not null default now(),
  constraint research_project_revisions_number_positive check (revision_number > 0),
  constraint research_project_revisions_content_object check (jsonb_typeof(content) = 'object'),
  constraint research_project_revisions_project_revision_unique unique (project_id, revision_number),
  constraint research_project_revisions_project_owner_fk
    foreign key (project_id, owner_id)
    references public.research_projects (id, owner_id)
    on delete restrict
);

create table if not exists public.research_audit_events (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null references auth.users (id) on delete cascade,
  workspace_id uuid references public.research_workspaces (id) on delete restrict,
  project_id uuid,
  event_type text not null,
  entity_type text not null,
  entity_id uuid,
  event_payload jsonb not null default '{}'::jsonb,
  request_id text,
  created_at timestamptz not null default now(),
  constraint research_audit_events_type_length check (char_length(event_type) between 1 and 100),
  constraint research_audit_events_entity_length check (char_length(entity_type) between 1 and 100),
  constraint research_audit_events_payload_object check (jsonb_typeof(event_payload) = 'object'),
  constraint research_audit_events_project_owner_fk
    foreign key (project_id, owner_id)
    references public.research_projects (id, owner_id)
    on delete restrict
);

create index if not exists research_workspaces_owner_updated_idx
  on public.research_workspaces (owner_id, updated_at desc);
create index if not exists research_projects_owner_updated_idx
  on public.research_projects (owner_id, updated_at desc);
create index if not exists research_projects_workspace_updated_idx
  on public.research_projects (workspace_id, updated_at desc);
create index if not exists research_project_revisions_project_created_idx
  on public.research_project_revisions (project_id, created_at desc);
create index if not exists research_audit_events_owner_created_idx
  on public.research_audit_events (owner_id, created_at desc);
create index if not exists research_audit_events_project_created_idx
  on public.research_audit_events (project_id, created_at desc)
  where project_id is not null;

alter table public.user_profiles enable row level security;
alter table public.research_workspaces enable row level security;
alter table public.research_projects enable row level security;
alter table public.research_project_revisions enable row level security;
alter table public.research_audit_events enable row level security;

-- Profiles contain presentation data only; authorization roles are not stored
-- in user-editable profile fields or user_metadata.
create policy "profiles_select_own"
  on public.user_profiles for select to authenticated
  using ((select auth.uid()) = user_id);
create policy "profiles_insert_own"
  on public.user_profiles for insert to authenticated
  with check ((select auth.uid()) = user_id);
create policy "profiles_update_own"
  on public.user_profiles for update to authenticated
  using ((select auth.uid()) = user_id)
  with check ((select auth.uid()) = user_id);

create policy "workspaces_select_own"
  on public.research_workspaces for select to authenticated
  using ((select auth.uid()) = owner_id);
create policy "workspaces_insert_own"
  on public.research_workspaces for insert to authenticated
  with check ((select auth.uid()) = owner_id);
create policy "workspaces_update_own"
  on public.research_workspaces for update to authenticated
  using ((select auth.uid()) = owner_id)
  with check ((select auth.uid()) = owner_id);
create policy "workspaces_delete_own"
  on public.research_workspaces for delete to authenticated
  using ((select auth.uid()) = owner_id);

create policy "projects_select_own"
  on public.research_projects for select to authenticated
  using (
    (select auth.uid()) = owner_id
    and exists (
      select 1 from public.research_workspaces w
      where w.id = workspace_id and w.owner_id = (select auth.uid())
    )
  );
create policy "projects_insert_own"
  on public.research_projects for insert to authenticated
  with check (
    (select auth.uid()) = owner_id
    and exists (
      select 1 from public.research_workspaces w
      where w.id = workspace_id and w.owner_id = (select auth.uid())
    )
  );
create policy "projects_update_own"
  on public.research_projects for update to authenticated
  using (
    (select auth.uid()) = owner_id
    and exists (
      select 1 from public.research_workspaces w
      where w.id = workspace_id and w.owner_id = (select auth.uid())
    )
  )
  with check (
    (select auth.uid()) = owner_id
    and exists (
      select 1 from public.research_workspaces w
      where w.id = workspace_id and w.owner_id = (select auth.uid())
    )
  );
create policy "projects_delete_own"
  on public.research_projects for delete to authenticated
  using ((select auth.uid()) = owner_id);

-- Revisions are append-only: authenticated clients can read and add revisions,
-- but cannot update or delete existing revision records.
create policy "project_revisions_select_own"
  on public.research_project_revisions for select to authenticated
  using ((select auth.uid()) = owner_id);
create policy "project_revisions_insert_own"
  on public.research_project_revisions for insert to authenticated
  with check (
    (select auth.uid()) = owner_id
    and exists (
      select 1 from public.research_projects p
      where p.id = project_id and p.owner_id = (select auth.uid())
    )
  );

-- Audit events are readable by their owner but are intentionally not writable
-- by browser clients. Trusted server-side services will append them later.
create policy "research_audit_events_select_own"
  on public.research_audit_events for select to authenticated
  using ((select auth.uid()) = owner_id);

-- The Data API requires explicit grants in addition to RLS. No anonymous
-- access is granted. The audit table has SELECT only for authenticated users.
revoke all on public.user_profiles from anon, authenticated;
revoke all on public.research_workspaces from anon, authenticated;
revoke all on public.research_projects from anon, authenticated;
revoke all on public.research_project_revisions from anon, authenticated;
revoke all on public.research_audit_events from anon, authenticated;

grant select, insert, update on public.user_profiles to authenticated;
grant select, insert, update, delete on public.research_workspaces to authenticated;
grant select, insert, update, delete on public.research_projects to authenticated;
grant select, insert on public.research_project_revisions to authenticated;
grant select on public.research_audit_events to authenticated;
