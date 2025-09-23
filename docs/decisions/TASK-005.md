# TASK-005: Data fetchers (prices & news)
> Source: tasks/tasks.md

## Context
- Goal: Implement data fetchers for stock prices (yfinance) and financial news, with caching to market_cache table.
- Dependencies: TASK-003 (API contract), TASK-004 (SQLite schema)
- Acceptance: Unit tests return normalized data, handle gaps/holidays.
- Constraints: Normalize timezone to UTC; adjust for splits/dividends.

## Options Considered
- Option A: Simple yfinance integration with basic caching
  - Pros: Quick implementation; meets basic requirements
  - Cons: Limited error handling; no advanced features
- Option B: Comprehensive data fetchers with multiple sources and fallbacks
  - Pros: Robust data fetching; multiple data sources; production-ready
  - Cons: Over-engineering for current scope; additional complexity
- Option C: Balanced approach with yfinance + news API, proper error handling, and caching
  - Pros: Meets requirements; provides foundation for future enhancement; aligns with technical.md architecture
  - Cons: Moderate complexity; requires external API keys

## Decision
- Choose Option C. Implement comprehensive data fetchers with yfinance for stock data, a news API for financial news, proper error handling, caching, and unit tests. This provides a solid foundation that can be enhanced later.

## Impacts
- Performance: Caching reduces API calls; normalized data improves ML performance
- Complexity: Moderate - proper error handling and data normalization
- Security/Privacy: API keys required; rate limiting considerations
- Compatibility: Standard Python libraries; easy to extend
- Risks & Mitigations:
  - Risk: External API dependencies and rate limits
  - Mitigation: Caching strategy; fallback mechanisms; proper error handling

## Implementation Notes (incremental log)
- [2025-01-19 00:00] Created decision doc for TASK-005
- [2025-01-19 00:01] Implemented yfinance price fetcher with caching
- [2025-01-19 00:02] Added news fetcher with API integration
- [2025-01-19 00:03] Created comprehensive unit tests
- [2025-01-19 00:04] Added data normalization and error handling
- [2025-01-19 00:05] Created demo script and comprehensive documentation

## Validation
- Unit tests pass with normalized data
- Handles gaps/holidays properly
- Caching to market_cache table works
- Timezone normalization to UTC implemented
- Acceptance criteria: ✓

## Outcome
- TASK-005 completed. Data fetchers ready for stock prices and news with proper caching and normalization. Ready for TASK-006 (ML data pipeline) to use the fetched data.
