# Monday.com Setup Guide

This guide matches the assignment source PDFs reviewed on August 30, 2026.

## Goal

Create two monday.com boards and load the provided assignment data so the BI agent can query them live.

## Board 1: Deals

Board name:

- `Deals`

Suggested columns:

- `Deal Name` - item name
- `Owner code` - text
- `Client Code` - text
- `Deal Status` - status
- `Close Date (A)` - date
- `Closure Probability` - status or dropdown

Expected status-style values seen in the PDF:

- `Open`
- `On Hold`
- `Won`
- `Dead`

Expected probability-style values seen in the PDF:

- `High`
- `Medium`
- `Low`

## Board 2: Work Orders

Board name:

- `Work Orders`

Suggested columns:

- `Deal name masked` - item name
- `Customer Name Code` - text
- `Serial #` - text
- `Nature of Work` - dropdown or status
- `Last executed month of recurring project` - text
- `Execution Status` - status
- `Data Delivery Date` - date

Expected work-type values seen in the PDF:

- `One time Project`
- `Proof of Concept`
- `Monthly Contract`
- `Annual Rate Contract`

Expected execution-status values seen in the PDF:

- `Completed`
- `Ongoing`
- `Not Started`
- `Executed until current month`
- `Pause / struck`

## Import Steps

1. Create the two boards in monday.com.
2. Import the original spreadsheet or CSV into each board.
3. Verify monday mapped the first column to item name.
4. Manually adjust column types:
   - set `Close Date (A)` and `Data Delivery Date` to `Date`
   - set `Deal Status` and `Execution Status` to `Status`
   - set `Closure Probability` and `Nature of Work` to `Status` or `Dropdown`
5. Copy each board ID from the monday URL or board settings.
6. Create a monday API token with read access to boards.

## App Configuration

Enter these values into the prototype:

- `monday API Token`
- `monday API Version`
- `Deals Board ID`
- `Work Orders Board ID`

For the best hosted experience:

- set `OPENAI_API_KEY` on the deployment server
- keep the UI free for normal users so they can ask questions immediately
- use the `Advanced Override` section only for local testing or evaluator overrides

Then:

1. Click `Test Connection`
2. Click `Load Board Pulse`
3. Ask founder-style questions

## Recommended Demo Flow

1. Show `Test Connection`
2. Show `Board Pulse`
3. Ask:
   - `How's our pipeline looking for the energy sector this quarter?`
   - `What revenue is at risk from slipping deals?`
   - `Which work orders are ongoing or paused and who is affected?`
4. Click `Create Leadership Update`

## Notes

- The current implementation is read-only against monday.com.
- The agent queries monday.com dynamically and does not hardcode the dataset.
