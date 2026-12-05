import os
import time
import asyncio
import sqlite3
from pathlib import Path
import pandas as pd
import streamlit as st
from database import init_db, DB_PATH
from agents import build_banking_team
from tools import execute_approved_action, simulate_live_fraud_event

# Load .env safely (checks current folder and parent folder)
BASE_DIR = Path(__file__).resolve().parent
for candidate in [BASE_DIR / ".env", BASE_DIR.parent / ".env"]:
    if candidate.exists():
        for line in candidate.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
        break

init_db()

st.set_page_config(
    page_title="Apex Bank | 24/7 Accessible AI Concierge",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded",
)

# WCAG 2.1 AA Compliant Light-Mode FinTech Design System (Material 3 / Fluent 2)
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        color: #0F172A;
        line-height: 1.5;
    }

    /* Hide default Streamlit deploy chrome */
    #MainMenu, footer, [data-testid="stToolbar"] { visibility: hidden; height: 0; }
    header[data-testid="stHeader"] { background: transparent; height: 0; }

    /* WCAG 2.1 AA Focus Ring for Keyboard Accessibility */
    button:focus-visible, input:focus-visible, select:focus-visible, [tabindex]:focus-visible {
        outline: 2.5px solid #1D4ED8 !important;
        outline-offset: 2px !important;
    }

    .stApp { background-color: #FFFFFF; }
    .block-container {
        padding-top: 1.4rem !important;
        padding-bottom: 2.2rem !important;
        max-width: 1160px;
    }

    /* Sidebar Surface */
    section[data-testid="stSidebar"] {
        background-color: #F8FAFC !important;
        border-right: 1px solid #CBD5E1;
    }
    section[data-testid="stSidebar"] .block-container {
        padding-top: 1.2rem !important;
    }

    .bank-brand {
        display: flex;
        align-items: center;
        gap: 10px;
        padding-bottom: 0.75rem;
        border-bottom: 1px solid #CBD5E1;
        margin-bottom: 0.85rem;
    }
    .bank-logo {
        width: 38px;
        height: 38px;
        border-radius: 10px;
        background: #1E3A8A;
        color: #FFFFFF;
        display: flex;
        align-items: center;
        justify-content: center;
        font-weight: 700;
        font-size: 16px;
    }
    .bank-title { font-size: 16px; font-weight: 700; color: #0F172A; line-height: 1.2; }
    .bank-subtitle { font-size: 11px; font-weight: 600; color: #475569; text-transform: uppercase; letter-spacing: 0.6px; }

    /* High-Contrast Virtual Debit Card */
    .virtual-card {
        background: linear-gradient(135deg, #0F172A 0%, #1E293B 58%, #1E40AF 100%);
        color: #FFFFFF;
        border-radius: 14px;
        padding: 16px 18px;
        margin: 10px 0 14px 0;
        box-shadow: 0 8px 20px -6px rgba(15, 23, 42, 0.28);
    }
    .vc-top { display: flex; justify-content: space-between; align-items: center; font-size: 11px; color: #E2E8F0; font-weight: 600; letter-spacing: 0.5px; }
    .vc-balance-label { font-size: 11.5px; color: #CBD5E1; margin-top: 10px; }
    .vc-balance { font-size: 25px; font-weight: 700; color: #FFFFFF; letter-spacing: -0.5px; margin-top: 2px; }
    .vc-bottom { display: flex; justify-content: space-between; align-items: center; margin-top: 12px; padding-top: 10px; border-top: 1px solid rgba(255,255,255,0.18); font-size: 12px; color: #F8FAFC; }

    .pill-active { background: #DCFCE7; color: #14532D; padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; }
    .pill-frozen { background: #DBEAFE; color: #1E3A8A; padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; }
    .env-badge-ok { background: #F0FDF4; border: 1px solid #86EFAC; color: #14532D; padding: 6px 10px; border-radius: 8px; font-size: 12px; font-weight: 600; margin-bottom: 10px; }
    .env-badge-err { background: #FEF2F2; border: 1px solid #FCA5A5; color: #7F1D1D; padding: 6px 10px; border-radius: 8px; font-size: 12px; font-weight: 600; margin-bottom: 10px; }

    /* Live Agent Choreography Bar */
    .choreo-bar {
        display: grid;
        grid-template-columns: repeat(4, 1fr);
        gap: 10px;
        margin-bottom: 16px;
    }
    .choreo-step {
        background: #F8FAFC;
        border: 1px solid #CBD5E1;
        border-radius: 10px;
        padding: 10px 14px;
    }
    .choreo-step-active {
        background: #EFF6FF;
        border: 1.5px solid #1D4ED8;
    }
    .choreo-step-warn {
        background: #FFFBEB;
        border: 1.5px solid #B45309;
    }
    .choreo-label { font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.4px; color: #475569; }
    .choreo-step-active .choreo-label { color: #1E40AF; }
    .choreo-step-warn .choreo-label { color: #92400E; }
    .choreo-val { font-size: 13.5px; font-weight: 700; color: #0F172A; margin-top: 3px; }

    /* Above-the-Fold 2-Factor HITL Dock */
    .hitl-dock-banner {
        background: #FFFBEB;
        border: 2px solid #D97706;
        border-radius: 12px;
        padding: 14px 18px;
        margin-bottom: 14px;
    }
    .hitl-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }
    .hitl-title { font-size: 14.5px; font-weight: 700; color: #78350F; }
    .hitl-badges { display: flex; gap: 6px; }
    .hitl-risk { background: #FEE2E2; color: #7F1D1D; border: 1px solid #F87171; padding: 2px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; }
    .hitl-score { background: #FEF3C7; color: #78350F; border: 1px solid #FBBF24; padding: 2px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; }
    .diff-box {
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 10px;
        background: #FFFFFF;
        border: 1px solid #F59E0B;
        border-radius: 8px;
        padding: 8px 12px;
        margin-top: 8px;
        font-size: 13px;
        color: #0F172A;
    }
    .diff-before { color: #B91C1C; font-weight: 600; text-decoration: line-through; }
    .diff-after { color: #15803D; font-weight: 700; }

    .hero-banner {
        background: #F8FAFC;
        border: 1px solid #CBD5E1;
        border-radius: 14px;
        padding: 16px 20px;
        margin-bottom: 14px;
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    .hero-title { font-size: 19px; font-weight: 700; color: #0F172A; margin: 0; }
    .hero-desc { font-size: 13px; color: #334155; margin-top: 3px; }
    .live-indicator { display: inline-flex; align-items: center; gap: 7px; background: #FFFFFF; border: 1px solid #CBD5E1; padding: 6px 12px; border-radius: 999px; font-size: 12px; font-weight: 700; color: #0F172A; }
    .dot-green { width: 9px; height: 9px; background: #15803D; border-radius: 50%; }

    /* Accessible Segmented Tabs (42px touch target) */
    .stTabs [data-baseweb="tab-list"] { gap: 8px; background-color: #F1F5F9; padding: 5px; border-radius: 10px; border-bottom: none; }
    .stTabs [data-baseweb="tab"] { height: 40px; border-radius: 8px; padding: 0 18px; font-size: 13.5px; font-weight: 600; color: #334155; border: none !important; }
    .stTabs [aria-selected="true"] { background-color: #FFFFFF !important; color: #0F172A !important; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }

    /* High-Contrast Sidebar Buttons (42px min-height for WCAG touch target) */
    section[data-testid="stSidebar"] .stButton > button {
        min-height: 42px;
        background-color: #FFFFFF;
        color: #0F172A;
        border: 1px solid #CBD5E1;
        border-radius: 8px;
        font-size: 13px;
        font-weight: 600;
        text-align: left;
        justify-content: flex-start;
        padding: 8px 12px;
    }
    section[data-testid="stSidebar"] .stButton > button:hover {
        border-color: #1D4ED8;
        color: #1E3A8A;
        background-color: #EFF6FF;
    }

    /* High-Contrast Crimson Primary Alert Button (6.4:1 contrast) */
    section[data-testid="stSidebar"] .stButton > button[kind="primary"] {
        background-color: #B91C1C !important;
        color: #FFFFFF !important;
        border: 1px solid #991B1B !important;
        justify-content: center;
        font-weight: 700;
    }
    section[data-testid="stSidebar"] .stButton > button[kind="primary"]:hover {
        background-color: #991B1B !important;
        color: #FFFFFF !important;
    }

    /* Chat Message Containers */
    [data-testid="stChatMessage"] {
        background-color: #F8FAFC;
        border: 1px solid #CBD5E1;
        border-radius: 12px;
        padding: 14px 16px;
        margin-bottom: 10px;
    }
</style>
""", unsafe_allow_html=True)

# Clean Customer Persona Labels (No Sidebar Clipping)
PERSONAS = {
    "CUST-1001": "Aarav Sharma · Premier (765)",
    "CUST-1002": "Priya Nair · Standard (640)",
}

AGENT_DISPLAY_NAMES = {
    "Triage_Router": "Triage Concierge",
    "Account_Ops_Agent": "Account Operations",
    "Fraud_Dispute_Agent": "Fraud & Dispute Officer",
    "Loan_Advisory_Agent": "Credit & Policy Advisor",
    "Standby": "Standby",
}

if "customer_id" not in st.session_state:
    st.session_state.customer_id = "CUST-1001"
if "chat_history" not in st.session_state:
    st.session_state.chat_history = {
        cid: [
            {
                "role": "assistant",
                "content": "Welcome to **Apex Global Bank 24/7 AI Concierge**. High-security actions (card freezes and fraud disputes) are protected by a **2-Factor Human-in-the-Loop (HITL) Approval Gate** before execution. How can I assist you today?"
            }
        ]
        for cid in PERSONAS
    }
if "agent_logs" not in st.session_state:
    st.session_state.agent_logs = []
if "last_run_meta" not in st.session_state:
    st.session_state.last_run_meta = {
        "triage": "Ready",
        "specialist": "Standby",
        "latency": "—",
        "tools_used": "0 tools",
    }
if "approved_receipts" not in st.session_state:
    st.session_state.approved_receipts = []

def load_live_account(cid):
    conn = sqlite3.connect(DB_PATH)
    acc = pd.read_sql_query("SELECT * FROM accounts WHERE customer_id = ?", conn, params=(cid,))
    txs = pd.read_sql_query("SELECT tx_id, date, merchant, category, amount, status FROM transactions WHERE customer_id = ? ORDER BY date DESC, tx_id DESC", conn, params=(cid,))
    tkts = pd.read_sql_query("SELECT * FROM tickets WHERE customer_id = ? ORDER BY created_at DESC", conn, params=(cid,))
    aprs = pd.read_sql_query("SELECT * FROM pending_approvals WHERE customer_id = ? ORDER BY created_at DESC", conn, params=(cid,))
    conn.close()
    return acc, txs, tkts, aprs

# Sidebar: Persona Switcher, Virtual Card & Fraud Simulator
with st.sidebar:
    st.markdown("""
    <header class="bank-brand" role="banner">
        <div class="bank-logo" aria-hidden="true">AB</div>
        <div>
            <div class="bank-title">Apex Global Bank</div>
            <div class="bank-subtitle">24/7 Autonomous Support</div>
        </div>
    </header>
    """, unsafe_allow_html=True)

    if os.getenv("OPENAI_API_KEY"):
        st.markdown('<div class="env-badge-ok" role="status">● API Key Connected (.env)</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="env-badge-err" role="alert">● Missing OPENAI_API_KEY in .env</div>', unsafe_allow_html=True)

    selected_cid = st.selectbox(
        "Active Customer Profile",
        options=list(PERSONAS.keys()),
        format_func=lambda k: PERSONAS[k],
        index=list(PERSONAS.keys()).index(st.session_state.customer_id),
    )
    if selected_cid != st.session_state.customer_id:
        st.session_state.customer_id = selected_cid
        st.rerun()

    acc_df, txs_df, tkts_df, aprs_df = load_live_account(st.session_state.customer_id)
    if not acc_df.empty:
        row = acc_df.iloc[0]
        pill_cls = "pill-active" if row["card_status"] == "ACTIVE" else "pill-frozen"
        st.markdown(f"""
        <section class="virtual-card" aria-label="Account Summary Card">
            <div class="vc-top">
                <span>{row['account_type'].upper()}</span>
                <span>FICO {row['credit_score']}</span>
            </div>
            <div class="vc-balance-label">Available Balance</div>
            <div class="vc-balance">${row['balance']:,.2f}</div>
            <div class="vc-bottom">
                <span>{row['full_name']} · •••• {row['card_last4']}</span>
                <span class="{pill_cls}">{row['card_status']}</span>
            </div>
        </section>
        """, unsafe_allow_html=True)

    pending_rows = aprs_df[aprs_df["status"] == "PENDING"] if not aprs_df.empty else pd.DataFrame()
    pending_count = len(pending_rows)

    st.markdown("##### Live Security Simulation")
    if st.button("🚨 Simulate Live Fraud Attack", type="primary", use_container_width=True):
        tx_id, merchant, amt = simulate_live_fraud_event(st.session_state.customer_id)
        st.toast(f"Security Alert: ${amt:,.2f} flagged at {merchant} ({tx_id})", icon="🚨")
        st.session_state.pending_prompt = (
            f"URGENT SECURITY ALERT: I just got a notification for an unauthorized ${amt:,.2f} charge at "
            f"{merchant} (Transaction {tx_id}). Inspect my transactions, freeze my card, and dispute this charge immediately!"
        )
        st.rerun()

    model_choice = st.selectbox("Reasoning Model", ["gpt-4o-mini", "gpt-4o"], index=0)

    st.markdown("##### Quick Test Scenarios")
    quick_prompts = [
        ("💳", "Balance & Recent Ledger", "Check my balance and last 4 transactions."),
        ("🛡️", "Freeze & Dispute TX-904", "I don't recognize the $2,450 Unknown Crypto Exchange charge! Freeze my card and dispute it."),
        ("📊", "Loan Eligibility ($25,000)", "Am I eligible for a $25,000 loan? Calculate EMI for 36 months at 8.25%."),
        ("📘", "Overdraft & FX Policies", "What are my overdraft and international foreign transaction fee policies?")
    ]
    for icon, label, full_prompt in quick_prompts:
        if st.button(f"{icon}  {label}", use_container_width=True):
            st.session_state.pending_prompt = full_prompt

    st.markdown("<div style='height: 6px;'></div>", unsafe_allow_html=True)
    if st.button("↺  Reset Current Profile Chat", use_container_width=True):
        st.session_state.chat_history[st.session_state.customer_id] = [
            st.session_state.chat_history[st.session_state.customer_id][0]
        ]
        st.session_state.agent_logs = []
        st.rerun()

# Top Workspace Header
st.markdown("""
<section class="hero-banner" aria-label="Workspace Header">
    <div>
        <h1 class="hero-title">24/7 Intelligent Banking Concierge</h1>
        <div class="hero-desc">Multi-Agent AutoGen Swarm · 2-Factor HITL Authorization</div>
    </div>
    <div class="live-indicator" role="status" aria-live="polite">
        <span class="dot-green" aria-hidden="true"></span>
        <span>Swarm & HITL Active</span>
    </div>
</section>
""", unsafe_allow_html=True)

# Live Agent Choreography Bar
meta = st.session_state.last_run_meta
gate_cls = "choreo-step-warn" if pending_count > 0 else "choreo-step"
gate_text = f"{pending_count} Action(s) Awaiting 2FA" if pending_count > 0 else "Clear (0 Pending)"
spec_label = AGENT_DISPLAY_NAMES.get(meta["specialist"], meta["specialist"])
spec_cls = "choreo-step-active" if meta["specialist"] != "Standby" else "choreo-step"

st.markdown(f"""
<section class="choreo-bar" aria-label="Agent Swarm Choreography Status" aria-live="polite">
    <div class="choreo-step choreo-step-active">
        <div class="choreo-label">1. Triage Router</div>
        <div class="choreo-val">{meta['triage']}</div>
    </div>
    <div class="{spec_cls}">
        <div class="choreo-label">2. Active Specialist</div>
        <div class="choreo-val">{spec_label}</div>
    </div>
    <div class="{gate_cls}">
        <div class="choreo-label">3. HITL Security Gate</div>
        <div class="choreo-val">{gate_text}</div>
    </div>
    <div class="choreo-step">
        <div class="choreo-label">4. Swarm Telemetry</div>
        <div class="choreo-val">{meta['latency']} · {meta['tools_used']}</div>
    </div>
</section>
""", unsafe_allow_html=True)

# Segmented Tabs
tab_chat, tab_db, tab_trace = st.tabs([
    f"Support Concierge ({pending_count} Pending)" if pending_count else "Support Concierge",
    "Core Ledger & HITL Audit",
    "Multi-Agent Trace"
])

async def run_autogen_workflow(user_query: str):
    start_t = time.perf_counter()
    team = build_banking_team(st.session_state.customer_id, model_name=model_choice)
    result = await team.run(task=user_query)
    elapsed = f"{time.perf_counter() - start_t:.1f}s"

    trace_entries = []
    final_reply = "I'm sorry, I couldn't complete that request. Please try again."
    active_specialist = "Triage_Router"
    unique_tools_called = []

    for msg in result.messages:
        source = getattr(msg, "source", "system")
        content = getattr(msg, "content", "")

        if source in ("Account_Ops_Agent", "Fraud_Dispute_Agent", "Loan_Advisory_Agent"):
            active_specialist = source

        # Count only ToolCallRequestEvent items (exclude ToolCallExecutionEvent duplicates)
        if isinstance(content, list):
            step_tools = []
            for item in content:
                fn_name = getattr(item, "name", None)
                is_result = hasattr(item, "is_error") or hasattr(item, "call_id") and not hasattr(item, "arguments")
                if fn_name and not is_result:
                    unique_tools_called.append(fn_name)
                    step_tools.append(fn_name)
            if step_tools:
                trace_entries.append({"agent": source, "content": f"Invoked tool(s): `{', '.join(step_tools)}`"})
        elif isinstance(content, str) and content.strip():
            trace_entries.append({"agent": source, "content": content})
            if source != "user":
                cleaned = content.replace("TERMINATE", "").strip()
                if cleaned:
                    final_reply = cleaned

    count = len(unique_tools_called)
    tools_summary = f"{count} tool{'s' if count != 1 else ''}"
    st.session_state.last_run_meta = {
        "triage": "Intent Routed",
        "specialist": active_specialist,
        "latency": elapsed,
        "tools_used": tools_summary,
    }
    return final_reply, trace_entries

with tab_chat:
    # 1. ABOVE-THE-FOLD 2-FACTOR HITL AUTHORIZATION DOCK (Zero scrolling required!)
    if not pending_rows.empty:
        st.markdown("#### 🔐 Action Required: 2-Factor Customer Authorization")
        if len(pending_rows) > 1:
            if st.button(f"✅ Authorize All ({len(pending_rows)} Pending Actions)", type="primary", use_container_width=True):
                for _, apr in pending_rows.iterrows():
                    outcome, receipt = execute_approved_action(apr["approval_id"], "APPROVED", "Batch 2FA Approved")
                    st.session_state.chat_history[st.session_state.customer_id].append({"role": "assistant", "content": outcome})
                    st.session_state.agent_logs.append({"agent": "HITL_2FA_Gate", "content": outcome})
                    if receipt:
                        st.session_state.approved_receipts.insert(0, receipt)
                st.toast("All staged security actions authorized & executed.", icon="✅")
                st.rerun()

        for _, apr in pending_rows.iterrows():
            st.markdown(f"""
            <section class="hitl-dock-banner" aria-label="Authorization Request {apr['approval_id']}">
                <div class="hitl-header">
                    <span class="hitl-title">Action ID: {apr['approval_id']} · {apr['action_type']}</span>
                    <div class="hitl-badges">
                        <span class="hitl-score">RISK SCORE: {apr['risk_score']}/100</span>
                        <span class="hitl-risk">{apr['risk_level']}</span>
                    </div>
                </div>
                <div style="font-size: 13.5px; color: #451A03;"><strong>Operation:</strong> {apr['summary']}</div>
                <div class="diff-box">
                    <span><strong>Proposed Change:</strong></span>
                    <span class="diff-before">{apr['before_state']}</span>
                    <span aria-hidden="true">➔</span>
                    <span class="diff-after">{apr['after_state']}</span>
                </div>
            </section>
            """, unsafe_allow_html=True)

            note_val = st.text_input(
                f"Authorization note for {apr['approval_id']}",
                placeholder="Optional audit note (e.g., Confirmed unauthorized charge via SMS alert)",
                key=f"note_{apr['approval_id']}",
                label_visibility="collapsed",
            )

            col_ok, col_no, _ = st.columns([1.5, 1.5, 3.6])
            if col_ok.button(f"✅ Approve {apr['approval_id']}", key=f"ok_{apr['approval_id']}", use_container_width=True):
                outcome, receipt = execute_approved_action(apr["approval_id"], "APPROVED", note_val)
                st.session_state.chat_history[st.session_state.customer_id].append({"role": "assistant", "content": outcome})
                st.session_state.agent_logs.append({"agent": "HITL_2FA_Gate", "content": outcome})
                if receipt:
                    st.session_state.approved_receipts.insert(0, receipt)
                st.toast(f"Executed {apr['approval_id']} — Core Ledger Updated", icon="✅")
                st.rerun()

            if col_no.button(f"❌ Reject {apr['approval_id']}", key=f"no_{apr['approval_id']}", use_container_width=True):
                outcome, _ = execute_approved_action(apr["approval_id"], "REJECTED", note_val)
                st.session_state.chat_history[st.session_state.customer_id].append({"role": "assistant", "content": outcome})
                st.session_state.agent_logs.append({"agent": "HITL_2FA_Gate", "content": outcome})
                st.toast(f"Cancelled {apr['approval_id']}", icon="🛑")
                st.rerun()

        st.divider()

    # 2. 1-Click Incident Receipt Download Banner
    if st.session_state.approved_receipts:
        latest = st.session_state.approved_receipts[0]
        if latest["customer_id"] == st.session_state.customer_id:
            receipt_md = (
                f"# APEX GLOBAL BANK — OFFICIAL INCIDENT & 2FA AUDIT RECEIPT\n"
                f"- **Approval Reference:** {latest['approval_id']}\n"
                f"- **Dispute Ticket ID:** {latest['ticket_id']}\n"
                f"- **Customer:** {latest['customer_name']} ({latest['customer_id']})\n"
                f"- **Masked Account:** {latest['masked_account']}\n"
                f"- **Action Type:** {latest['action_type']}\n"
                f"- **Summary:** {latest['summary']}\n"
                f"- **State Transition:** {latest['before_state']} -> {latest['after_state']}\n"
                f"- **Risk Score:** {latest['risk_score']}/100\n"
                f"- **Authorization Note:** {latest['officer_note']}\n"
                f"- **Timestamp:** {latest['timestamp']}\n"
                f"- **Protection Clause:** Covered under Apex Global Bank Zero-Liability Policy.\n"
            )
            st.download_button(
                label=f"📄 Download Official Audit Receipt ({latest['approval_id']})",
                data=receipt_md,
                file_name=f"Apex_Audit_Receipt_{latest['approval_id']}.md",
                mime="text/markdown",
            )

    # 3. Conversation Stream
    current_msgs = st.session_state.chat_history[st.session_state.customer_id]
    for msg in current_msgs:
        avatar = "🏦" if msg["role"] == "assistant" else "👤"
        with st.chat_message(msg["role"], avatar=avatar):
            st.markdown(msg["content"])

    prompt = st.chat_input("Ask about balances, freeze a card, dispute fraud, or calculate loan EMIs...")
    if "pending_prompt" in st.session_state:
        prompt = st.session_state.pop("pending_prompt")

    if prompt:
        if not os.getenv("OPENAI_API_KEY"):
            st.error("Missing `OPENAI_API_KEY` in `.env`. Add your key and refresh.")
        else:
            st.session_state.chat_history[st.session_state.customer_id].append({"role": "user", "content": prompt})
            with st.chat_message("user", avatar="👤"):
                st.markdown(prompt)

            with st.chat_message("assistant", avatar="🏦"):
                with st.spinner("Coordinating AutoGen banking specialists..."):
                    reply, traces = asyncio.run(run_autogen_workflow(prompt))
                    st.markdown(reply)
                    st.session_state.chat_history[st.session_state.customer_id].append({"role": "assistant", "content": reply})
                    st.session_state.agent_logs.extend(traces)
            st.rerun()

with tab_db:
    c1, c2, c3, c4 = st.columns(4)
    if not acc_df.empty:
        r = acc_df.iloc[0]
        c1.metric("Available Balance", f"${r['balance']:,.2f}")
        c2.metric("Credit Score (FICO)", r["credit_score"])
        c3.metric("Open Dispute Tickets", len(tkts_df))
        c4.metric("Pending HITL Approvals", pending_count)

    st.markdown("#### 🔐 HITL 2FA Authorization Audit Log")
    if aprs_df.empty:
        st.info("No sensitive actions staged yet.")
    else:
        st.dataframe(
            aprs_df[["approval_id", "action_type", "before_state", "after_state", "risk_score", "status", "officer_note", "created_at"]],
            use_container_width=True,
            hide_index=True,
        )

    st.markdown("#### 📊 Recent Ledger Activity")
    st.dataframe(txs_df, use_container_width=True, hide_index=True)

    st.markdown("#### 🎫 Escalated Fraud & Support Tickets")
    if tkts_df.empty:
        st.info("No active dispute tickets logged yet.")
    else:
        st.dataframe(tkts_df, use_container_width=True, hide_index=True)

with tab_trace:
    st.markdown("#### Live AutoGen Swarm & HITL Execution Trace")
    if not st.session_state.agent_logs:
        st.caption("Trigger a query in the Support Concierge tab to inspect agent handoffs and HITL gates.")
    else:
        for idx, entry in enumerate(st.session_state.agent_logs, 1):
            display_agent = AGENT_DISPLAY_NAMES.get(entry["agent"], entry["agent"])
            with st.expander(f"Step {idx} · {display_agent}", expanded=True):
                st.markdown(entry["content"])