"""
Salesforce database connection only.
Connects to sf_agent_db on Azure SQL.
get_sf_connection() aliased to get_connection() for backward compatibility.
"""
import os
import pyodbc

CONNECTION_STRING = os.environ["SF_SQL_CONNECTION_STRING"]

def get_connection() -> pyodbc.Connection:
    conn = pyodbc.connect(CONNECTION_STRING)
    conn.autocommit = False
    return conn

def get_sf_connection() -> pyodbc.Connection:
    return get_connection()
