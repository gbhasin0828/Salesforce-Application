"""
salesforce/sf_models.py
Table creation and seed data for Azure SQL Server — Salesforce database.
Tables: accounts, opportunities, contacts, leads

Changes from SQLite version:
- Removed local get_sf_connection() — now imported from database.connection
- TEXT -> NVARCHAR(...)
- REAL -> FLOAT
- INTEGER PRIMARY KEY AUTOINCREMENT -> INT IDENTITY(1,1) PRIMARY KEY
- CREATE TABLE IF NOT EXISTS -> existence check via sys.objects
- PRAGMA removed
"""

from database.connection import get_sf_connection
from salesforce.dummy_data import ACCOUNTS, OPPORTUNITIES, CONTACTS, LEADS


# ── Helpers ────────────────────────────────────────────────────────────────────

def _table_exists(cursor, table_name: str) -> bool:
    cursor.execute(
        "SELECT COUNT(*) FROM sys.objects WHERE object_id = OBJECT_ID(?) AND type = 'U'",
        table_name,
    )
    return cursor.fetchone()[0] > 0


# ── DDL ────────────────────────────────────────────────────────────────────────

_DDL = {
    "accounts": """
        CREATE TABLE accounts (
            id               NVARCHAR(50)  PRIMARY KEY,
            name             NVARCHAR(255) NOT NULL,
            type             NVARCHAR(100),
            industry         NVARCHAR(100),
            annual_revenue   FLOAT,
            billing_city     NVARCHAR(100),
            billing_country  NVARCHAR(100),
            phone            NVARCHAR(50),
            website          NVARCHAR(255),
            status           NVARCHAR(50)
        )
    """,
    "opportunities": """
        CREATE TABLE opportunities (
            id               NVARCHAR(50)  PRIMARY KEY,
            name             NVARCHAR(255) NOT NULL,
            account_id       NVARCHAR(50)  NOT NULL,
            account_name     NVARCHAR(255),
            amount           FLOAT,
            stage            NVARCHAR(100) NOT NULL,
            close_date       NVARCHAR(50),
            currency         NVARCHAR(10),
            probability      INT,
            FOREIGN KEY (account_id) REFERENCES accounts(id)
        )
    """,
    "contacts": """
        CREATE TABLE contacts (
            id               NVARCHAR(50)  PRIMARY KEY,
            first_name       NVARCHAR(100),
            last_name        NVARCHAR(100) NOT NULL,
            account_id       NVARCHAR(50),
            account_name     NVARCHAR(255),
            title            NVARCHAR(100),
            email            NVARCHAR(255),
            phone            NVARCHAR(50),
            FOREIGN KEY (account_id) REFERENCES accounts(id)
        )
    """,
    "leads": """
        CREATE TABLE leads (
            id               NVARCHAR(50)  PRIMARY KEY,
            first_name       NVARCHAR(100),
            last_name        NVARCHAR(100) NOT NULL,
            company          NVARCHAR(255),
            title            NVARCHAR(100),
            email            NVARCHAR(255),
            phone            NVARCHAR(50),
            status           NVARCHAR(50),
            lead_source      NVARCHAR(100)
        )
    """,
}


# ── Seed ───────────────────────────────────────────────────────────────────────

def _seed(conn):
    cursor = conn.cursor()

    cursor.executemany(
        """INSERT INTO accounts
           (id, name, type, industry, annual_revenue, billing_city,
            billing_country, phone, website, status)
           VALUES (?,?,?,?,?,?,?,?,?,?)""",
        [
            (r["Id"], r["Name"], r["Type"], r["Industry"], r["AnnualRevenue"],
             r["BillingCity"], r["BillingCountry"], r["Phone"], r["Website"], r["Status__c"])
            for r in ACCOUNTS
        ],
    )

    cursor.executemany(
        """INSERT INTO opportunities
           (id, name, account_id, account_name, amount, stage, close_date, currency, probability)
           VALUES (?,?,?,?,?,?,?,?,?)""",
        [
            (r["Id"], r["Name"], r["AccountId"], r["AccountName"], r["Amount"],
             r["StageName"], r["CloseDate"], r["Currency"], r["Probability"])
            for r in OPPORTUNITIES
        ],
    )

    cursor.executemany(
        """INSERT INTO contacts
           (id, first_name, last_name, account_id, account_name, title, email, phone)
           VALUES (?,?,?,?,?,?,?,?)""",
        [
            (r["Id"], r["FirstName"], r["LastName"], r["AccountId"],
             r["AccountName"], r["Title"], r["Email"], r["Phone"])
            for r in CONTACTS
        ],
    )

    cursor.executemany(
        """INSERT INTO leads
           (id, first_name, last_name, company, title, email, phone, status, lead_source)
           VALUES (?,?,?,?,?,?,?,?,?)""",
        [
            (r["Id"], r["FirstName"], r["LastName"], r["Company"],
             r["Title"], r["Email"], r["Phone"], r["Status"], r["LeadSource"])
            for r in LEADS
        ],
    )

    conn.commit()
    print("[SF DB] Seeded: accounts, opportunities, contacts, leads.")


# ── Init ───────────────────────────────────────────────────────────────────────

def init_sf_db():
    conn = get_sf_connection()
    cursor = conn.cursor()

    for table_name, ddl in _DDL.items():
        if not _table_exists(cursor, table_name):
            cursor.execute(ddl)
            conn.commit()
            print(f"[SF DB] Created table: {table_name}")

    if cursor.execute("SELECT COUNT(*) FROM accounts").fetchone()[0] == 0:
        _seed(conn)
    else:
        print("[SF DB] Database ready.")

    conn.close()


# Initialise on import
init_sf_db()