# TEI responsive test results

## Automated suite

Playwright 1-worker smoke suite: 36 route/viewport combinations passed.

## Screen sizes

| Viewport | Result |
|---|---:|
| 1920 × 1080 | Passed |
| 1366 × 768 | Passed |
| 1024 × 768 | Passed after `/portfolio-risk` grid repair |
| 768 × 1024 | Passed |
| 390 × 844 | Passed |
| 360 × 800 | Passed |

## Routes tested

- `/`
- `/issuer-reports`
- `/equity-valuation`
- `/fixed-income`
- `/portfolio-risk`
- `/academic-research`

Each route was checked for horizontal overflow beyond the viewport.
The suite is in `tests/e2e/responsive-smoke.spec.ts`.

## Implementation

- Shared route-aware sidebar and topbar.
- Active navigation and mobile drawer.
- Responsive dashboard and route grids.
- Route-local duplicate shells suppressed.
- Portfolio-risk allocation card wraps correctly at 1024 px.
- Search disclosure and issuer-workspace entry remain visible.

## Remaining limitations

Browser sign-in and upload workflows could not be exercised against live
staging without approved staging auth accounts and server dependencies.
