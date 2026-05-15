# Audit Graphing Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a graphing feature to the audit agent that generates SVG charts comparing Invoice vs. Penalty amounts.

**Architecture:** 
1. Update `pyproject.toml` with `pygal`.
2. Enhance `audit_agent.py` to extract numeric data via the system prompt.
3. Update `main.py` / `audit_agent.py` interactive loop to ask for confirmation and render the SVG using `pygal`.

**Tech Stack:** Python, `pygal`, `deepagents`.

---

### Task 1: Add Dependencies

**Files:**
- Modify: `pyproject.toml`

- [ ] **Step 1: Add pygal to dependencies**

Update `dependencies` list in `pyproject.toml` to include `pygal`.

- [ ] **Step 2: Sync dependencies**

Run: `uv sync`
Expected: `pygal` installed successfully.

- [ ] **Step 3: Commit**

```bash
git add pyproject.toml uv.lock
git commit -m "chore: add pygal dependency"
```

---

### Task 2: Enhance System Prompt for Data Extraction

**Files:**
- Modify: `audit_agent.py:30-45`

- [ ] **Step 1: Update SYSTEM_PROMPT**

Modify `SYSTEM_PROMPT` to instruct the agent to provide a JSON block for graphing.

```python
SYSTEM_PROMPT = """
You are the Senior Financial Auditor for Shree Manufacturing Pvt. Ltd.
You MUST use write_todos to outline a 3-step audit plan before taking any other action.
Use query_ledger for accounts payable data, check_delivery_log for warehouse receipts, and read_file for legal contracts.
Calculate late-delivery penalties from the contract clause and report any discrepancy greater than INR 0.

If the user asks for a graph, you MUST include a JSON block at the end of your response in this format:
GRAPH_DATA: {"invoice_amount": 500000, "penalty_amount": 25000}
""".strip()
```

- [ ] **Step 2: Commit**

```bash
git add audit_agent.py
git commit -m "feat: update system prompt for graph data extraction"
```

---

### Task 3: Implement Graph Generation Logic

**Files:**
- Modify: `audit_agent.py`

- [ ] **Step 1: Add generate_graph function**

Add a function to parse the `GRAPH_DATA` block and create an SVG.

```python
import pygal
import re

def generate_graph(agent_response: str, output_path: str = "audit_graph.svg"):
    match = re.search(r"GRAPH_DATA:\s*(\{.*?\})", agent_response)
    if not match:
        return None
    
    try:
        data = json.loads(match.group(1))
        line_chart = pygal.Bar()
        line_chart.title = 'Audit: Invoice vs Penalty'
        line_chart.add('Invoice Amount', [data.get("invoice_amount", 0)])
        line_chart.add('Penalty Amount', [data.get("penalty_amount", 0)])
        line_chart.render_to_file(output_path)
        return output_path
    except Exception as e:
        logger.error(f"Failed to generate graph: {e}")
        return None
```

- [ ] **Step 2: Commit**

```bash
git add audit_agent.py
git commit -m "feat: add graph generation utility"
```

---

### Task 4: Update Interactive Loop

**Files:**
- Modify: `audit_agent.py:main`

- [ ] **Step 1: Update main loop to ask for graph**

```python
    while True:
        try:
            prompt = input("\nAudit Prompt > ").strip()
            if not prompt or prompt.lower() in ["exit", "quit"]:
                print("Exiting...")
                break
            
            do_graph = input("Would you like to generate a graph for this request? (y/n): ").lower().startswith('y')
            
            augmented_prompt = prompt
            if do_graph:
                augmented_prompt += "\nPlease include the GRAPH_DATA JSON block in your response."
            
            response = invoke_agent(augmented_prompt)
            print(response)
            
            if do_graph:
                graph_file = generate_graph(response)
                if graph_file:
                    print(f"\nGraph saved to: {graph_file}")
                else:
                    print("\nCould not generate graph (no data found in response).")
                    
        except (EOFError, KeyboardInterrupt):
            print("\nExiting...")
            break
```

- [ ] **Step 2: Test with a mock run**

Run: `uv run python main.py`
Input: `Audit Gujarat Steel Corp`
Answer `y` to graph. Verify `audit_graph.svg` exists.

- [ ] **Step 3: Commit**

```bash
git add audit_agent.py
git commit -m "feat: integrate graph confirmation into main loop"
```
