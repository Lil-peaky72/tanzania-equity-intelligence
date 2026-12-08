-- Tighten append-only issuer review invariants and serialize revision numbering.
-- This migration is additive and is not applied to hosted Supabase by this PR.
create unique index if not exists tei_review_decisions_original_once
  on public.tei_review_decisions(candidate_id)
  where revision_id is null;
create unique index if not exists tei_review_decisions_revision_once
  on public.tei_review_decisions(candidate_id, revision_id)
  where revision_id is not null;

create or replace function public.tei_enforce_revision_sequence()
returns trigger language plpgsql set search_path='' as $$
declare latest_revision integer;
begin
  perform 1 from public.tei_observation_candidates
    where id=new.candidate_id for update;
  if not found then raise exception 'revision candidate not found'; end if;
  select coalesce(max(revision_number),0) into latest_revision
    from public.tei_observation_revisions where candidate_id=new.candidate_id;
  if new.revision_number <> latest_revision + 1 then
    raise exception 'revision number must be the next sequential revision';
  end if;
  return new;
end;
$$;
drop trigger if exists tei_revision_sequence on public.tei_observation_revisions;
create trigger tei_revision_sequence
  before insert on public.tei_observation_revisions
  for each row execute function public.tei_enforce_revision_sequence();

create index if not exists tei_candidate_validation_latest_idx
  on public.tei_candidate_validation_reports(candidate_id, revision_id, checked_at desc);
create index if not exists tei_review_decisions_latest_idx
  on public.tei_review_decisions(candidate_id, decided_at desc, id desc);
