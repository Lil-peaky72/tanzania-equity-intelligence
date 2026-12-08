\set ON_ERROR_STOP on

-- Minimal Supabase-compatible auth surface for an isolated PostgreSQL test.
CREATE ROLE anon NOLOGIN;
CREATE ROLE authenticated NOLOGIN;
CREATE SCHEMA auth;
CREATE TABLE auth.users (id uuid PRIMARY KEY);
CREATE FUNCTION auth.uid() RETURNS uuid
LANGUAGE sql STABLE
AS $auth$
  SELECT nullif(current_setting('request.jwt.claim.sub', true), '')::uuid
$auth$;
GRANT USAGE ON SCHEMA auth TO authenticated;
GRANT EXECUTE ON FUNCTION auth.uid() TO authenticated;

INSERT INTO auth.users (id) VALUES
  ('aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa'),
  ('bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb');

\i supabase/migrations/20261208000100_tei_identity_personal_workspaces.sql

-- User A creates a private workspace, project, and immutable revision.
SET ROLE authenticated;
SELECT set_config('request.jwt.claim.sub', 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa', false);
INSERT INTO public.user_profiles (user_id, display_name)
VALUES ('aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa', 'User A');
INSERT INTO public.research_workspaces (id, owner_id, name, slug)
VALUES (
  'cccccccc-cccc-4ccc-8ccc-cccccccccccc',
  'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
  'Private workspace',
  'private-workspace'
);
INSERT INTO public.research_projects (id, workspace_id, owner_id, title)
VALUES (
  'dddddddd-dddd-4ddd-8ddd-dddddddddddd',
  'cccccccc-cccc-4ccc-8ccc-cccccccccccc',
  'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
  'Private project'
);
INSERT INTO public.research_project_revisions (project_id, owner_id, revision_number, content)
VALUES (
  'dddddddd-dddd-4ddd-8ddd-dddddddddddd',
  'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa',
  1,
  '{"version":1}'
);
DO $test$
BEGIN
  BEGIN
    UPDATE public.research_workspaces
    SET owner_id = 'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb'
    WHERE id = 'cccccccc-cccc-4ccc-8ccc-cccccccccccc';
    RAISE EXCEPTION 'workspace ownership reassignment unexpectedly succeeded';
  EXCEPTION WHEN insufficient_privilege THEN
    NULL;
  END;
END
$test$;

-- User B cannot read A's rows, forge ownership, or attach a project to A's workspace.
RESET ROLE;
SET ROLE authenticated;
SELECT set_config('request.jwt.claim.sub', 'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb', false);
DO $test$
BEGIN
  IF EXISTS (SELECT 1 FROM public.user_profiles) THEN
    RAISE EXCEPTION 'cross-user profile read was not blocked';
  END IF;
  IF EXISTS (SELECT 1 FROM public.research_workspaces) THEN
    RAISE EXCEPTION 'cross-user workspace read was not blocked';
  END IF;
  IF EXISTS (SELECT 1 FROM public.research_projects) THEN
    RAISE EXCEPTION 'cross-user project read was not blocked';
  END IF;
  IF EXISTS (SELECT 1 FROM public.research_project_revisions) THEN
    RAISE EXCEPTION 'cross-user revision read was not blocked';
  END IF;

  BEGIN
    INSERT INTO public.research_workspaces (owner_id, name, slug)
    VALUES ('aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa', 'Forged', 'forged');
    RAISE EXCEPTION 'forged workspace ownership unexpectedly succeeded';
  EXCEPTION WHEN insufficient_privilege THEN
    NULL;
  END;

  BEGIN
    INSERT INTO public.research_projects (workspace_id, owner_id, title)
    VALUES ('cccccccc-cccc-4ccc-8ccc-cccccccccccc', 'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb', 'Cross-owner project');
    RAISE EXCEPTION 'cross-owner project attachment unexpectedly succeeded';
  EXCEPTION WHEN insufficient_privilege THEN
    NULL;
  END;
END
$test$;

-- The browser role cannot mutate revisions or write audit events.
DO $test$
BEGIN
  IF has_table_privilege(current_user, 'public.research_project_revisions', 'UPDATE')
     OR has_table_privilege(current_user, 'public.research_project_revisions', 'DELETE') THEN
    RAISE EXCEPTION 'revision mutation privileges must not be granted';
  END IF;
  IF has_table_privilege(current_user, 'public.research_audit_events', 'INSERT') THEN
    RAISE EXCEPTION 'browser audit-event inserts must not be granted';
  END IF;
END
$test$;

RESET ROLE;

-- Anonymous role receives no table privileges; all exposed tables have RLS.
DO $test$
DECLARE
  table_name text;
BEGIN
  FOREACH table_name IN ARRAY ARRAY[
    'user_profiles',
    'research_workspaces',
    'research_projects',
    'research_project_revisions',
    'research_audit_events'
  ] LOOP
    IF NOT has_table_privilege('anon', 'public.' || table_name, 'SELECT')
       AND NOT has_table_privilege('anon', 'public.' || table_name, 'INSERT')
       AND NOT has_table_privilege('anon', 'public.' || table_name, 'UPDATE')
       AND NOT has_table_privilege('anon', 'public.' || table_name, 'DELETE') THEN
      NULL;
    ELSE
      RAISE EXCEPTION 'anonymous privileges unexpectedly granted on %', table_name;
    END IF;
    IF NOT (SELECT relrowsecurity FROM pg_class WHERE oid = ('public.' || table_name)::regclass) THEN
      RAISE EXCEPTION 'RLS is not enabled on %', table_name;
    END IF;
  END LOOP;
END
$test$;

\echo 'Identity migration and RLS smoke tests passed.'
