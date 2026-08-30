# Submission Checklist

Use this before sending the assignment.

## Before Deploy

- Confirm the app starts locally with `uvicorn app.main:app --reload`
- Confirm `/health` returns `{"status":"ok"}`
- Confirm `pytest` passes
- Confirm the zip file exists

## After Deploy

- Open the public URL
- Enter runtime credentials or configure server env vars
- Verify `Test Connection` succeeds
- Verify `Load Board Pulse` shows both boards
- Ask at least 3 business questions
- Generate 1 leadership update

## Files To Submit

- Hosted link
- Source zip
- Decision log
- README

## Suggested Cover Note

Built a founder-facing BI agent that reads live monday.com boards, normalizes messy data, runs cross-board analysis through DuckDB, and returns executive-ready answers with data caveats and traceable SQL.
