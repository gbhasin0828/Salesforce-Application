"""
salesforce/sf_crud.py
Generic read/write helpers for sf_agent_db.
Mirrors database/crud.py exactly — no hardcoded table or column names.

Changes from SQLite version:
- get_sf_connection imported from database.connection (centralised)
- conn.execute() -> explicit cursor.execute()
- dict(row) -> dict(zip(columns, row)) via helper functions
- with get_sf_connection() -> explicit conn + conn.close()
- rowid -> SCOPE_IDENTITY() for auto-increment PKs
"""

from database.connection import get_sf_connection


def _rows_to_dicts(cursor, rows) -> list[dict]:
    columns = [col[0] for col in cursor.description]
    return [dict(zip(columns, row)) for row in rows]


def _row_to_dict(cursor, row) -> dict | None:
    if row is None:
        return None
    columns = [col[0] for col in cursor.description]
    return dict(zip(columns, row))


def get_records(table: str, filters: dict = None) -> list[dict]:
    """SELECT all rows from table, optionally filtered."""
    query  = f"SELECT * FROM {table} WHERE 1=1"
    params = []
    if filters:
        for column, value in filters.items():
            if value is not None:
                query += f" AND {column} = ?"
                params.append(value)
    conn = get_sf_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(query, params)
        rows = cursor.fetchall()
        return _rows_to_dicts(cursor, rows)
    finally:
        conn.close()


def get_record_by_id(table: str, record_id: str, id_column: str = "id") -> dict | None:
    """Return a single row as a dict, or None if not found."""
    conn = get_sf_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            f"SELECT * FROM {table} WHERE {id_column} = ?",
            (record_id,),
        )
        row = cursor.fetchone()
        return _row_to_dict(cursor, row)
    finally:
        conn.close()


def insert_record(table: str, data: dict) -> dict:
    """Insert a row and return the inserted record."""
    columns      = ", ".join(data.keys())
    placeholders = ", ".join("?" for _ in data)
    conn = get_sf_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            f"INSERT INTO {table} ({columns}) VALUES ({placeholders})",
            list(data.values()),
        )
        conn.commit()

        if "id" in data:
            cursor.execute(f"SELECT * FROM {table} WHERE id = ?", (data["id"],))
        else:
            cursor.execute("SELECT SCOPE_IDENTITY()")
            new_id = cursor.fetchone()[0]
            cursor.execute(f"SELECT * FROM {table} WHERE id = ?", (new_id,))

        row = cursor.fetchone()
        return _row_to_dict(cursor, row) or dict(data)
    finally:
        conn.close()


def update_record(table: str, record_id: str, updates: dict, id_column: str = "id") -> dict | None:
    """Update a row and return the updated record."""
    existing = get_record_by_id(table, record_id, id_column)
    if existing is None:
        return None

    allowed  = set(existing.keys()) - {"id", "rowid"}
    filtered = {k: v for k, v in updates.items() if k in allowed}
    if not filtered:
        return existing

    set_clause = ", ".join(f"{k} = ?" for k in filtered)
    values     = list(filtered.values()) + [record_id]

    conn = get_sf_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            f"UPDATE {table} SET {set_clause} WHERE {id_column} = ?",
            values,
        )
        conn.commit()
    finally:
        conn.close()

    return get_record_by_id(table, record_id, id_column)


def delete_record(table: str, record_id: str, id_column: str = "id") -> bool:
    """Delete a row. Returns True if deleted, False if not found."""
    existing = get_record_by_id(table, record_id, id_column)
    if existing is None:
        return False
    conn = get_sf_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            f"DELETE FROM {table} WHERE {id_column} = ?", (record_id,)
        )
        conn.commit()
        return True
    finally:
        conn.close()