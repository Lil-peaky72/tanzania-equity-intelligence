-- Database-enforced maker-checker and validation binding for issuer reviews.
create or replace function public.tei_enforce_validation_binding() returns trigger
language plpgsql set search_path='' as $$
declare revision_candidate uuid;
begin
 if new.revision_id is not null then
  select candidate_id into revision_candidate from public.tei_observation_revisions where id=new.revision_id;
  if revision_candidate is distinct from new.candidate_id then raise exception 'validation revision does not belong to candidate'; end if;
 end if;
 return new;
end; $$;
drop trigger if exists tei_validation_binding on public.tei_candidate_validation_reports;
create trigger tei_validation_binding before insert on public.tei_candidate_validation_reports
for each row execute function public.tei_enforce_validation_binding();
create or replace function public.tei_enforce_maker_checker() returns trigger
language plpgsql set search_path='' as $$
declare candidate_submitter uuid; revision_author uuid; validator uuid; validation_candidate uuid; validation_revision uuid; validation_result text;
begin
 select submitted_by into candidate_submitter from public.tei_observation_candidates where id=new.candidate_id;
 if candidate_submitter is null then raise exception 'review candidate not found'; end if;
 select candidate_id, revision_id, checked_by, result into validation_candidate,validation_revision,validator,validation_result
 from public.tei_candidate_validation_reports where id=new.validation_report_id;
 if validation_candidate is distinct from new.candidate_id then raise exception 'validation report belongs to another candidate'; end if;
 if validation_revision is distinct from new.revision_id then raise exception 'validation report belongs to another revision'; end if;
 if new.decision='approved' and validation_result='failed' then raise exception 'failed validation cannot be approved'; end if;
 if new.reviewer_id=candidate_submitter then raise exception 'maker-checker: submitter cannot make final decision'; end if;
 if new.reviewer_id=validator then raise exception 'maker-checker: validator cannot make final decision'; end if;
 if new.revision_id is not null then
  select created_by into revision_author from public.tei_observation_revisions where id=new.revision_id;
  if new.reviewer_id=revision_author then raise exception 'maker-checker: revision author cannot make final decision'; end if;
 end if;
 if validator=candidate_submitter then raise exception 'maker-checker: submitter cannot validate'; end if;
 if new.revision_id is not null and validator=revision_author then raise exception 'maker-checker: revision author cannot validate'; end if;
 return new;
end; $$;
drop trigger if exists tei_review_maker_checker on public.tei_review_decisions;
create trigger tei_review_maker_checker before insert on public.tei_review_decisions
for each row execute function public.tei_enforce_maker_checker();