import os
from urllib.parse import quote_plus

from dotenv import load_dotenv
from sqlalchemy import create_engine

load_dotenv()


def get_engine():
    driver = os.getenv("DB_DRIVER", "ODBC Driver 18 for SQL Server")
    parts = [
        f"DRIVER={{{driver}}}",
        f"SERVER={os.getenv('DB_SERVER', 'localhost')}",
        f"DATABASE={os.getenv('DB_NAME', 'fintech_dw')}",
        "TrustServerCertificate=yes",
    ]
    if os.getenv("DB_TRUSTED_CONNECTION", "no").lower() == "yes":
        parts.append("Trusted_Connection=yes")
    else:
        parts.append(f"UID={os.getenv('DB_USER')}")
        parts.append(f"PWD={os.getenv('DB_PASSWORD')}")
    conn_str = quote_plus(";".join(parts))
    return create_engine(
        f"mssql+pyodbc:///?odbc_connect={conn_str}",
        fast_executemany=True,
    )