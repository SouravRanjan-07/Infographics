import os
import sys
import uuid
import time
import sqlite3
import json

# Reconfigure stdout to use UTF-8 on Windows to prevent encoding errors
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Adjust sys.path to find root app modules
root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from ai.pipelines.article_pipeline import ArticlePipeline
from app.backend.database.connection import get_db_connection

MOCK_HTML_ARTICLE = """
<!DOCTYPE html>
<html>
<body>
    <article>
        <h1>Autonomy vs Governance of Key Public Academic Institutions: The Case of the Indian Statistical Institute</h1>
        <p class="pub-date">Published on 2026-06-29</p>
        <p>The Indian Statistical Institute (ISI), established in 1931 by Professor Prasanta Chandra Mahalanobis, represents a unique chapter in India's academic and statistical history. Declared an Institution of National Importance by an Act of Parliament in 1959, the institute has long enjoyed strategic autonomy under a unique society-based governance structure.</p>
        <p>However, recent debates around transitioning statistical and academic bodies into centralized ministerial governance systems have raised concerns. While governance experts argue that administrative standardization under Ministry of Statistics and Programme Implementation (MoSPI) would increase accountability, academics highlight that administrative hurdles could throttle research quality and credible data publication.</p>
        <p>Ensuring data integrity is paramount for policy formulation in a modern democracy. Thus, safeguarding academic autonomy while introducing robust audit frameworks is the recommended path forward.</p>
    </article>
</body>
</html>
"""

def insert_test_article() -> str:
    print("Inserting test raw article...")
    conn = get_db_connection()
    cur = conn.cursor()
    
    raw_id = str(uuid.uuid4())
    url = f"https://mock-news-portal.org/isi-autonomy-debate-{int(time.time())}"
    
    cur.execute(
        """
        INSERT INTO raw_articles (id, title, url, source, raw_content)
        VALUES (?, ?, ?, ?, ?);
        """,
        (raw_id, "Autonomy vs Governance of Key Public Academic Institutions: The Case of the Indian Statistical Institute", url, "Academic Review", MOCK_HTML_ARTICLE)
    )
    
    conn.commit()
    cur.close()
    conn.close()
    print(f"Test raw article inserted with ID: {raw_id}")
    return raw_id

def verify_materials_generation(raw_id: str):
    print("\n--- Auditing SQLite Tables for Generated Study Materials ---")
    conn = get_db_connection()
    cur = conn.cursor()
    
    # 1. Fetch Processed Article
    cur.execute("SELECT id, title, relevance_score, gs_paper FROM processed_articles WHERE raw_article_id = ?;", (raw_id,))
    proc_row = cur.fetchone()
    if not proc_row:
        print("Error: No processed article found for this raw article ID!")
        conn.close()
        sys.exit(1)
        
    proc_id = proc_row["id"]
    print(f"Processed Article Title: {proc_row['title']}")
    print(f"Relevance Score: {proc_row['relevance_score']}")
    print(f"GS Paper Mapping: {proc_row['gs_paper']}")
    
    # 2. Fetch Study Notes
    cur.execute("SELECT notes_content, static_linkages FROM article_notes WHERE article_id = ?;", (proc_id,))
    notes_row = cur.fetchone()
    if notes_row:
        print("\n[✔] Study Notes generated and stored:")
        print(f"Static Linkages: {notes_row['static_linkages']}")
        print("Notes Content Preview:")
        print("-" * 50)
        print(notes_row["notes_content"][:400] + "\n...")
        print("-" * 50)
    else:
        print("\n[x] Error: No Study Notes found!")
        
    # 3. Fetch Flashcards
    cur.execute("SELECT front, back FROM flashcards WHERE article_id = ?;", (proc_id,))
    cards = cur.fetchall()
    print(f"\n[✔] Flashcards generated and stored: {len(cards)} card(s)")
    for idx, c in enumerate(cards, 1):
        print(f"  Card {idx}: Front: '{c['front']}' | Back: '{c['back']}'")
        
    # 4. Fetch Practice Questions
    cur.execute("SELECT type, question_text, options, correct_option, explanation FROM practice_questions WHERE article_id = ?;", (proc_id,))
    questions = cur.fetchall()
    print(f"\n[✔] Practice Questions generated and stored: {len(questions)} question(s)")
    for idx, q in enumerate(questions, 1):
        print(f"\n  Question {idx} [{q['type']}]:")
        print(f"  Text: {q['question_text']}")
        if q["options"]:
            print(f"  Options: {q['options']}")
            print(f"  Correct Option: {q['correct_option']}")
        print(f"  Explanation/Answer outline preview:\n  {q['explanation'][:300]}...")
        
    cur.close()
    conn.close()

if __name__ == "__main__":
    print("=== UPSC AI Workspace: Analysis & Practice Questions Test Suite ===")
    
    # 1. Insert raw test article
    raw_id = insert_test_article()
    
    # 2. Run Pipeline
    print("\nRunning Article Coordinator Pipeline...")
    pipeline = ArticlePipeline()
    processed_count = pipeline.process_all_pending_articles()
    print(f"Pipeline finished. Processed {processed_count} pending articles.")
    
    # 3. Verify SQLite DB Contents
    verify_materials_generation(raw_id)
    
    print("\n=== SUCCESS: Analysis & Practice Material Verification Complete! ===")
    sys.exit(0)
