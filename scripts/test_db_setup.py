import os
import sys
import uuid
import time
import sqlite3
from datetime import datetime
from dotenv import load_dotenv

# Load env variables from root directory if .env exists
root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(root_dir, ".env"))

from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance, VectorParams, PointStruct

# Fallback values for testing if .env is not present
DB_PATH = os.getenv("SQLITE_DB_PATH", "database/database.db")
QDRANT_PATH = os.getenv("QDRANT_STORAGE_PATH", "storage/embeddings/qdrant_db")

# Ensure base directories exist
os.makedirs(os.path.dirname(os.path.join(root_dir, DB_PATH)), exist_ok=True)
os.makedirs(os.path.join(root_dir, os.path.dirname(QDRANT_PATH)), exist_ok=True)

def get_db_connection():
    db_file_path = os.path.join(root_dir, DB_PATH)
    conn = sqlite3.connect(db_file_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_sqlite_schema():
    print("Initializing SQLite Schema...")
    schema_path = os.path.join(root_dir, "database", "schema.sql")
    if not os.path.exists(schema_path):
        print(f"Error: schema.sql not found at {schema_path}")
        sys.exit(1)
        
    with open(schema_path, 'r') as f:
        schema_sql = f.read()
        
    conn = get_db_connection()
    try:
        conn.executescript(schema_sql)
        conn.commit()
        print("SQLite schema initialized successfully.")
    except Exception as e:
        print(f"Failed to initialize schema: {e}")
        sys.exit(1)
    finally:
        conn.close()

def test_sqlite_connection():
    print("\nTesting SQLite Connection and Tables...")
    conn = get_db_connection()
    cur = conn.cursor()
    
    # Check existing tables
    cur.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [row[0] for row in cur.fetchall()]
    print(f"Existing tables in SQLite database: {tables}")
    
    cur.close()
    conn.close()
    return tables

def test_qdrant_connection():
    print("\nTesting Local Qdrant Storage Connection...")
    # Initialize disk-backed Qdrant client
    qdrant_local_path = os.path.join(root_dir, QDRANT_PATH)
    print(f"Initializing Qdrant client at local path: {qdrant_local_path}")
    client = QdrantClient(path=qdrant_local_path)
    
    collections = client.get_collections()
    print(f"Connected to local Qdrant. Existing collections: {[c.name for c in collections.collections]}")
    
    collection_name = "articles"
    collection_exists = False
    for c in collections.collections:
        if c.name == collection_name:
            collection_exists = True
            break
            
    if not collection_exists:
        print(f"Creating Qdrant collection '{collection_name}' with 1536 dimensions (OpenAI standard)...")
        client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=1536, distance=Distance.COSINE),
        )
        print("Collection created successfully.")
    else:
        print(f"Collection '{collection_name}' already exists.")
        
    return client

def test_e2e_insertions(qdrant_client):
    print("\nTesting E2E data insertion and linkage...")
    conn = get_db_connection()
    cur = conn.cursor()
    
    try:
        # 1. Insert Raw Article
        print("Inserting Raw Article...")
        raw_id = str(uuid.uuid4())
        test_url = f"https://example.com/upsc-test-{int(time.time())}"
        cur.execute(
            """
            INSERT INTO raw_articles (id, title, url, source, raw_content)
            VALUES (?, ?, ?, ?, ?)
            """,
            (raw_id, "Significance of the 73rd Constitutional Amendment Act", test_url, "PIB", "<p>Raw HTML content about Panchayati Raj...</p>")
        )
        print(f"Inserted Raw Article with ID: {raw_id}")
        
        # 2. Insert Processed Article
        print("Inserting Processed Article...")
        processed_id = str(uuid.uuid4())
        cur.execute(
            """
            INSERT INTO processed_articles (
                id, raw_article_id, title, cleaned_content, summary, 
                relevance_score, relevance_explanation, gs_paper, 
                syllabus_mappings, key_entities
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                processed_id, 
                raw_id, 
                "Significance of the 73rd Constitutional Amendment Act", 
                "The 73rd Amendment Act of 1992 added Part IX to the Constitution...", 
                "Summary of Panchayati Raj institutions evolution and local self-government empowerment.",
                90, 
                "Directly related to GS-2 syllabus (Panchayati Raj, Devolution of powers).", 
                "GS-2",
                '[{"subject": "Polity", "topic": "Panchayati Raj"}]',
                '{"bills": [], "schemes": [], "organizations": ["Ministry of Panchayati Raj"], "constitutional_provisions": ["Part IX", "Article 243"]}'
            )
        )
        print(f"Inserted Processed Article with ID: {processed_id}")
        
        # 3. Insert Study Notes
        print("Inserting Study Notes...")
        cur.execute(
            """
            INSERT INTO article_notes (id, article_id, notes_content, static_linkages)
            VALUES (?, ?, ?, ?)
            """,
            (
                str(uuid.uuid4()),
                processed_id,
                "# Panchayati Raj Institutions\n- Background: Balwant Rai Mehta Committee...\n- Challenges: Lack of finances...",
                '[{"resource": "M. Laxmikanth", "chapter": "Panchayati Raj"}]'
            )
        )
        print("Inserted Study Notes.")
        
        # 4. Insert Flashcards
        print("Inserting Flashcard...")
        cur.execute(
            """
            INSERT INTO flashcards (id, article_id, front, back)
            VALUES (?, ?, ?, ?)
            """,
            (str(uuid.uuid4()), processed_id, "Which Amendment Act introduced constitutional status for Panchayati Raj?", "73rd Amendment Act, 1992")
        )
        print("Inserted Flashcard.")
        
        # 5. Insert Practice Questions
        print("Inserting Practice Question...")
        cur.execute(
            """
            INSERT INTO practice_questions (id, article_id, type, question_text, options, correct_option, explanation, difficulty)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(uuid.uuid4()),
                processed_id,
                "PRELIMS",
                "Which committee recommended the three-tier Panchayati Raj system in India?",
                '["Balwant Rai Mehta Committee", "Ashok Mehta Committee", "G V K Rao Committee", "L M Singhvi Committee"]',
                "A",
                "The Balwant Rai Mehta Committee, appointed in 1957, recommended a three-tier system.",
                "EASY"
            )
        )
        print("Inserted Practice Question.")

        # 6. Insert Vector into Qdrant mapped to processed_id
        print("Inserting Vector into Qdrant...")
        # Create a mock 1536-dim vector
        mock_vector = [0.0] * 1536
        mock_vector[0] = 0.5
        mock_vector[10] = -0.3
        mock_vector[100] = 0.8
        
        qdrant_client.upsert(
            collection_name="articles",
            points=[
                PointStruct(
                    id=str(uuid.UUID(processed_id)), 
                    vector=mock_vector,
                    payload={
                        "title": "Significance of the 73rd Constitutional Amendment Act",
                        "gs_paper": "GS-2",
                        "relevance_score": 90
                    }
                )
            ]
        )
        print("Vector inserted successfully into Qdrant local disk.")
        
        # 7. Query back from Qdrant to verify
        print("Querying back from Qdrant...")
        search_result = qdrant_client.retrieve(
            collection_name="articles",
            ids=[str(uuid.UUID(processed_id))]
        )
        if search_result:
            print(f"Retrieved point payload from Qdrant: {search_result[0].payload}")
        else:
            print("Failed to retrieve point from Qdrant.")
            
        # Commit transaction
        conn.commit()
        print("\nAll SQLite database insertions committed successfully!")
        
    except Exception as e:
        conn.rollback()
        print(f"\nError occurred, SQLite transaction rolled back: {e}")
        raise e
    finally:
        cur.close()
        conn.close()

if __name__ == "__main__":
    print("=== UPSC AI Workspace: Database & Scaffolding Test (Local SQLite & Qdrant) ===")
    try:
        init_sqlite_schema()
        tables = test_sqlite_connection()
        q_client = test_qdrant_connection()
        
        # Run integration test
        test_e2e_insertions(q_client)
        print("\n=== SUCCESS: All SQLite & Qdrant local storage tests passed! ===")
        sys.exit(0)
    except Exception as e:
        print(f"\n=== FAILURE: Test failed with error: {e} ===")
        sys.exit(1)
