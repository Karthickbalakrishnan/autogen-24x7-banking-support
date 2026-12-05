import sqlite3

DB_PATH = "bank_core.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Customers & Accounts
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS accounts (
            customer_id TEXT PRIMARY KEY,
            full_name TEXT,
            account_number TEXT,
            account_type TEXT,
            balance REAL,
            credit_score INTEGER,
            card_last4 TEXT,
            card_status TEXT
        )
    """)

    # Transactions Ledger
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            tx_id TEXT PRIMARY KEY,
            customer_id TEXT,
            date TEXT,
            merchant TEXT,
            category TEXT,
            amount REAL,
            status TEXT
        )
    """)

    # Escalation & Dispute Tickets
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tickets (
            ticket_id TEXT PRIMARY KEY,
            customer_id TEXT,
            issue_type TEXT,
            description TEXT,
            priority TEXT,
            status TEXT,
            created_at TEXT
        )
    """)

    # Human-in-the-Loop (HITL) Approval Queue with Risk Score & State Diff
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pending_approvals (
            approval_id TEXT PRIMARY KEY,
            customer_id TEXT,
            action_type TEXT,
            payload_json TEXT,
            summary TEXT,
            before_state TEXT,
            after_state TEXT,
            risk_score INTEGER,
            risk_level TEXT,
            officer_note TEXT,
            status TEXT,
            created_at TEXT
        )
    """)

    # Seed Two Contrasting Customer Personas if empty
    cursor.execute("SELECT COUNT(*) FROM accounts")
    if cursor.fetchone()[0] == 0:
        accounts_seed = [
            ("CUST-1001", "Aarav Sharma", "XXXX-XXXX-8842", "Premier Checking", 14250.75, 765, "4912", "ACTIVE"),
            ("CUST-1002", "Priya Nair", "XXXX-XXXX-3190", "Standard Savings", 2180.40, 640, "7734", "ACTIVE"),
        ]
        cursor.executemany("INSERT INTO accounts VALUES (?, ?, ?, ?, ?, ?, ?, ?)", accounts_seed)

        sample_tx = [
            # Aarav Sharma (CUST-1001)
            ("TX-901", "CUST-1001", "2026-12-05", "Apple Store Online", "Electronics", -1299.00, "POSTED"),
            ("TX-902", "CUST-1001", "2026-12-04", "Whole Foods Market", "Groceries", -142.30, "POSTED"),
            ("TX-903", "CUST-1001", "2026-12-03", "TechCorp Payroll", "Income", 4500.00, "POSTED"),
            ("TX-904", "CUST-1001", "2026-12-05", "Unknown Crypto Exchange", "High-Risk", -2450.00, "PENDING"),
            # Priya Nair (CUST-1002)
            ("TX-801", "CUST-1002", "2026-12-05", "City Metro Transit", "Transport", -45.00, "POSTED"),
            ("TX-802", "CUST-1002", "2026-12-04", "GreenBasket Grocers", "Groceries", -88.60, "POSTED"),
            ("TX-803", "CUST-1002", "2026-12-01", "Freelance Design Retainer", "Income", 1850.00, "POSTED"),
        ]
        cursor.executemany("INSERT INTO transactions VALUES (?, ?, ?, ?, ?, ?, ?)", sample_tx)

    conn.commit()
    conn.close()

def get_connection():
    return sqlite3.connect(DB_PATH)