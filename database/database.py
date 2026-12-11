
"""Database connection and common database operations."""

import os
import pyodbc


def get_connection():
    """
    Connect to the SQL Server database.
    """

    server = os.getenv(
        "IR_SQL_SERVER",
        r"DESKTOP-KGC68QO\SQLEXPRESS"
    )

    connection_string = (
        "DRIVER={ODBC Driver 18 for SQL Server};"
        f"SERVER={server};"
        "DATABASE=IR_System;"
        "Trusted_Connection=yes;"
        "TrustServerCertificate=yes;"
    )

    return pyodbc.connect(connection_string)
