"""
salesforce/sf_db_routes.py
Single generic read endpoint for any table in sf_agent_db.
Mirrors routers/db_routes.py exactly — just points to Salesforce DB.

Changes from SQLite version:
- sqlite_master -> INFORMATION_SCHEMA.TABLES
- conn.execute() -> cursor.execute()
- with get_sf_connection() -> explicit conn + conn.close()
- r["name"] -> r[0] (pyodbc rows are tuples)
- import get_sf_connection from database.connection (not sf_models)
"""

from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from salesforce.sf_crud import get_records
from database.connection import get_sf_connection

router = APIRouter(prefix="/sf-db")


def get_sf_tables() -> list[str]:
    """Discover all user tables dynamically from sf_agent_db."""
    conn = get_sf_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE = 'BASE TABLE' ORDER BY TABLE_NAME"
        )
        return [row[0] for row in cursor.fetchall()]
    finally:
        conn.close()


@router.get("/{table}")
async def list_sf_records(
    table: str,
    filter_field: Optional[str] = Query(None),
    filter_value: Optional[str] = Query(None),
):
    if table not in get_sf_tables():
        raise HTTPException(status_code=404, detail=f"Table '{table}' not found.")
    filters = {filter_field: filter_value} if filter_field and filter_value else {}
    return get_records(table, filters)