# AI Financial Auditor Agent

A deep-agent based financial auditor for Shree Manufacturing Pvt. Ltd. This system combines LLM reasoning with direct access to SQL ledgers, warehouse logs, and legal contracts to identify financial discrepancies and penalty opportunities.

## New Features

### 1. Interactive Audit Mode
The agent now supports a persistent interactive loop. Instead of running single commands, you can have a continuous dialogue with the auditor to explore vendor records.

### 2. Enhanced Performance Scorecard (Graphing)
The auditor can now generate visual **SVG Scorecards** for any vendor. 
- **Time-Series Analysis:** View a trend line of the last 10 deliveries.
- **Latency vs. Quality:** Compare "Days Late" against quality pass/fail risk markers.
- **Financial Context:** See Invoice totals vs. Penalty amounts in a single visual report.

## Setup

1. **Install Dependencies:**
   ```bash
   uv sync
   ```

2. **Configure Environment:**
   Copy the example environment file and add your `OPENROUTER_API_KEY`:
   ```bash
   cp .env.example .env
   ```

3. **Required Files (Local Only):**
   This project expects the following files in the root directory (excluded from Git for security):
   - `ap_ledger.db` (SQL Ledger)
   - `warehouse_receipts_fy26.csv` (Delivery Logs)
   - `contracts/` (Vendor Contract Text Files)

## Usage

### Run Interactive Mode (With Graphing)
```bash
uv run python main.py
```
*The system will ask if you want to generate a graph after each prompt.*

### Run Self-Check
```bash
uv run python main.py --self-check
```

### Run Tests
```bash
uv run pytest
```

## Security Note
This repository uses `.gitignore` to prevent the upload of sensitive business data including legal contracts and financial databases. Ensure any repository created with this code remains **Private** if you add your own sensitive data.
