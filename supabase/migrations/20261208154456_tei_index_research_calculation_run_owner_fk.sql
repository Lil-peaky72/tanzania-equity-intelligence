-- Cover the composite project/owner foreign key for efficient referential checks.
create index if not exists research_calculation_runs_project_owner_fk_idx
  on public.research_calculation_runs(project_id, owner_id);
