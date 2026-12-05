import json
import uuid
import random
from datetime import datetime
from database import get_connection

def get_account_summary(customer_id: str) -> str:
    """Retrieve the customer's account balance, account type, credit score, and debit/credit card status."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT full_name, account_number, account_type, balance, credit_score, card_last4, card_status FROM accounts WHERE customer_id = ?",
        (customer_id,),
    )
    row = cur.fetchone()
    conn.close()
    if not row:
        return f"Error: Customer {customer_id} not found."
    return (
        f"Customer: {row[0]} | Account: {row[1]} ({row[2]}) | "
        f"Available Balance: ${row[3]:,.2f} | Credit Score: {row[4]} | "
        f"Card ending in {row[5]}: {row[6]}"
    )

def get_recent_transactions(customer_id: str, limit: int = 5) -> str:
    """Fetch the most recent bank transactions for a given customer ID."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT tx_id, date, merchant, category, amount, status FROM transactions WHERE customer_id = ? ORDER BY date DESC, tx_id DESC LIMIT ?",
        (customer_id, limit),
    )
    rows = cur.fetchall()
    conn.close()
    if not rows:
        return "No recent transactions found."
    return "\n".join([f"- [{r[0]}] {r[1]} | {r[2]} ({r[3]}): ${r[4]:,.2f} [{r[5]}]" for r in rows])

def toggle_card_freeze(customer_id: str, action: str) -> str:
    """Queue a Human-in-the-Loop (HITL) approval request with Before/After state diff to FREEZE or UNFREEZE a customer's card."""
    action_upper = action.strip().upper()
    if action_upper not in ("FREEZE", "UNFREEZE"):
        return "Invalid action. Specify 'FREEZE' or 'UNFREEZE'."

    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT card_last4, card_status FROM accounts WHERE customer_id = ?", (customer_id,))
    acc_row = cur.fetchone()
    current_card_status = acc_row[1] if acc_row else "ACTIVE"
    last4 = acc_row[0] if acc_row else "XXXX"

    target_status = "FROZEN" if action_upper == "FREEZE" else "ACTIVE"
    approval_id = f"APR-{uuid.uuid4().hex[:6].upper()}"
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    payload = json.dumps({"customer_id": customer_id, "action": action_upper})
    summary = f"{action_upper} Card •••• {last4} ({customer_id})"
    before_state = f"Card •••• {last4}: {current_card_status}"
    after_state = f"Card •••• {last4}: {target_status}"
    risk_score = 85 if action_upper == "UNFREEZE" else 62
    risk_level = "HIGH" if action_upper == "UNFREEZE" else "MEDIUM"

    cur.execute(
        "INSERT INTO pending_approvals VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            approval_id, customer_id, "CARD_STATUS_CHANGE", payload, summary,
            before_state, after_state, risk_score, risk_level, "", "PENDING", created_at
        ),
    )
    conn.commit()
    conn.close()

    return (
        f"HITL_APPROVAL_REQUIRED [{approval_id}]: Card {action_upper} request staged ({before_state} -> {after_state}). "
        f"Copy exact ID {approval_id} and instruct the customer to click Approve in the 2-Factor Authorization card."
    )

def create_dispute_ticket(customer_id: str, tx_id: str, reason: str) -> str:
    """Queue a Human-in-the-Loop (HITL) approval request with state diff to file a formal fraud/billing dispute ticket."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT merchant, amount, status FROM transactions WHERE tx_id = ? AND customer_id = ?", (tx_id, customer_id))
    tx_row = cur.fetchone()
    merchant_label = f"{tx_row[0]} (${abs(tx_row[1]):,.2f})" if tx_row else tx_id
    current_tx_status = tx_row[2] if tx_row else "PENDING"

    approval_id = f"APR-{uuid.uuid4().hex[:6].upper()}"
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    payload = json.dumps({"customer_id": customer_id, "tx_id": tx_id, "reason": reason})
    summary = f"Dispute {tx_id} — {merchant_label}"
    before_state = f"{tx_id}: {current_tx_status} (No Ticket)"
    after_state = f"{tx_id}: DISPUTED + Provisional Credit SLA"
    risk_score = 91

    cur.execute(
        "INSERT INTO pending_approvals VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            approval_id, customer_id, "TRANSACTION_DISPUTE", payload, summary,
            before_state, after_state, risk_score, "HIGH", "", "PENDING", created_at
        ),
    )
    conn.commit()
    conn.close()

    return (
        f"HITL_APPROVAL_REQUIRED [{approval_id}]: Dispute ticket for {tx_id} staged ({before_state} -> {after_state}). "
        f"Copy exact ID {approval_id} and instruct the customer to confirm via the Approve button."
    )

def execute_approved_action(approval_id: str, decision: str, officer_note: str = "") -> tuple[str, dict | None]:
    """Executed by Streamlit UI when the user approves or rejects a HITL card. Returns (message, receipt_dict)."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT customer_id, action_type, payload_json, summary, before_state, after_state, risk_score, status FROM pending_approvals WHERE approval_id = ?",
        (approval_id,),
    )
    row = cur.fetchone()
    if not row:
        conn.close()
        return f"Approval record {approval_id} not found.", None

    customer_id, action_type, payload_json, summary, before_state, after_state, risk_score, current_status = row
    if current_status != "PENDING":
        conn.close()
        return f"Request {approval_id} was already processed ({current_status}).", None

    decision_upper = decision.strip().upper()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    note_clean = officer_note.strip() or "Verified via 2FA Customer Portal"

    if decision_upper == "REJECTED":
        cur.execute(
            "UPDATE pending_approvals SET status = 'REJECTED', officer_note = ? WHERE approval_id = ?",
            (note_clean, approval_id),
        )
        conn.commit()
        conn.close()
        return f"❌ **Action Rejected (`{approval_id}`)**: Cancelled *{summary}*. Note: _{note_clean}_.", None

    payload = json.loads(payload_json)
    result_msg = ""
    ticket_id = "N/A"

    if action_type == "CARD_STATUS_CHANGE":
        new_status = "FROZEN" if payload["action"] == "FREEZE" else "ACTIVE"
        cur.execute("UPDATE accounts SET card_status = ? WHERE customer_id = ?", (new_status, customer_id))
        result_msg = (
            f"✅ **2FA Authorized & Executed (`{approval_id}`)**: Card status updated (`{before_state}` → `{after_state}`). "
            f"Audit Note: _{note_clean}_."
        )

    elif action_type == "TRANSACTION_DISPUTE":
        ticket_id = f"TKT-{uuid.uuid4().hex[:6].upper()}"
        tx_id = payload["tx_id"]
        reason = payload["reason"]
        cur.execute(
            "INSERT INTO tickets VALUES (?, ?, ?, ?, ?, ?, ?)",
            (ticket_id, customer_id, "TRANSACTION_DISPUTE", f"Tx {tx_id}: {reason}", "HIGH", "OPEN", timestamp),
        )
        cur.execute(
            "UPDATE transactions SET status = 'DISPUTED' WHERE tx_id = ? AND customer_id = ?",
            (tx_id, customer_id),
        )
        result_msg = (
            f"✅ **2FA Authorized & Executed (`{approval_id}`)**: Formal Dispute Ticket **`{ticket_id}`** opened for `{tx_id}`. "
            f"Ledger status updated to `DISPUTED` with Zero-Liability provisional credit review."
        )

    cur.execute(
        "UPDATE pending_approvals SET status = 'APPROVED', officer_note = ? WHERE approval_id = ?",
        (note_clean, approval_id),
    )

    cur.execute("SELECT full_name, account_number, account_type FROM accounts WHERE customer_id = ?", (customer_id,))
    acc_info = cur.fetchone()
    conn.commit()
    conn.close()

    receipt = {
        "approval_id": approval_id,
        "ticket_id": ticket_id,
        "customer_id": customer_id,
        "customer_name": acc_info[0] if acc_info else customer_id,
        "masked_account": acc_info[1] if acc_info else "XXXX-XXXX",
        "action_type": action_type,
        "summary": summary,
        "before_state": before_state,
        "after_state": after_state,
        "risk_score": risk_score,
        "officer_note": note_clean,
        "timestamp": timestamp,
    }
    return result_msg, receipt

def simulate_live_fraud_event(customer_id: str) -> tuple[str, str, float]:
    """Inject a real-time anomalous transaction into SQLite for live demo simulation."""
    merchants = [
        ("Vortex Offshore Wire Ltd", "High-Risk Wire", 3890.00),
        ("Zurich Luxury Watch Co", "Overseas Retail", 4120.50),
        ("ApexBit Crypto Gateway", "High-Risk Crypto", 2780.00),
    ]
    merchant, category, amount = random.choice(merchants)
    tx_id = f"TX-{random.randint(950, 999)}"
    today = datetime.now().strftime("%Y-%m-%d")

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT OR REPLACE INTO transactions VALUES (?, ?, ?, ?, ?, ?, ?)",
        (tx_id, customer_id, today, merchant, category, -amount, "FLAGGED_FRAUD"),
    )
    conn.commit()
    conn.close()
    return tx_id, merchant, amount

def calculate_emi(principal: float, annual_rate_percent: float, tenure_months: int) -> str:
    """Calculate exact monthly loan EMI, total interest, and total payable amount."""
    if principal <= 0 or tenure_months <= 0:
        return "Principal and tenure must be positive numbers."
    monthly_rate = (annual_rate_percent / 12) / 100
    if monthly_rate == 0:
        emi = principal / tenure_months
    else:
        emi = principal * monthly_rate * ((1 + monthly_rate) ** tenure_months) / (((1 + monthly_rate) ** tenure_months) - 1)
    total_payment = emi * tenure_months
    total_interest = total_payment - principal
    return (
        f"Loan Principal: ${principal:,.2f} | Rate: {annual_rate_percent}% p.a. | Tenure: {tenure_months} months\n"
        f"-> Monthly EMI: ${emi:,.2f}\n"
        f"-> Total Interest: ${total_interest:,.2f}\n"
        f"-> Total Repayment: ${total_payment:,.2f}"
    )

def check_loan_eligibility(customer_id: str, requested_amount: float) -> str:
    """Evaluate pre-approved personal or home loan eligibility based on customer credit score and balance."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT credit_score, balance FROM accounts WHERE customer_id = ?", (customer_id,))
    row = cur.fetchone()
    conn.close()
    if not row:
        return "Customer record not found."
    score, balance = row
    max_eligible = balance * 5 if score >= 750 else balance * 2.5
    apr = 8.25 if score >= 750 else 12.75
    status = "PRE-APPROVED" if requested_amount <= max_eligible and score >= 700 else "MANUAL UNDERWRITING REQUIRED"
    return (
        f"Eligibility Status: {status} | Credit Score: {score} | "
        f"Max Pre-Approved Limit: ${max_eligible:,.2f} | Indicative APR: {apr}%"
    )

def search_bank_policy_kb(topic: str) -> str:
    """Search official bank policies on wire transfers, overdraft fees, KYC, and international usage."""
    kb = {
        "wire": "Domestic wires before 4:00 PM EST settle same-day ($15 fee). International SWIFT wires take 1-3 business days ($35 fee).",
        "overdraft": "Premier Checking includes a $100 grace buffer ($0 fee). Standard Savings incurs a $35 overdraft fee immediately.",
        "international": "Zero foreign transaction fees on Premier accounts; 2.5% FX fee on Standard accounts.",
        "fraud": "Zero-liability protection applies to all unauthorized card transactions reported within 60 days of statement date."
    }
    topic_lower = topic.lower()
    matches = [v for k, v in kb.items() if k in topic_lower]
    return "\n".join(matches) if matches else "Standard Policy: 24/7 customer support covers all retail accounts. Escalate complex regulatory items to a human branch officer."