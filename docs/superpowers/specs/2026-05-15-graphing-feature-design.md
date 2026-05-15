# Design Spec: Audit Graphing Feature
**Date:** 2026-05-15
**Status:** Draft

## Overview
Add graphing capabilities to the Senior Financial Auditor agent. The system will allow users to visualize financial data (Invoice Amount vs. Penalty Amount) as SVG files.

## Requirements
- Support for SVG graph generation.
- Interactive user confirmation ("Do you want a graph?") for every request.
- Integration with the existing `audit_agent.py` interactive loop.
- Use `pygal` for token-efficient SVG generation.

## User Flow
1. User provides an audit prompt.
2. System asks: "Would you like to generate a graph for this request? (y/n)".
3. If confirmed:
   - Agent performs the audit.
   - Agent extracts numeric data (Invoice/Penalty).
   - System generates an SVG file (e.g., `audit_result.svg`).
   - System displays the text result and the filename of the saved graph.
4. If declined:
   - Agent performs the audit as normal.

## Technical Architecture
- **Library:** `pygal` (to be added to `pyproject.toml`).
- **Data Extraction:** The agent will be instructed via the system prompt to return structured data (JSON) if a graph is requested.
- **File Handling:** Graphs will be saved to the project root as `.svg` files.

## Testing Strategy
- Mock the `input()` for graph confirmation in tests.
- Verify that `pygal` commands are called when 'y' is selected.
- Validate that an `.svg` file is created and contains expected numeric data.
