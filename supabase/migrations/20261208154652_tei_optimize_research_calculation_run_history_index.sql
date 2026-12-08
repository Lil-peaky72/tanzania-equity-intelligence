-- Keep the snapshot-history query and composite project/owner FK covered by one index.
drop index if exists public.research_calculation_runs_project_created_idx;
drop index if exists public.research_calculation_runs_owner_created_idx;
drop index if exists public.research_calculation_runs_calculation_created_idx;
drop index if exists public.research_calculation_runs_project_owner_fk_idx;

create index if not exists research_calculation_runs_project_owner_created_idx
  on public.research_calculation_runs(project_id, owner_id, created_at desc);
