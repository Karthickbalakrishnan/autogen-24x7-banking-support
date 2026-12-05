# 🏦 Apex Global Bank — 24/7 Multi-Agent Banking Support

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.39%2B-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Microsoft AutoGen](https://img.shields.io/badge/Microsoft_AutoGen-0.4%2B-5C2D91)](https://microsoft.github.io/autogen/stable/)
[![SQLite](https://img.shields.io/badge/SQLite-Core_Ledger-003B57?logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**Apex Global Bank** is an enterprise-style, 24/7 retail banking customer-support platform built with **Microsoft AutoGen**, **Streamlit**, and **SQLite**. It uses a coordinated team of specialized AI agents, real-time account tools, and a human-in-the-loop approval gate for sensitive actions.

Instead of relying on a single general-purpose prompt, the system routes requests through an accountable multi-agent workflow:

- account balances and transaction history;
- card freeze and unfreeze requests;
- fraud investigation and dispute handling;
- loan calculations and eligibility screening;
- banking policy questions; and
- live security-scenario simulation.

> **Project status:** This repository is a demonstration application using simulated customers and a local SQLite database. It is not production banking software and must not be used to process real customer data or perform actual financial transactions.

---

## Table of Contents

- [Highlights](#-highlights)
- [Architecture](#-architecture)
- [Agent Team](#-agent-team)
- [Human-in-the-Loop Security Flow](#-human-in-the-loop-security-flow)
- [Screens and User Experience](#-screens-and-user-experience)
- [Technology Stack](#-technology-stack)
- [Repository Structure](#-repository-structure)
- [Getting Started](#-getting-started)
- [Demo Scenarios](#-demo-scenarios)
- [Database Schema](#-database-schema)
- [Security and Responsible Use](#-security-and-responsible-use)
- [Known Limitations](#-known-limitations)
- [Contributing](#-contributing)
- [License](#-license)

---

## ✨ Highlights

- **Multi-agent routing** — `Triage_Router` delegates work to the appropriate specialist using `SelectorGroupChat`.
- **Prompt governance** — RCTFR instructions define each agent's role, context, task, format, and rules.
- **Two-factor HITL approval** — high-risk card and dispute actions are staged before execution rather than applied automatically.
- **Risk scoring** — staged actions include a 0–100 risk score, risk level, summary, and before/after state.
- **Live fraud simulator** — injects a simulated flagged transaction and prepares a fraud-response workflow.
- **Customer persona switching** — demonstrates different balances, card statuses, credit profiles, and loan outcomes.
- **Audit receipts** — approved actions can produce a downloadable Markdown incident and authorization record.
- **Accessible interface** — uses visible focus styles, large controls, semantic status regions, and a high-contrast light theme.
- **Transparent execution trace** — agent handoffs, tool calls, and timing information can be viewed in the Streamlit interface.

---

## 🧠 Architecture

```text
                         ┌─────────────────────────────┐
                         │  Streamlit Customer Portal  │
                         │  Chat · Personas · Audit UI │
                         └──────────────┬──────────────┘
                                        │
                                        ▼
                         ┌─────────────────────────────┐
                         │      Microsoft AutoGen      │
                         │       SelectorGroupChat     │
                         └──────────────┬──────────────┘
                                        │
              ┌─────────────────────────┼─────────────────────────┐
              ▼                         ▼                         ▼
  ┌───────────────────┐   ┌──────────────────────┐   ┌────────────────────┐
  │ Account Operations│   │ Fraud & Dispute      │   │ Credit & Policy    │
  │ Balance · Ledger  │   │ Freeze · Dispute     │   │ EMI · Eligibility  │
  └─────────┬─────────┘   └──────────┬───────────┘   └─────────┬──────────┘
            │                        │                           │
            └────────────────────────┼───────────────────────────┘
                                     ▼
                         ┌─────────────────────────────┐
                         │       SQLite Core DB        │
                         │ Accounts · Transactions     │
                         │ Tickets · Approval Queue    │
                         └─────────────────────────────┘
```

The application initializes `bank_core.db` on startup. Account profiles, transactions, tickets, and pending approvals are stored locally and refreshed from the database for the active customer persona.

---

## 🤖 Agent Team

| Agent | Responsibility | Tools |
| :--- | :--- | :--- |
| **`Triage_Router`** | Identifies the customer's intent and routes the request. | No tools |
| **`Account_Ops_Agent`** | Returns account summaries and transaction history; stages card actions. | `get_account_summary`, `get_recent_transactions`, `toggle_card_freeze` |
| **`Fraud_Dispute_Agent`** | Investigates suspicious activity and stages fraud disputes and card security actions. | `get_recent_transactions`, `toggle_card_freeze`, `create_dispute_ticket`, `search_bank_policy_kb` |
| **`Loan_Advisory_Agent`** | Calculates EMI, estimates loan eligibility, and searches policy guidance. | `calculate_emi`, `check_loan_eligibility`, `search_bank_policy_kb` |

The agents use RCTFR prompt boundaries for consistent behavior:

- **R — Role:** defines the agent's professional function.
- **C — Context:** includes the authenticated demonstration customer ID.
- **T — Task:** specifies the operations the agent may perform.
- **F — Format:** controls concise, structured responses.
- **R — Rules:** prohibits fabricated data and requires approval for state mutations.

---

## 🔐 Human-in-the-Loop Security Flow

```text
User request or fraud alert
          │
          ▼
Triage_Router identifies intent
          │
          ├── Read-only query ──► Tool executes ──► Response
          │
          └── Sensitive action ──► Approval record created
                                      │
                                      ▼
                            HITL authorization dock
                                      │
                         ┌────────────┴────────────┐
                         ▼                         ▼
                     Approved                   Rejected
                         │                         │
                         ▼                         ▼
                 Update SQLite                 Keep state unchanged
                 Create ticket/receipt        Record rejection audit note
```

Sensitive operations are not committed directly by an agent:

1. The agent stages the action in `pending_approvals`.
2. The UI displays the approval ID, risk score, and before/after state.
3. The customer approves or rejects the action.
4. On approval, the Streamlit application updates the SQLite ledger or card state.
5. For disputes, it creates a support ticket and marks the transaction as disputed.
6. A downloadable audit receipt is generated after an approved action.

Read-only operations such as balance checks, recent transactions, EMI calculations, eligibility checks, and policy lookups can execute directly.

---

## 🖥️ Screens and User Experience

The Streamlit interface provides:

- **Support Concierge:** conversational access to the complete agent team.
- **Core Ledger & HITL Audit:** account metrics, pending approvals, recent transactions, and support tickets.
- **Multi-Agent Trace:** agent handoffs and tool execution details.
- **Customer Persona Switcher:** switch between the two seeded demonstration profiles.
- **Live Fraud Simulation:** create an anomalous transaction and trigger an urgent support prompt.
- **Quick Prompts:** launch common balance, dispute, loan, and policy scenarios.
- **Model Selection:** choose `gpt-4o-mini` or `gpt-4o` for the AutoGen workflow.

### Demo Personas

| Customer ID | Name | Account | FICO Score | Initial Balance | Card |
| :--- | :--- | :--- | ---: | ---: | :--- |
| `CUST-1001` | Aarav Sharma | Premier Checking | 765 | $14,250.75 | ACTIVE |
| `CUST-1002` | Priya Nair | Standard Savings | 640 | $2,180.40 | ACTIVE |

---

## 🧰 Technology Stack

| Component | Purpose |
| :--- | :--- |
| Python 3.10+ | Primary application language |
| Microsoft AutoGen AgentChat | Multi-agent orchestration and tool calling |
| Streamlit | Interactive web interface |
| SQLite | Local accounts, ledger, tickets, and approval queue |
| OpenAI API | Large language model for agent reasoning |
| Pandas | Tabular ledger and audit presentation |
| python-dotenv | Loading local environment variables |

Core dependencies are defined in [`requirements.txt`](requirements.txt).

---

## 📁 Repository Structure

```text
.
├── app.py              # Streamlit UI, session state, workflow, and HITL controls
├── agents.py           # AutoGen participant definitions and team orchestration
├── tools.py            # Banking tools, approval staging, execution, and receipts
├── database.py         # SQLite connection, schema initialization, and seed data
├── bank_core.db        # Local demonstration database
├── requirements.txt    # Python dependencies
├── LICENSE             # MIT license
└── README.md           # Project documentation
```

---

## 🚀 Getting Started

### Prerequisites

- Python 3.10 or later
- An OpenAI API key
- An internet connection for model access
- A terminal and a modern web browser

### 1. Clone the repository

```bash
git clone https://github.com/Karthickbalakrishnan/autogen-24x7-banking-support.git
cd autogen-24x7-banking-support
```

### 2. Create and activate a virtual environment

**macOS/Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows PowerShell:**

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

> Use a local project path without a colon in directory names. This reduces initialization issues for virtual environments on some Windows systems.

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Configure the OpenAI API key

Create a file named `.env` in the project root:

```dotenv
OPENAI_API_KEY=sk-your-api-key-here
```

On startup, `app.py` checks both the project `.env` file and the parent directory for environment configuration.

You can also set the variable directly for the current terminal session:

**macOS/Linux:**

```bash
export OPENAI_API_KEY="sk-your-api-key-here"
```

**Windows PowerShell:**

```powershell
$env:OPENAI_API_KEY="sk-your-api-key-here"
```

### 5. Launch the application

```bash
streamlit run app.py
```

Open the local URL printed by Streamlit, typically `http://localhost:8501`.

---

## 🧪 Demo Scenarios

### 1. Account and transaction review

Ask:

```text
Check my balance and last 4 transactions.
```

Expected behavior: the account specialist retrieves live SQLite data and presents a concise result without creating a pending approval.

### 2. Compare loan eligibility

Ask:

```text
Am I eligible for a $25,000 loan? Calculate the EMI for 36 months at 8.25%.
```

Switch between `CUST-1001` and `CUST-1002` to observe the impact of account balance and credit score on the result.

### 3. Freeze a card

Ask:

```text
Freeze my debit card.
```

Review the staged approval card, examine the before/after state and risk level, then approve or reject.

### 4. Investigate a fraudulent charge

Use **Simulate Live Fraud Attack** in the sidebar, then follow the generated urgent security prompt.

The workflow can stage:

- a card freeze request;
- a formal transaction dispute; and
- a high-risk approval record.

Approve or reject each staged action to observe the resulting database changes.

### 5. Review banking policies

Ask:

```text
What are my overdraft and international transaction fee policies?
```

The policy tool provides static demonstration guidance for wires, overdrafts, international fees, and zero-liability protections.

---

## 🗄️ Database Schema

| Table | Purpose |
| :--- | :--- |
| `accounts` | Customer profile, account type, balance, credit score, card number suffix, and card status |
| `transactions` | Ledger entries, merchant details, categories, amounts, and statuses |
| `tickets` | Escalations and formal support/dispute tickets |
| `pending_approvals` | Staged mutations, risk metadata, state diffs, status, and audit notes |

The database is initialized automatically through `database.py`. Seeded records are inserted only when the `accounts` table is empty.

---

## 🛡️ Security and Responsible Use

- Never commit API keys or real credentials to Git.
- Keep `.env` excluded through `.gitignore`.
- This prototype does not implement real customer authentication or PCI-compliant payment handling.
- The persona switcher is a demonstration feature and does not represent verified identity authorization.
- Replace static policy and risk rules with reviewed, institution-approved controls before any real-world use.
- Add server-side authentication, authorization, auditing, encryption, secrets management, and durable approval persistence for production deployments.
- Do not enter real account numbers, passwords, PINs, Social Security numbers, or payment credentials.

---

## ⚠️ Known Limitations

- The SQLite database is local and not horizontally scalable or HA-ready.
- Approval is a UI-level demonstration; it is not a cryptographically verified two-factor authentication system.
- Bank policy text is static in `tools.py` and is not connected to a governed knowledge-management system.
- Loan eligibility uses simplified credit-score and balance rules.
- Risk scores are deterministic or scenario-driven demo values, not regulatory fraud models.
- Agent outcomes depend on the selected OpenAI model and may vary with model behavior.
- This project is not suitable for regulated financial operations without significant engineering and compliance review.

---

## 🤝 Contributing

Contributions that improve documentation, tests, accessibility, database design, agent guardrails, or configuration are welcome.

1. Fork the repository.
2. Create a focused feature branch.
3. Make your changes with clear commit messages.
4. Test the Streamlit application and database workflow.
5. Open a pull request describing the motivation and verification performed.

Please do not submit real customer or payment data in issues, tests, or pull requests.

---

## 📄 License

This project is licensed under the **MIT License**. See [`LICENSE`](LICENSE) for details.

Copyright © 2026 Karthick Balakrishnan.