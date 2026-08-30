# Decision Log

## Goal

Build a founder-facing business intelligence agent that can answer messy cross-board questions from monday.com data without hardcoding CSV content.

## Key assumptions

- The evaluator will import the provided Deals and Work Orders spreadsheets into monday.com as separate boards.
- Board column names may be inconsistent, so the agent should rely on a normalization layer instead of fixed schemas.
- The prototype should remain read-only against monday.com.
- Since a hosted environment may not safely store evaluator secrets, runtime credential entry in the browser is acceptable for the prototype.
- The provided PDF exports accurately reflect the intended sample board columns, so they can be used to align the UI, docs, and semantic inference with the real assignment schema.

## Major decisions and trade-offs

### 1. monday.com API over MCP

I chose the monday.com GraphQL API instead of MCP because it is straightforward, officially documented, and easier to make deployable in a standalone hosted prototype. This also keeps the solution portable across hosting platforms.

Trade-off:

- Faster to deploy and easier to document
- Loses the convenience of MCP-native board access if a monday MCP server is already available

### 2. Normalize into DuckDB instead of querying monday.com directly per question

I built a small warehouse layer that pulls both boards, normalizes text/date/number variants, and registers them as DuckDB tables. This makes cross-board analysis much easier and lets the agent answer multi-table questions with SQL.

Trade-off:

- Better analytical flexibility and easier debugging
- Adds a data-loading step and in-memory caching complexity

### 3. LLM-generated SQL with explicit data-quality messaging

Rather than returning raw rows, the agent first profiles data quality, then generates SQL, then produces an executive summary with caveats. This matches the assignment's founder-facing goal better than a plain data browser.

Trade-off:

- Strong conversational flexibility
- LLM SQL generation can still fail on highly ambiguous schemas, so I added a one-step repair loop and surfaced SQL in the UI for transparency

### 4. Semantic inference layer before analytics

Because real monday.com boards rarely use perfect business-friendly column names, I added a lightweight semantic inference pass that guesses likely concepts like `sector`, `revenue`, `status`, and `close date` from column titles and parse coverage. This powers the `Board Pulse` dashboard and gives the agent better context for analysis.

Trade-off:

- Better resilience to messy schemas and a stronger demo experience
- Still heuristic, so it should be treated as assistive rather than guaranteed semantic truth

### 5. Runtime credentials in the browser

I chose browser-side runtime config so the hosted app can be tested without forcing evaluator credentials into deployment settings.

Trade-off:

- Easier evaluation
- Less polished than a full auth system, though appropriate for a time-boxed assignment

## Leadership updates interpretation

I interpreted the optional requirement as: "Help leadership quickly prepare a compact update that summarizes pipeline, execution, risks, and next actions." I implemented a one-click leadership update feature that uses the same live monday.com data source and produces a concise executive-ready summary.

## What I would do with more time

- Add stronger semantic mapping from board columns to business concepts like `sector`, `deal_value`, `close_date`, `delivery_date`, and `probability`
- Add saved conversations and analyst notes
- Add charts and trend views for revenue, sector mix, and delivery risk
- Add automated regression tests with mocked monday API payloads
- Add deployment automation plus a stable hosted domain
