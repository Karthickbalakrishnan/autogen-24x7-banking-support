# 🏦 Apex Global Bank — 24/7 Multi-Agent AI Customer Support System

An enterprise-grade, **24/7 Retail Banking Customer Care & Security Concierge** built with **Microsoft AutoGen (`autogen-agentchat`)**, **SQLite**, and **Streamlit**. 

Unlike single-prompt chatbots that only answer static FAQs, this system coordinates a specialized swarm of autonomous agents governed by the **RCTFR** (**R**ole, **C**ontext, **T**ask, **F**ormat, **R**ules) framework, backed by a real-time SQLite core banking ledger and protected by a **2-Factor Human-in-the-Loop (HITL) Authorization Gate** for all state-mutating operations.

---

## ✨ Key Features

* **Multi-Agent Swarm Orchestration (`SelectorGroupChat`):** Dynamically routes customer requests across four specialized agents without forcing the user to repeat context.
* **RCTFR Prompt Governance:** Every agent is strictly bounded by **R**ole, **C**ontext, **T**ask, **F**ormat, and **R**ules to prevent hallucinated account figures or unauthorized actions.
* **2-Factor Human-in-the-Loop (HITL) Security Gate:**
  * **Read-Only Operations** (balances, ledgers, EMI math, policy lookups) execute instantaneously.
  * **High-Risk Mutations** (card freezes/unfreezes and formal fraud disputes) are intercepted, assigned a **Risk Score (`0–100`)**, and staged in an **Above-the-Fold 2FA Authorization Dock** displaying a **Before → After State Diff** until explicitly approved or rejected by the customer.
* **Live Fraud Attack Simulator:** One-click security simulation (`🚨 Simulate Live Fraud Attack`) injects an anomalous high-risk merchant charge into SQLite and triggers immediate autonomous triage and lockdown staging.
* **Multi-Customer Persona Switcher:** Instant switching between contrasting customer tiers (`CUST-1001` Premier Checking · FICO 765 vs. `CUST-1002` Standard Savings · FICO 640) to demonstrate live database-grounded credit and fee rules.
* **1-Click Official Audit Receipt:** Generates a downloadable Markdown incident dossier (`Apex_Audit_Receipt_APR-XXXXXX.md`) upon 2FA approval.
* **WCAG 2.1 AA Accessible FinTech UI:** High-contrast light-mode editorial layout, visible keyboard `:focus-visible` outlines, `42px+` touch targets, and semantic ARIA status regions.

---

## 🧠 Multi-Agent Swarm Architecture

| Agent Name | UI Display Label | Core Responsibility | Equipped Tools |
| :--- | :--- | :--- | :--- |
| **`Triage_Router`** | Triage Concierge | Frontline intake; classifies intent and routes to the right specialist. | None (Pure orchestration) |
| **`Account_Ops_Agent`** | Account Operations | Queries balances, transaction history, and stages card freeze/unfreeze requests. | `get_account_summary`, `get_recent_transactions`, `toggle_card_freeze` |
| **`Fraud_Dispute_Agent`** | Fraud & Dispute Officer | Investigates flagged charges, cites Zero-Liability policies, and stages disputes. | `get_recent_transactions`, `toggle_card_freeze`, `create_dispute_ticket`, `search_bank_policy_kb` |
| **`Loan_Advisory_Agent`** | Credit & Policy Advisor | Computes exact loan EMIs, evaluates credit eligibility, and explains bank rules. | `calculate_emi`, `check_loan_eligibility`, `search_bank_policy_kb` |

### Execution & HITL Workflow

```text
User Query / Live Fraud Alert
          │
          ▼
   [ Triage_Router ]  ──► Identifies intent & delegates via SelectorGroupChat
          │
          ├──► Read-Only Intent ──► Executes DB/Math Tool ──► Instant Response
          │
          └──► State-Mutating Intent (Freeze Card / File Dispute)
                    │
                    ▼
           Stages in `pending_approvals` (Risk Score + Before/After Diff)
                    │
                    ▼
         [ 2FA HITL Security Gate ] ──► User clicks Approve or Reject
                    │
        ┌───────────┴───────────┐
        ▼                       ▼
  [ APPROVED ]            [ REJECTED ]
  Mutates SQLite          Aborts safely,
  Ledger & Card +         logs audit note,
  Generates Receipt       no state change

  🚀 Quickstart Setup
1. Clone & Create Virtual Environment
(Note: Ensure the project folder path does not contain colons : so Python venv initializes cleanly.)

Bash
git clone <your-repo-url>
cd 24x7_Multi-Agent_Banking_Customer_Support_System
python3 -m venv venv
source venv/bin/activate
2. Install Dependencies
Bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
3. Configure Environment Variables
Copy .env.example to .env and add your OpenAI API key:

Bash
cp .env.example .env
# Edit .env and set: OPENAI_API_KEY=sk-your-actual-key-here
4. Launch the 24/7 Portal
Bash
python -m streamlit run app.py
🧪 Demo Test Scenarios
Read-Only Balance & Ledger Check: Ask "Check my current balance and last 4 transactions." — Executes immediately with 0 Pending HITL approvals.

Dynamic Credit Eligibility Contrast: Ask "Am I eligible for a $25,000 loan? Calculate EMI for 36 months at 8.25%." as Aarav Sharma (CUST-1001) (PRE-APPROVED), then switch the sidebar profile to Priya Nair (CUST-1002) and repeat (MANUAL UNDERWRITING REQUIRED).

Live Fraud Interception & 2FA Approval: Click 🚨 Simulate Live Fraud Attack in the sidebar, review the Risk Score (91/100) and Before → After State Diff, click ✅ Authorize All, and download the official audit receipt.

HITL Rejection Guardrail: Type "Unfreeze my debit card" and click ❌ Reject on the staged authorization card to verify that the card safely remains FROZEN.
