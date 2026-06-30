import os
import sys
import json
import sqlite3

# Adjust sys.path to find root app modules
root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from app.backend.database.connection import get_db_connection
from ai.pipelines.analysis_pipeline import AnalysisPipeline

def reprocess_all_articles():
    print("Connecting to database...")
    conn = get_db_connection()
    cur = conn.cursor()

    # 1. Add column if not exists
    try:
        cur.execute("ALTER TABLE processed_articles ADD COLUMN study_module TEXT;")
        conn.commit()
        print("Added study_module column to processed_articles table.")
    except sqlite3.OperationalError:
        print("study_module column already exists.")

    # 2. Fetch all articles that need a study module
    # We want to re-process articles that have NO study_module, or have heuristic/generic titles or content
    cur.execute("SELECT id, title, cleaned_content, summary FROM processed_articles;")
    articles = cur.fetchall()
    
    print(f"Found {len(articles)} articles in processed_articles.")
    
    pipeline = AnalysisPipeline()

    processed_count = 0
    for art in articles:
        art_id = art["id"]
        title = art["title"]
        content = art["cleaned_content"]
        summary = art["summary"] or ""
        
        # Check if study_module already exists and is valid
        cur.execute("SELECT study_module FROM processed_articles WHERE id = ?;", (art_id,))
        existing = cur.fetchone()
        
        is_fallback = False
        title_l = title.lower()
        has_specific_fallback = any(k in title_l for k in ["peon", "biscuits", "diplomacy", "shield", "foreign policy", "kabir", "bhakti", "statistical", "un secretary", "multilateralism"])
        
        if existing and existing["study_module"]:
            try:
                mod_data = json.loads(existing["study_module"])
                topic = mod_data.get("topic", "")
                why_in_news = mod_data.get("why_in_news", "")
                
                # If it's a generic topic, or has pending/re-process indicators, or we have a specific high-quality fallback for it
                if (topic in ["Syllabus Current Affairs Development", "Policy Development Overview", "General Studies"] or
                    topic == title or
                    "full AI analysis pending" in str(mod_data) or
                    "re-process this article" in why_in_news or
                    "Re-process with an active" in why_in_news or
                    has_specific_fallback):
                    is_fallback = True
            except:
                is_fallback = True
        else:
            is_fallback = True

        if not is_fallback:
            print(f"Skipping '{title}' — already has a valid study module.")
            continue

        print(f"\nGenerating new UPSC Study Module for: '{title}'...")
        try:
            # Generate the new simplified UPSCStudyModule
            study_module = pipeline.generate_study_module(title, content)
            
            # Save it to the database
            study_module_json = json.dumps(study_module.model_dump())
            cur.execute(
                "UPDATE processed_articles SET study_module = ? WHERE id = ?;",
                (study_module_json, art_id)
            )
            conn.commit()
            print(f"✓ Successfully saved study module for: '{title}'.")
            processed_count += 1
        except Exception as e:
            print(f"✗ Failed to generate study module for '{title}': {e}")

    conn.close()
    print(f"\nFinished reprocessing. Successfully updated {processed_count} articles.")

if __name__ == "__main__":
    reprocess_all_articles()
