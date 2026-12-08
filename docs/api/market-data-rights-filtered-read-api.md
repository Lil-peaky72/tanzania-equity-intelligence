# DSE market-data permission request

**Status: prepared for submission; not sent.** TEI's DSE source remains
`unassessed`. No market observations may enter analytics until the Exchange
has supplied written terms and the exact permitted uses have been recorded.

## Official route

- Market Data Services and educational-use information:
  https://dse.co.tz/en/market-data-services/market-data/overview
- DSE Data Vending Policy:
  https://dse.co.tz/storage/extras/Data%20Vending%20Policy%20EN%201.2-1.pdf
- Historical Data Evaluation Form contact stated in the policy: data@dse.co.tz
- DSE data enquiries: helpdesk@dse.co.tz

The published policy defines historical data as market data older than 24
hours, limits the data types a contracted user may retain to those licensed
under its agreement, and requires express prior written permission for
redistribution. It also states that educational historical-data fee waivers
may be considered subject to the Exchange's conditions and the Historical
Data Order Form.

## Draft email

**To:** data@dse.co.tz  
**Cc:** helpdesk@dse.co.tz  
**Subject:** Request for historical DSE market data for Tanzania Equity Intelligence — academic research use

Dear DSE Market Data Team,

I am developing Tanzania Equity Intelligence (TEI), a research and financial
analysis platform focused on companies listed on the Dar es Salaam Stock
Exchange. We would like to request guidance and permission to obtain
historical end-of-day market data for academic and analytical research.

Our initial requested period is **1 January 2020 to the latest available
completed trading date**. The requested data categories are:

1. Listed equity end-of-day prices (open, high, low, close and last traded
   price where available);
2. Daily traded volume, turnover/value and number of deals by security;
3. Daily market capitalisation by listed security and aggregate market
   capitalisation;
4. DSE and domestic benchmark index levels and related daily statistics;
5. Corporate actions and security reference data needed to correctly
   interpret historical prices and returns; and
6. If available under a separate product, end-of-day bond prices/yields and
   relevant reference data.

Please advise which products and file/API delivery formats are available,
the applicable price list and any historical-data order/evaluation forms.

We would also appreciate consideration under the DSE educational-use
arrangement, if TEI's proposed research use qualifies. We can provide a
description of the project, institutional/academic affiliation and intended
users as required.

Before using any data, we would like written clarification of the following:

- Whether TEI may store the licensed data in a restricted research database;
- Whether the data may be used for internal quantitative analysis,
  back-testing, valuation, academic reports and derived metrics;
- Whether raw observations may be displayed to authenticated students,
  researchers or other TEI users, and under what limits;
- Whether charts, tables, reports, downloadable files or API responses
  derived from the data may be shared outside the project;
- Whether public redistribution of raw or derived data is permitted, and
  what additional licence or fees would apply;
- The required attribution, refresh, retention, security and user-access
  controls; and
- Whether separate permissions are required for equity data, bond data,
  corporate actions, reference data and historical tick data.

TEI will not publish or redistribute DSE market data unless and until the
Exchange provides written permission covering that exact use. We are happy
to complete the relevant forms and enter into the applicable agreement.

Thank you for your guidance.

Kind regards,

Tanzania Equity Intelligence project team

## Rights decision checklist

Do not change `DSE_OFFICIAL` from `unassessed` until the written agreement
or permission is reviewed and stored with:
- named licensee and permitted users;
- data product and coverage dates;
- permitted internal analytics and non-display uses;
- display rights for authenticated users;
- redistribution rights (raw and derived, separately);
- attribution and refresh requirements;
- retention, deletion and audit requirements;
- fees, educational waiver conditions and agreement expiry;
- signed agreement, order form or written approval reference.

Map each explicit permission to `permitted_uses` individually. Do not infer
`analytics`, `display`, `redistribution` or `non_display` rights from a
general subscription or an educational fee waiver. If permission covers
internal analytics only, TEI may use the rights-filtered analytics views but
must not expose raw observations to users or external APIs.
