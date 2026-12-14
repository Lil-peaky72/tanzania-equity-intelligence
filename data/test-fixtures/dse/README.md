# Synthetic DSE market test fixtures

These CSV files are explicitly synthetic interface fixtures. They are not DSE
official observations, not licensed market data, and must not be presented as
real prices or market values.

- Every instrument or index code begins with `SYNTH_`.
- Source references identify `synthetic-interface-fixture`.
- The default `DSE_OFFICIAL` source remains `unassessed`.
- Synthetic fixtures may be used only in isolated staging, tests and UI preview.
- Never merge or display synthetic fixtures alongside licensed or research-only
  observations without a visible test-data label.
