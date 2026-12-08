# Market-data provider contract v1

**Status:** provider-neutral integration boundary only. No network adapter, live feed, scheduler, database migration, or DSE data ingestion is included.

## Inspiration

TEI adapts the extension boundary pattern used by OpenBB: the core application defines stable data contracts, while each data source is implemented as an independent provider. OpenBB documents this separation between core runtime, routers, and provider extensions. See:

- https://github.com/openbq-org/OpenBB/blob/develop/openbb_platform/README.md
- https://github.com/openbq-org/OpenBB/blob/develop/openbb_platform/core/README.md
- https://docs.openbb.co/platform/

TEI intentionally uses a smaller contract suited to its current Python API. It does not copy OpenBB source code or depend on OpenBB.

## Contract

- `DailyBarQuery` is an immutable, bounded instrument/date-range request.
- `MarketDataProvider` describes one named source and one daily-bar retrieval method.
- `DailyBarBatch` carries the source code, timezone-aware retrieval timestamp, request reference and immutable observation tuple.
- `MarketDataProviderRegistry` explicitly maps source codes to provider instances and rejects duplicate registrations.
- `fetch_authorized_daily_bars` checks the provider/source identity, requested instrument and date range, observation source identity, and existing source-rights/use-case gate before returning the batch.

## Deliberate safety properties

1. **No implicit fallback.** If a provider is missing or fails, the failure is visible. TEI does not silently switch providers and mix sources, rights, definitions or coverage.
2. **Rights before analytical use.** A provider returning data does not grant permission. The registered `MarketDataSource` and requested use case must pass the existing rights gate.
3. **Source lineage remains attached.** Each observation retains its source ID and source-record reference; the batch adds request-level lineage.
4. **Bounded retrieval.** The query is restricted to one instrument and an explicit date interval. The response is rejected if it includes records outside that request.
5. **No implied verification.** A successful contract check does not certify source truth, completeness, timeliness or independent verification.
6. **No data acquisition.** This PR includes only contracts and synthetic tests. It does not scrape DSE, call an external endpoint, create credentials, or change production data.

## DSE-specific application

The DSE calendar and corporate-action foundation is being developed separately in PR #23. It deliberately distinguishes unknown calendar coverage from known non-trading days and requires source verification and permitted use. This provider contract complements that work; it does not populate a DSE calendar or enable a DSE adapter.

Current DSE public material describes weekday trading sessions and exchange-determined schedules, but the exact session schedule can change by instrument and circular. TEI should use the latest applicable DSE circular and recorded source evidence rather than a generic weekday rule. See the DSE investor market overview and rules:

- https://investor.dse.co.tz/markets
- https://dse.co.tz/storage/extras/rules%20%26%20regulation/DSE%20%26%20CSD%20RULES%20BOOK%20-%202022%20with%202025%20Amendments.pdf

## Future extension points

A later adapter may implement the protocol for a licensed DSE feed, issuer filing source, central-bank publication, or permitted manual import. Before enabling it, record exact rights, allowed collection method, storage, display, export, retention and commercial use in the source-rights register. Keep provider-specific parsing and authentication outside the calculation modules.

## Validation

Synthetic tests cover explicit registration, duplicate rejection, missing providers, request-level provenance, rights enforcement, source identity, instrument/date bounds, and timezone-aware retrieval timestamps. These fixtures are not DSE observations and do not indicate that DSE access has been granted.
