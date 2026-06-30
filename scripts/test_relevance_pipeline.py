import os
import sys
import sqlite3

# Reconfigure stdout to use UTF-8 on Windows to prevent encoding errors
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Adjust sys.path to find root app modules
root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from ai.pipelines.article_pipeline import ArticlePipeline
from app.backend.database.connection import get_db_connection
from qdrant_client import QdrantClient

def verify_results_in_db():
    print("\n--- Verifying database records ---")
    conn = get_db_connection()
    cur = conn.cursor()
    
    cur.execute(
        """
        SELECT id, title, relevance_score, gs_paper, syllabus_mappings 
        FROM processed_articles 
        ORDER BY created_at DESC;
        """
    )
    rows = cur.fetchall()
    
    print(f"Total rows in processed_articles: {len(rows)}")
    for idx, row in enumerate(rows, 1):
        print(f"\n{idx}. Title: {row['title']}")
        print(f"   Relevance: {row['relevance_score']}")
        print(f"   GS Paper: {row['gs_paper']}")
        print(f"   Syllabus: {row['syllabus_mappings']}")
        
    cur.close()
    conn.close()

def verify_results_in_qdrant(client):
    print("\n--- Verifying Qdrant vector index ---")
    # Retrieve all points in 'articles' collection
    collection_name = "articles"
    try:
        count_res = client.count(collection_name=collection_name)
        print(f"Total vector points in collection '{collection_name}': {count_res.count}")
        
        # Scroll some records to show payloads
        points, _ = client.scroll(
            collection_name=collection_name,
            limit=5,
            with_payload=True,
            with_vectors=False
        )
        for p in points:
            print(f" - Point ID: {p.id} | Payload: {p.payload}")
            
    except Exception as e:
        print(f"Failed to query Qdrant: {e}")

if __name__ == "__main__":
    print("=== UPSC AI Workspace: Relevance Engine Test Suite ===")
    
    # 1. Check if there are raw articles to process
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM raw_articles;")
    raw_count = cur.fetchone()[0]
    cur.close()
    conn.close()
    
    print(f"Initial raw articles in database: {raw_count}")
    
    if raw_count == 0:
        print("Error: No raw articles found in SQLite. Run scripts/test_ingestion.py first to scrape feeds.")
        sys.exit(1)
        
    # 2. Run article pipeline to process pending items
    pipeline = ArticlePipeline()
    processed_count = pipeline.process_all_pending_articles()
    
    print(f"\nProcessed {processed_count} raw articles during this test.")
    
    # 3. Verify storage outputs
    verify_results_in_db()
    verify_results_in_qdrant(pipeline.qdrant_client)
    
    print("\n=== SUCCESS: Relevance pipeline test complete! ===")
    sys.exit(0)
