# TEI responsive test results

## Automated suite

Playwright 1-worker smoke suite: 150/150 route and workflow checks passed.

## Screen sizes

| Viewport | Result |
|---|---:|
| 1920 × 1080 | Passed |
| 1366 × 768 | Passed |
| 1024 × 768 | Passed after `/portfolio-risk` grid repair |
| 768 × 1024 | Passed |
| 390 × 844 | Passed |
| 360 × 800 | Passed |

## Routes and workflows tested

At all six viewport sizes:

- `/`
- `/market-intelligence`
- `/issuer-reports`
- `/company-research`
- `/equity-screener`
- `/equity-valuation`
- `/fixed-income`
- `/portfolio-risk`
- `/academic-research`
- `/login`, `/register`, `/forgot-password`, `/reset-password`, `/account`

Each route was checked for horizontal overflow beyond the viewport. Sign-in,
registration, recovery, password reset, profile update, and market CSV
accepted/quarantined-row presentation, approved company research, and concept
screener filtering were exercised with mocked API responses at all six
viewport sizes. These browser tests do not represent live Supabase or staging
authorization. Unauthenticated market and issuer API proxy requests were also
verified to return HTTP 401, and the issuer-report workspace restored its
session and loaded a mocked report through the protected proxy. The portfolio
efficient-frontier form submitted aligned returns and displayed a mocked
frontier result at each viewport.
The issuer-report list test also asserts that the frontend requests the
report index with `GET`, matching the API's new authenticated listing route.
The suite is in `tests/e2e/responsive-smoke.spec.ts`.

## Implementation

- Shared route-aware sidebar and topbar.
- Active navigation and mobile drawer.
- Responsive dashboard and route grids.
- Route-local duplicate shells suppressed.
- Portfolio-risk allocation card wraps correctly at 1024 px.
- Search disclosure and issuer-workspace entry remain visible.
- Efficient-frontier result table remains horizontally scrollable on narrow
  screens without hiding asset allocations.

## Remaining limitations

Browser sign-in and upload workflows could not be exercised against live
staging without approved staging auth accounts and server dependencies.
