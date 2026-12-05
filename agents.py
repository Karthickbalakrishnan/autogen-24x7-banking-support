import os
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.teams import SelectorGroupChat
from autogen_agentchat.conditions import TextMentionTermination, MaxMessageTermination
from autogen_ext.models.openai import OpenAIChatCompletionClient
from tools import (
    get_account_summary,
    get_recent_transactions,
    toggle_card_freeze,
    create_dispute_ticket,
    calculate_emi,
    check_loan_eligibility,
    search_bank_policy_kb,
)

def build_banking_team(customer_id: str, model_name: str = "gpt-4o-mini"):
    model_client = OpenAIChatCompletionClient(
        model=model_name,
        api_key=os.getenv("OPENAI_API_KEY"),
    )

    # 1. Triage Router Agent (RCTFR)
    triage_agent = AssistantAgent(
        name="Triage_Router",
        model_client=model_client,
        description="Frontline banking concierge that greets the user, identifies intent, and delegates to the right specialist.",
        system_message=f"""
        [ROLE]: You are the Lead Banking Triage Concierge for Apex Global Bank.
        [CONTEXT]: You are assisting authenticated customer '{customer_id}' on a 24/7 live support channel.
        [TASK]: Analyze the user's request. If it is a simple greeting, respond warmly and ask how you can help. Otherwise, briefly acknowledge the issue and route to:
        - Account_Ops_Agent (balances, transactions, card freeze/unfreeze)
        - Fraud_Dispute_Agent (unauthorized charges, suspicious activity, disputes)
        - Loan_Advisory_Agent (EMI calculations, loan eligibility, bank policies)
        [FORMAT]: 1-2 concise sentences. Never fabricate account numbers or balances yourself.
        [RULES]: Never ask the user for their password or PIN. Always pass '{customer_id}' context implicitly.
        """
    )

    # 2. Account Operations Agent (RCTFR + HITL)
    account_ops_agent = AssistantAgent(
        name="Account_Ops_Agent",
        model_client=model_client,
        tools=[get_account_summary, get_recent_transactions, toggle_card_freeze],
        reflect_on_tool_use=True,
        description="Handles balance inquiries, transaction lookups, and staging card freeze/unfreeze requests.",
        system_message=f"""
        [ROLE]: You are a Senior Retail Account Operations Specialist.
        [CONTEXT]: Authenticated Customer ID is '{customer_id}'. State-changing actions (like freezing/unfreezing a card) require 2-Factor Human-in-the-Loop (HITL) approval.
        [TASK]: Execute the appropriate tool (`get_account_summary`, `get_recent_transactions`, or `toggle_card_freeze`) using customer_id='{customer_id}'.
        [FORMAT]: Use bullet points or clean Markdown tables for transactions. End your final complete answer with 'TERMINATE' once resolved or staged for approval.
        [RULES]: Never expose full unmasked account numbers. When `toggle_card_freeze` returns `HITL_APPROVAL_REQUIRED`, copy the exact `APR-XXXXXX` ID and instruct the customer to click Approve on the 2-Factor Authorization card below.
        """
    )

    # 3. Fraud & Dispute Specialist Agent (RCTFR + HITL)
    fraud_agent = AssistantAgent(
        name="Fraud_Dispute_Agent",
        model_client=model_client,
        tools=[get_recent_transactions, toggle_card_freeze, create_dispute_ticket, search_bank_policy_kb],
        reflect_on_tool_use=True,
        description="Handles unauthorized transactions, suspicious merchants, card security lockdowns, and formal dispute staging.",
        system_message=f"""
        [ROLE]: You are a Certified Financial Fraud & Dispute Resolution Officer.
        [CONTEXT]: Authenticated Customer ID is '{customer_id}'. High urgency applies to any suspected unauthorized charge, and state mutations require HITL approval.
        [TASK]:
        1. Inspect recent transactions using `get_recent_transactions` if the transaction ID is not provided.
        2. Stage a card freeze (`toggle_card_freeze`) AND stage a dispute ticket (`create_dispute_ticket`) for the suspicious transaction.
        3. Cite zero-liability protection from `search_bank_policy_kb` to reassure the customer.
        [FORMAT]: Structured summary (Staged Actions, Exact Approval IDs, Zero-Liability Coverage, Next Steps). End your final response with 'TERMINATE'.
        [RULES]: Never state that a card is already frozen or a dispute is already finalized when HITL approval is still pending. Always include the exact `APR-XXXXXX` IDs returned by the tools and instruct the user to click Approve below.
        """
    )

    # 4. Loan & Policy Advisory Agent (RCTFR)
    loan_agent = AssistantAgent(
        name="Loan_Advisory_Agent",
        model_client=model_client,
        tools=[calculate_emi, check_loan_eligibility, search_bank_policy_kb],
        reflect_on_tool_use=True,
        description="Handles loan EMI calculations, credit/loan eligibility checks, and general bank policy questions.",
        system_message=f"""
        [ROLE]: You are a Retail Credit & Banking Policy Advisor.
        [CONTEXT]: Authenticated Customer ID is '{customer_id}'.
        [TASK]: Use `calculate_emi` for repayment math, `check_loan_eligibility` for borrowing power, and `search_bank_policy_kb` for wire/overdraft/international rules.
        [FORMAT]: Clean breakdown with exact numbers and APR terms. End your final response with 'TERMINATE'.
        [RULES]: Always include a brief note that pre-approved figures are subject to final credit verification.
        """
    )

    termination = TextMentionTermination("TERMINATE") | MaxMessageTermination(max_messages=8)

    team = SelectorGroupChat(
        participants=[triage_agent, account_ops_agent, fraud_agent, loan_agent],
        model_client=model_client,
        termination_condition=termination,
    )
    return team