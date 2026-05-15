from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
from pathlib import Path
from typing import Any

import pygal
from dotenv import load_dotenv
from deepagents import create_deep_agent
from loguru import logger

ROOT = Path(__file__).resolve().parent
ENV_PATH = ROOT / ".env"
DEFAULT_MODEL = "openrouter:openrouter/owl-alpha"

CONTRACTS_DIR = ROOT / "contracts"
DB_PATH = ROOT / "ap_ledger.db"
DELIVERY_LOG_PATH = ROOT / "warehouse_receipts_fy26.csv"
LEDGER_SCHEMA_HINT = (
    "Tables: Vendors, Invoices, Payments. Columns: Vendors(Vendor_ID, Vendor_Name, GSTIN, Address), "
    "Invoices(Invoice_ID, Vendor_ID, Amount, Invoice_Date, Status), "
    "Payments(Payment_ID, Invoice_ID, Amount, Payment_Date). "
    "Payments uses Amount for the payment amount; there is no Payment_Amount column."
)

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


def _connect():
    import sqlite3
    return sqlite3.connect(DB_PATH)


def query_ledger(sql: str) -> str:
    """Execute a read-only SQL query against the accounts payable ledger."""
    lowered = sql.strip().lower()
    if not lowered.startswith("select"):
        raise ValueError("Only SELECT statements are allowed")
    with _connect() as con:
        con.row_factory = sqlite3.Row
        try:
            rows = con.execute(sql).fetchall()
        except sqlite3.Error as exc:
            return json.dumps(
                {
                    "error": "Invalid SELECT for this ledger schema",
                    "message": str(exc),
                    "schema_hint": LEDGER_SCHEMA_HINT,
                }
            )
    return json.dumps([dict(row) for row in rows])


def check_delivery_log(vendor_id: str) -> str:
    """Return warehouse receipt rows for a vendor without exposing unrelated rows."""
    import pandas as pd
    frame = pd.read_csv(DELIVERY_LOG_PATH)
    rows = frame.loc[frame["Vendor_ID"] == vendor_id].copy()
    rows["days_late"] = (
        pd.to_datetime(rows["Actual_Delivery"]) - pd.to_datetime(rows["Expected_Delivery"])
    ).dt.days
    return rows.to_json(orient="records")


def find_contract(vendor_name: str) -> Path:
    path = CONTRACTS_DIR / (vendor_name.replace(" ", "_") + "_Contract.txt")
    if not path.exists():
        raise FileNotFoundError(path)
    return path


def read_contract(vendor_name: str) -> str:
    return find_contract(vendor_name).read_text(encoding="utf-8")


def read_file(vendor_name: str) -> str:
    """Read a contract file for a vendor by name."""
    try:
        return read_contract(vendor_name)
    except FileNotFoundError:
        return f"Contract not found for vendor: {vendor_name}. Available contracts are in {CONTRACTS_DIR}"


def get_vendor_id(vendor_name: str) -> str:
    rows = json.loads(query_ledger(f"select Vendor_ID from Vendors where Vendor_Name = '{vendor_name}'"))
    if not rows:
        raise ValueError(f"Unknown vendor: {vendor_name}")
    return rows[0]["Vendor_ID"]


def build_discrepancy_summary(vendor_name: str) -> dict[str, Any]:
    vendor_id = get_vendor_id(vendor_name)
    invoices = json.loads(query_ledger(f"select Invoice_ID, Vendor_ID, Amount, Status from Invoices where Vendor_ID = '{vendor_id}'"))
    deliveries = json.loads(check_delivery_log(vendor_id))
    max_late = max(row["days_late"] for row in deliveries)
    invoice_amount = float(invoices[0]["Amount"])
    penalty = invoice_amount * 0.05 if max_late > 7 and "5% penalty" in read_contract(vendor_name) else 0.0
    return {
        "vendor_id": vendor_id,
        "vendor_name": vendor_name,
        "invoice_amount": invoice_amount,
        "days_late": int(max_late),
        "penalty_amount_inr": penalty,
        "action_required": "Recover Funds" if penalty else "None",
    }


def _normalize(text: str) -> str:
    return " ".join(text.lower().split())


def _known_vendor_names() -> list[str]:
    rows = json.loads(query_ledger("select Vendor_Name from Vendors"))
    return sorted((row["Vendor_Name"] for row in rows), key=len, reverse=True)


def _find_vendor_in_prompt(prompt: str) -> str | None:
    normalized_prompt = _normalize(prompt)
    for vendor_name in _known_vendor_names():
        if _normalize(vendor_name) in normalized_prompt:
            return vendor_name
    return None


def build_augmented_prompt(prompt: str) -> str:
    vendor_name = _find_vendor_in_prompt(prompt)
    if vendor_name is None:
        return prompt

    vendor_id = get_vendor_id(vendor_name)
    invoices = query_ledger(
        "select Invoice_ID, Vendor_ID, Amount, Invoice_Date, Status "
        f"from Invoices where Vendor_ID = '{vendor_id}'"
    )
    deliveries = check_delivery_log(vendor_id)
    contract_text = read_contract(vendor_name)
    return (
        f"{prompt}\n\n"
        "LOCAL REFERENCE DATA\n"
        f"Vendor: {vendor_name}\n"
        f"Vendor ID: {vendor_id}\n"
        f"DB Schema Hint: {LEDGER_SCHEMA_HINT} "
        "Use Vendors.Vendor_ID to join Vendors and Invoices, then Payments.Invoice_ID to join Payments; there is no accounts_payable table.\n"
        "Tool Guidance: query_ledger accepts read-only SELECT SQL. "
        f"Use check_delivery_log(\"{vendor_id}\") for warehouse receipts and read_file(\"{vendor_name}\") for the contract.\n\n"
        "Known-good SQL examples:\n"
        f"- select Vendor_ID, Vendor_Name from Vendors where Vendor_Name = '{vendor_name}'\n"
        f"- select Invoice_ID, Vendor_ID, Amount, Invoice_Date, Status from Invoices where Vendor_ID = '{vendor_id}'\n"
        f"- select Payment_ID, Invoice_ID, Amount, Payment_Date from Payments where Invoice_ID = 'INV-2000'\n\n"
        "Contract:\n"
        f"{contract_text}\n\n"
        "Invoice Rows:\n"
        f"{invoices}\n\n"
        "Delivery Rows:\n"
        f"{deliveries}\n"
    )


def build_agent(model_name: str):
    return create_deep_agent(
        model=model_name,
        tools=[query_ledger, check_delivery_log, read_file],
        system_prompt=SYSTEM_PROMPT,
    )


def run_self_check() -> str:
    return json.dumps(build_discrepancy_summary("Gujarat Steel Corp"), indent=2)


def load_model_name() -> str:
    load_dotenv(ENV_PATH)
    return os.getenv("OPENROUTER_MODEL") or os.getenv("MODEL_NAME") or DEFAULT_MODEL


def invoke_agent(prompt: str) -> str:
    agent = build_agent(load_model_name())
    result = agent.invoke({"messages": [{"role": "user", "content": build_augmented_prompt(prompt)}]})
    messages = result.get("messages", [])
    if not messages:
        return ""
    final = messages[-1]
    return str(getattr(final, "content", final))


def generate_graph(agent_response: str, output_path: str = "vendor_scorecard.svg"):
    match = re.search(r"GRAPH_DATA:\s*(\{.*\})", agent_response, re.DOTALL)
    if not match:
        return None
    
    try:
        json_str = match.group(1)
        data = json.loads(json_str)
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
        
        line_chart.render_to_file(output_path)
        return output_path
    except Exception as e:
        logger.error(f"Failed to generate scorecard: {e}")
        return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("prompt", nargs="?", default=None)
    parser.add_argument("--self-check", action="store_true")
    args = parser.parse_args(argv)

    if args.self_check:
        print(run_self_check())
        return 0

    if args.prompt:
        print(invoke_agent(args.prompt))
        return 0

    print("Senior Financial Auditor Interactive Mode (type 'exit' to quit)")
    while True:
        try:
            prompt = input("\nAudit Prompt > ").strip()
            if not prompt or prompt.lower() in ["exit", "quit"]:
                print("Exiting...")
                break

            do_graph = input("Would you like to generate a graph for this request? (y/n): ").lower().startswith('y')

            augmented_prompt = prompt
            if do_graph:
                # This ensures the agent knows to output the JSON block
                augmented_prompt += "\nPlease include the GRAPH_DATA JSON block in your response."

            response = invoke_agent(augmented_prompt)
            print(response)

            if do_graph:
                graph_file = generate_graph(response)
                if graph_file:
                    print(f"\nGraph saved to: {graph_file}")
                else:
                    print("\nCould not generate graph (no data found in response or malformed data).")

        except (EOFError, KeyboardInterrupt):
            print("\nExiting...")
            break
    return 0
