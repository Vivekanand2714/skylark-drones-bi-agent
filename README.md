# Skylark Drones - Monday.com Business Intelligence Agent

This repository contains a deployable prototype for the Skylark Drones technical assignment. The app connects to two monday.com boards, normalizes messy board data into a local DuckDB warehouse, and answers founder-style business questions through a conversational UI.

Companion docs:

- [MONDAY_SETUP.md](C:/Users/vivek/OneDrive/Desktop/Full_stack/MONDAY_SETUP.md)
- [SUBMISSION_CHECKLIST.md](C:/Users/vivek/OneDrive/Desktop/Full_stack/SUBMISSION_CHECKLIST.md)

## What it does

- Reads live data from monday.com using the official GraphQL API
- Supports separate `Deals` and `Work Orders` boards
- Normalizes inconsistent text, dates, and numeric fields
- Profiles data quality and surfaces caveats in answers
- Infers semantic business concepts such as sector, revenue, status, and dates from messy board schemas
- Uses an LLM to translate founder questions into DuckDB SQL
- Returns an answer, data caveats, SQL used, and a result preview
- Includes a board pulse dashboard and a one-click leadership update generator
- Includes a one-click connection test before demoing

## Architecture

1. `FastAPI` serves the UI and APIs.
2. `MondayClient` reads board schema and paginated items from monday.com.
3. `normalization.py` converts monday column values into text, numeric, and date helper columns.
4. `DuckDB` hosts in-memory `deals`, `work_orders`, and `board_metadata` tables.
5. `semantic.py` infers likely KPI fields from messy board titles and parsed values.
6. `BIAgent` uses the OpenAI Responses API to:
   - decide whether the question is answerable or needs clarification
   - generate SQL against the live warehouse
   - summarize findings for an executive audience

## Local setup

1. Create a virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Copy `.env.example` to `.env` and fill in values, or enter them in the browser UI at runtime.
4. Start the FastAPI app:

```bash
uvicorn app.main:app --reload
```

5. Open `http://localhost:8000`.

For a real hosted demo, set `OPENAI_API_KEY` on the server so end users do not need to enter their own key in the UI.

### Streamlit option

This repo also includes a Streamlit entrypoint for Streamlit Community Cloud:

```bash
streamlit run streamlit_app.py
```

For Streamlit deployment, set these in app secrets or environment variables:

- `OPENAI_API_KEY`
- `MONDAY_API_TOKEN`
- `MONDAY_DEALS_BOARD_ID`
- `MONDAY_WORK_ORDERS_BOARD_ID`

## monday.com configuration

Import the provided sample files into monday.com as two separate boards:

- `Deals`
- `Work Orders`

Recommended board setup:

- Keep the first column as the item name
- For the `Deals` board, use the sample fields visible in the provided PDF:
  - `Deal Name` as item name
  - `Owner code`
  - `Client Code`
  - `Deal Status`
  - `Close Date (A)`
  - `Closure Probability`
- For the `Work Orders` board, use:
  - `Deal name masked` as item name
  - `Customer Name Code`
  - `Serial #`
  - `Nature of Work`
  - `Last executed month of recurring project`
  - `Execution Status`
  - `Data Delivery Date`
- Use `status`, `date`, `text`, and `dropdown` column types where appropriate
- Ensure each board has readable board IDs
- Create or use a personal API token with `boards:read`

Then provide:

- `MONDAY_API_TOKEN`
- `MONDAY_DEALS_BOARD_ID`
- `MONDAY_WORK_ORDERS_BOARD_ID`

The app is read-only and does not mutate monday.com data.

## Deployment

This prototype is designed to deploy cleanly on Render, Railway, or any container-friendly host.

### Render quick start

- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

You can either:

- set environment variables on the server, which is the recommended product-like setup, or
- leave them blank and use the Advanced Override section for testing only

## Suggested demo questions

- `How's our pipeline looking for the energy sector this quarter?`
- `Which deals are most likely to slip and what revenue is at risk?`
- `Show me work orders delayed this month and the customers affected.`
- `Compare execution load versus active pipeline by sector.`
- `Prepare a leadership update for this week.`

## UI notes

The interface is intentionally designed as a compact command room rather than a generic chatbot:

- `Board Pulse` loads KPI cards from live board metadata
- prompt chips speed up founder-style exploration
- answers preserve SQL and caveats for evaluator transparency

## Limitations

- The SQL-generation loop is strong for founder-style questions, but it is still LLM-driven and can miss ambiguous board semantics.
- The original `.xlsx` files were not available in this workspace, but the provided PDFs were used to recover the real sample schema and tighten board-setup assumptions.
- Hosted deployment still requires valid monday.com and OpenAI credentials at runtime.

## Official references used

- monday.com API reference: `items_page`, `next_items_page`, `boards`, `API-Version` header
- OpenAI Responses API docs
