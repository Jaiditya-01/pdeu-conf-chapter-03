# Design Spec: Enhanced Vendor Performance Scorecard
**Date:** 2026-05-15
**Status:** Draft

## Overview
Upgrade the existing graphing feature from a simple Bar chart to a comprehensive "Vendor Performance Scorecard." This will provide a time-series view of vendor reliability (latency) and quality over their last 10 deliveries.

## Requirements
- Support for multi-series SVG charts.
- Plot "Days Late" as a line chart over the last 10 delivery events.
- Plot "Quality Status" as a secondary indicator.
- Maintain the interactive "Do you want a graph?" confirmation.
- Use `pygal` for rendering.

## User Flow
1. User provides an audit prompt.
2. System asks confirmation for a graph.
3. If 'y':
   - Agent fetches the last 10 records for the identified vendor.
   - Agent outputs a structured JSON block containing time-series data.
   - System renders an SVG scorecard (e.g., `vendor_scorecard.svg`).
   - System displays text report and link to SVG.

## Technical Architecture
- **Library:** `pygal` (already in `pyproject.toml`).
- **Data Schema:** 
  ```json
  GRAPH_DATA: {
    "vendor_name": "...",
    "invoice_amount": 500000,
    "penalty_amount": 25000,
    "history": [
      {"receipt_id": "REC-1", "days_late": 2, "quality": "Pass"},
      ...
    ]
  }
  ```
- **Graph Type:** `pygal.Line` with multiple series or a `pygal.Bar` with custom styling to show both latency and quality.

## Testing Strategy
- Update existing `generate_graph` tests to handle the new `history` array.
- Verify that the agent correctly fetches and formats multiple rows of delivery data.
