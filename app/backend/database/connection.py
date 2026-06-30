import os
import sqlite3
from dotenv import load_dotenv

# Ensure environment variables are loaded
# Go up 4 levels to reach the workspace root from app/backend/database/
base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
load_dotenv(os.path.join(base_dir, ".env"))

DB_PATH = os.getenv("SQLITE_DB_PATH", "database/database.db")
db_absolute_path = os.path.join(base_dir, DB_PATH)

# Ensure directory for DB exists
os.makedirs(os.path.dirname(db_absolute_path), exist_ok=True)

def get_db_connection() -> sqlite3.Connection:
    """Returns a connection to the SQLite database with Foreign Keys enabled."""
    conn = sqlite3.connect(db_absolute_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn
