# Enhanced Vendor Scorecard Graph Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Upgrade the auditing graph to a "Vendor Performance Scorecard" showing the last 10 deliveries (latency trend and quality) alongside financial data.

**Architecture:**
1. Update `audit_agent.py` SYSTEM_PROMPT to request a `history` array of the last 10 deliveries.
2. Refactor `generate_graph` in `audit_agent.py` to use `pygal.Line` and `pygal.Config` to create a multi-series scorecard.
3. Ensure the interactive loop in `main` correctly triggers the agent to provide this extended data.

**Tech Stack:** Python, `pygal`.

---

### Task 1: Update System Prompt for Time-Series Data

**Files:**
- Modify: `audit_agent.py`

- [ ] **Step 1: Update SYSTEM_PROMPT**

Update the `SYSTEM_PROMPT` in `audit_agent.py` to explicitly request the last 10 deliveries in the `GRAPH_DATA` JSON block.

```python
SYSTEM_PROMPT = """
You are the Senior Financial Auditor for Shree Manufacturing Pvt. Ltd.
You MUST use write_todos to outline a 3-step audit plan before taking any other action.
Use query_ledger for accounts payable data, check_delivery_log for warehouse receipts, and read_file for legal contracts.
Calculate late-delivery penalties from the contract clause and report any discrepancy greater than INR 0.

If the user asks for a graph, you MUST include a JSON block at the end of your response in this format:
GRAPH_DATA: {
  "vendor_name": "Gujarat Steel Corp",
  "invoice_amount": 500000,
  "penalty_amount": 25000,
  "history": [
    {"receipt_id": "REC-500", "days_late": 2, "quality": "Pass"},
    {"receipt_id": "REC-501", "days_late": 10, "quality": "Fail"},
    ... (up to 10 last deliveries)
  ]
}
""".strip()
```

- [ ] **Step 2: Commit**

```bash
git add audit_agent.py
git commit -m "feat: update system prompt for time-series graph data"
```

---

### Task 2: Implement Enhanced Scorecard Graphing Logic

**Files:**
- Modify: `audit_agent.py`

- [ ] **Step 1: Refactor generate_graph**

Update `generate_graph` to handle the `history` array and create a multi-series chart.

```python
def generate_graph(agent_response: str, output_path: str = "vendor_scorecard.svg"):
    match = re.search(r"GRAPH_DATA:\s*(\{.*?\})", agent_response, re.DOTALL)
    if not match:
        return None
    
    try:
        data = json.loads(match.group(1))
        history = data.get("history", [])
        
        # Create a line chart for performance trend
        line_chart = pygal.Line(
            title=f'Performance Scorecard: {data.get("vendor_name", "Vendor")}',
            x_title='Last 10 Deliveries',
            y_title='Days Late',
            show_legend=True,
            human_readable=True,
            fill=True
        )
        
        labels = [h.get("receipt_id", f"R{i}") for i, h in enumerate(history)]
        days_late = [h.get("days_late", 0) for h in history]
        
        # Color coding quality as dots: 0 for Pass, 5 for Fail (as an indicator)
        quality_indicator = [5 if h.get("quality", "").lower() == "fail" else 0 for h in history]
        
        line_chart.x_labels = labels
        line_chart.add('Days Late', days_late)
        line_chart.add('Quality Risk (High=Fail)', quality_indicator, show_dots=True, stroke=False)
        
        # Add a separate indicator for current invoice vs penalty
        # (We could also use a secondary chart or just titles)
        line_chart.render_to_file(output_path)
        return output_path
    except Exception as e:
        from loguru import logger
        logger.error(f"Failed to generate scorecard: {e}")
        return None
```

- [ ] **Step 2: Commit**

```bash
git add audit_agent.py
git commit -m "feat: implement enhanced vendor scorecard SVG"
```

---

### Task 3: Final Verification

**Files:**
- Modify: `audit_agent.py`

- [ ] **Step 1: Verify interactive flow**

Run the auditor and request a graph. Verify the `vendor_scorecard.svg` is generated and contains the history trend.

Run: `uv run python main.py`
Prompt: `Audit Gujarat Steel Corp`
Graph: `y`

- [ ] **Step 2: Commit**

```bash
git add audit_agent.py
git commit -m "feat: finalize enhanced graphing feature"
```
