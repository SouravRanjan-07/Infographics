import os
import sys
import sqlite3
from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance, VectorParams

# Reconfigure stdout to UTF-8
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
db_path = os.path.join(root_dir, "database", "database.db")
schema_path = os.path.join(root_dir, "database", "schema.sql")
qdrant_path = os.path.join(root_dir, "storage", "embeddings", "qdrant_db")

def rebuild_sqlite():
    print("=== 1. Rebuilding SQLite Database ===")
    if os.path.exists(db_path):
        try:
            os.remove(db_path)
            print(f"Deleted old database at {db_path}")
        except Exception as e:
            print(f"Warning: Could not remove db file {db_path}: {e}")
            print("Truncating tables instead...")
            conn = sqlite3.connect(db_path)
            conn.execute("PRAGMA foreign_keys = OFF;")
            for table in ["article_notes", "processed_articles", "raw_articles", "flashcards", "practice_questions", "revision_resources"]:
                conn.execute(f"DROP TABLE IF EXISTS {table};")
            conn.commit()
            conn.close()

    print(f"Creating new database and executing schema.sql...")
    if not os.path.exists(schema_path):
        print(f"Error: schema.sql not found at {schema_path}")
        sys.exit(1)

    with open(schema_path, "r", encoding="utf-8") as f:
        schema_sql = f.read()

    conn = sqlite3.connect(db_path)
    try:
        conn.executescript(schema_sql)
        conn.commit()
        print("SQLite tables created successfully!")
    except Exception as e:
        print(f"Failed to execute schema script: {e}")
        sys.exit(1)
    finally:
        conn.close()

def rebuild_qdrant():
    print("\n=== 2. Rebuilding Qdrant Collection ===")
    try:
        # Check if qdrant client can lock the directory
        client = QdrantClient(path=qdrant_path)
        print("Connected to Qdrant local storage.")
        
        collection_name = "articles"
        collections = client.get_collections()
        has_collection = any(c.name == collection_name for c in collections.collections)
        
        if has_collection:
            print(f"Deleting existing collection '{collection_name}'...")
            client.delete_collection(collection_name)
            print(f"Deleted collection '{collection_name}'.")
            
        print(f"Recreating Qdrant collection '{collection_name}' (1536 dim, Cosine)...")
        client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=1536, distance=Distance.COSINE)
        )
        print("Collection recreated successfully!")
        client.close()
    except Exception as e:
        print("\n[LOCK ERROR] Qdrant storage folder is locked by another running client (e.g., your uvicorn server).")
        print("To fully reset vector indexes:")
        print("  1. Stop your uvicorn backend server (Ctrl+C in its terminal).")
        print(f"  2. Re-run this script: python scripts/rebuild_db.py")
        print("  3. Restart your uvicorn backend server.")
        print("\nNote: Skipping Qdrant collection reset. SQLite database was still successfully rebuilt.")

if __name__ == "__main__":
    rebuild_sqlite()
    rebuild_qdrant()
