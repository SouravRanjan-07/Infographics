import os
import sys
import json
import sqlite3
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

# Reconfigure stdout to use UTF-8 on Windows to prevent encoding errors
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Adjust sys.path to find root app modules
root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from app.backend.database.connection import get_db_connection
from ai.embeddings.embedder import OpenAIEmbedder
from ai.pipelines.article_pipeline import ArticlePipeline
from ingestion.rss.collector import RSSCollector
from qdrant_client import QdrantClient

# Load Environment
load_dotenv(os.path.join(root_dir, ".env"))

app = FastAPI(
    title="UPSC Infographics Workspace API",
    description="REST backend and semantic search engine for personal UPSC current affairs infographics.",
    version="1.0.0"
)

# Enable CORS for Next.js frontend calls
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize pipelines/clients
embedder = OpenAIEmbedder()
article_pipeline = ArticlePipeline()
collector = RSSCollector()

# Connect to Qdrant local storage (sharing the instance to prevent lock conflicts)
qdrant_client = article_pipeline.qdrant_client
collection_name = "articles"

# --- Helper Background Task ---
def run_ingestion_sync():
    """Background task function to run collection and article classification."""
    print("[Background Job] Starting RSS ingestion...")
    new_raw = collector.ingest_new_articles(max_new_per_feed=3)
    print(f"[Background Job] Scraped {len(new_raw)} new raw articles.")
    
    if new_raw:
        print("[Background Job] Executing AI relevance and study notes pipeline...")
        processed_count = article_pipeline.process_all_pending_articles()
        print(f"[Background Job] Finished. Processed {processed_count} articles.")
    else:
        print("[Background Job] No new articles found. AI pipeline skipped.")

# --- Endpoints ---

@app.get("/")
def read_root():
    return {"message": "UPSC Infographics Workspace REST API is running. Visit /docs for Swagger documentation."}

@app.get("/api/articles")
def list_articles(
    gs_paper: Optional[str] = Query(None, description="Filter by GS Paper (e.g. GS-1, GS-2, GS-3, GS-4, ESSAY, NONE)"),
    min_relevance: int = Query(0, ge=0, le=100, description="Filter by minimum UPSC relevance score (0-100)")
):
    """Retrieves list of evaluated/processed articles."""
    conn = get_db_connection()
    cur = conn.cursor()
    
    query = "SELECT id, title, summary, relevance_score, gs_paper, created_at FROM processed_articles WHERE relevance_score >= ?"
    params = [min_relevance]
    
    if gs_paper:
        query += " AND gs_paper = ?"
        params.append(gs_paper)
        
    query += " ORDER BY created_at DESC;"
    
    try:
        cur.execute(query, params)
        rows = cur.fetchall()
        result = []
        for r in rows:
            result.append({
                "id": r["id"],
                "title": r["title"],
                "summary": r["summary"],
                "relevance_score": r["relevance_score"],
                "gs_paper": r["gs_paper"],
                "created_at": r["created_at"]
            })
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cur.close()
        conn.close()

@app.get("/api/articles/{article_id}")
def get_article(article_id: str):
    """Retrieves full article details, including generated study notes, flashcards, and practice questions."""
    conn = get_db_connection()
    cur = conn.cursor()
    
    try:
        # 1. Fetch Processed Article details
        cur.execute(
            """
            SELECT p.id, p.raw_article_id, p.title, p.cleaned_content, p.summary, p.published_at, p.relevance_score, p.relevance_explanation, p.gs_paper, p.syllabus_mappings, p.key_entities, p.study_module, p.created_at, r.url as original_url
            FROM processed_articles p
            LEFT JOIN raw_articles r ON p.raw_article_id = r.id
            WHERE p.id = ?;
            """, 
            (article_id,)
        )
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Article not found")
            
        article_data = {
            "id": row["id"],
            "raw_article_id": row["raw_article_id"],
            "title": row["title"],
            "cleaned_content": row["cleaned_content"],
            "summary": row["summary"],
            "published_at": row["published_at"],
            "relevance_score": row["relevance_score"],
            "relevance_explanation": row["relevance_explanation"],
            "gs_paper": row["gs_paper"],
            "syllabus_mappings": json.loads(row["syllabus_mappings"]) if row["syllabus_mappings"] else [],
            "key_entities": json.loads(row["key_entities"]) if row["key_entities"] else {},
            "study_module": json.loads(row["study_module"]) if ("study_module" in row.keys() and row["study_module"]) else None,
            "created_at": row["created_at"],
            "original_url": row["original_url"] if row["original_url"] else "",
            "notes": None,
            "flashcards": [],
            "practice_questions": []
        }
        
        # 2. Fetch Study Notes
        cur.execute(
            """
            SELECT quick_revision_card, complete_topic_explanation, static_integration, 
                   mind_map, pyqs, concept_builder, related_topics, upsc_thinking, interview_prep 
            FROM article_notes WHERE article_id = ?;
            """, 
            (article_id,)
        )
        notes_row = cur.fetchone()
        if notes_row:
            article_data["notes"] = {
                "quick_revision_card": json.loads(notes_row["quick_revision_card"]) if notes_row["quick_revision_card"] else {},
                "complete_topic_explanation": notes_row["complete_topic_explanation"],
                "static_integration": json.loads(notes_row["static_integration"]) if notes_row["static_integration"] else [],
                "mind_map": notes_row["mind_map"],
                "pyqs": json.loads(notes_row["pyqs"]) if notes_row["pyqs"] else [],
                "concept_builder": json.loads(notes_row["concept_builder"]) if notes_row["concept_builder"] else [],
                "related_topics": json.loads(notes_row["related_topics"]) if notes_row["related_topics"] else [],
                "upsc_thinking": json.loads(notes_row["upsc_thinking"]) if notes_row["upsc_thinking"] else {},
                "interview_prep": json.loads(notes_row["interview_prep"]) if notes_row["interview_prep"] else []
            }
            
        # 3. Fetch Flashcards
        cur.execute("SELECT id, front, back FROM flashcards WHERE article_id = ?;", (article_id,))
        card_rows = cur.fetchall()
        for c in card_rows:
            article_data["flashcards"].append({
                "id": c["id"],
                "front": c["front"],
                "back": c["back"]
            })
            
        # 4. Fetch Practice Questions
        cur.execute("SELECT id, type, question_text, options, correct_option, explanation, difficulty FROM practice_questions WHERE article_id = ?;", (article_id,))
        q_rows = cur.fetchall()
        for q in q_rows:
            article_data["practice_questions"].append({
                "id": q["id"],
                "type": q["type"],
                "question_text": q["question_text"],
                "options": json.loads(q["options"]) if q["options"] else None,
                "correct_option": q["correct_option"],
                "explanation": q["explanation"],
                "difficulty": q["difficulty"]
            })
            
        return article_data
        
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cur.close()
        conn.close()

@app.get("/api/flashcards")
def list_flashcards():
    """Retrieves all active recall flashcards across all processed articles."""
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            SELECT f.id, f.article_id, f.front, f.back, p.title as article_title 
            FROM flashcards f
            JOIN processed_articles p ON f.article_id = p.id
            ORDER BY f.created_at DESC;
            """
        )
        rows = cur.fetchall()
        return [{
            "id": r["id"],
            "article_id": r["article_id"],
            "article_title": r["article_title"],
            "front": r["front"],
            "back": r["back"]
        } for r in rows]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cur.close()
        conn.close()

@app.get("/api/questions")
def list_questions(type: Optional[str] = Query(None, description="Filter by question type: PRELIMS or MAINS")):
    """Retrieves all generated exam practice questions."""
    conn = get_db_connection()
    cur = conn.cursor()
    query = """
        SELECT q.id, q.article_id, q.type, q.question_text, q.options, q.correct_option, q.explanation, q.difficulty, p.title as article_title
        FROM practice_questions q
        JOIN processed_articles p ON q.article_id = p.id
    """
    params = []
    if type:
        query += " WHERE q.type = ?"
        params.append(type.upper())
        
    query += " ORDER BY q.created_at DESC;"
    
    try:
        cur.execute(query, params)
        rows = cur.fetchall()
        return [{
            "id": r["id"],
            "article_id": r["article_id"],
            "article_title": r["article_title"],
            "type": r["type"],
            "question_text": r["question_text"],
            "options": json.loads(r["options"]) if r["options"] else None,
            "correct_option": r["correct_option"],
            "explanation": r["explanation"],
            "difficulty": r["difficulty"]
        } for r in rows]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        cur.close()
        conn.close()

@app.post("/api/ingest")
def trigger_ingest(background_tasks: BackgroundTasks):
    """Triggers the collector and AI analysis engine in the background asynchronously."""
    background_tasks.add_task(run_ingestion_sync)
    return {"message": "Ingestion task triggered in background. Processing feeds and classifying articles."}

@app.get("/api/search")
def semantic_search(
    q: str = Query(..., description="The query string to search for"),
    limit: int = Query(5, ge=1, le=20, description="Max search results to return")
):
    """Executes a semantic vector search on Qdrant, retrieving matched SQLite articles sorted by similarity."""
    if not q or not q.strip():
        return []
        
    try:
        # 1. Compute embedding vector
        query_vector = embedder.get_embedding(q)
        
        # 2. Query Qdrant
        search_response = qdrant_client.query_points(
            collection_name=collection_name,
            query=query_vector,
            limit=limit
        )
        
        if not search_response or not search_response.points:
            return []
            
        # Get point UUIDs
        point_ids = [str(r.id) for r in search_response.points]
        scores = {str(r.id): r.score for r in search_response.points}
        
        # 3. Query SQLite for matching details
        conn = get_db_connection()
        cur = conn.cursor()
        
        # SQLite IN query
        placeholders = ",".join(["?"] * len(point_ids))
        cur.execute(
            f"""
            SELECT id, title, summary, relevance_score, gs_paper, created_at 
            FROM processed_articles 
            WHERE id IN ({placeholders});
            """,
            point_ids
        )
        rows = cur.fetchall()
        cur.close()
        conn.close()
        
        # Sort rows based on search score similarity
        result_map = {}
        for r in rows:
            uid = r["id"]
            result_map[uid] = {
                "id": uid,
                "title": r["title"],
                "summary": r["summary"],
                "relevance_score": r["relevance_score"],
                "gs_paper": r["gs_paper"],
                "created_at": r["created_at"],
                "similarity_score": round(float(scores.get(uid, 0.0)), 4)
            }
            
        sorted_results = []
        for uid in point_ids:
            if uid in result_map:
                sorted_results.append(result_map[uid])
                
        return sorted_results
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Semantic search failed: {e}")

class MentorRequest(BaseModel):
    article_id: str
    mode: str  # 'ELI5', 'BEGINNER', 'GRADUATE', 'INTERVIEW', 'ANALOGY', 'MNEMONIC', 'TEST_ME'

@app.post("/api/mentor")
def ai_mentor_explain(req: MentorRequest):
    conn = get_db_connection()
    cur = conn.cursor()
    try:
        cur.execute(
            """
            SELECT p.title, p.cleaned_content, n.complete_topic_explanation 
            FROM processed_articles p
            LEFT JOIN article_notes n ON p.id = n.article_id
            WHERE p.id = ?;
            """,
            (req.article_id,)
        )
        row = cur.fetchone()
        cur.close()
        conn.close()
        
        if not row:
            raise HTTPException(status_code=404, detail="Article or Notes not found")

        title = row["title"]
        notes = row["complete_topic_explanation"] if row["complete_topic_explanation"] else ""

        # Map request mode to specific mentor instructions
        mode_instructions = {
            "ELI5": "Explain the topic like I am a 10-year-old using simple words, fun analogies, and short sentences.",
            "BEGINNER": "Explain the topic like I am a beginner starting UPSC preparation. Introduce all core concepts slowly and clearly.",
            "GRADUATE": "Explain the topic at a graduate/advanced civil services level, highlighting analytical policy dimensions.",
            "INTERVIEW": "Analyze the topic as if prepping for the UPSC Personality Test (Interview). Frame your response as a balanced, professional oral argument.",
            "ANALOGY": "Give a vivid, real-world analogy to help me conceptualize this topic instantly.",
            "MNEMONIC": "Give a clever mnemonic, word association, or memory trick to help me remember the details of this topic.",
            "TEST_ME": "Ask me an interactive question based on this topic. Provide 3-4 options and wait for response, or ask a short analytical question."
        }

        instruction = mode_instructions.get(req.mode.upper(), "Explain this topic clearly.")

        # Call OpenAI to generate explanation
        try:
            api_key = os.getenv("OPENAI_API_KEY")
            client = OpenAI(api_key=api_key)
            model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

            system_prompt = (
                "You are a wise UPSC topper mentor. A candidate is studying the following topic.\n"
                f"Topic: {title}\n\n"
                "Here is the detailed Topic Explanation:\n"
                f"{notes}\n\n"
                f"Your instruction is: {instruction}\n"
                "Respond in a supportive, educational, clear, and highly engaging tone. Keep the explanation punchy, concise (under 250 words), and formatted beautifully with markdown."
            )

            completion = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Please teach me about '{title}' under this mode."}
                ],
                max_tokens=500,
                temperature=0.7
            )
            return {"response": completion.choices[0].message.content}
        except Exception as e:
            print(f"AI Mentor OpenAI request failed: {e}. Using fallback.")
            # Fallback responses for mock testing offline
            fallback_map = {
                "ELI5": f"Imagine {title} is like a neighborhood committee where everyone wants to control the budget. Some want to buy toys, some want to repair roads. Autonomy means letting the committee decide without the government mayor bossing them around!",
                "ANALOGY": f"Think of {title} like a referee in a football match. If the referee is hired directly by one of the teams, they won't make fair decisions. Autonomous institutions need to be independent of the playing teams (ministries) to make credible judgments.",
                "MNEMONIC": "Use the acronym A-C-E: Autonomy ensures Credibility, which drives Economic stability!",
                "BEGINNER": "Welcome to UPSC prep! Start by reading NCERT Class 11. Remember, autonomy means power to take decisions; accountability means answering for the results.",
                "GRADUATE": "At this level, analyze the tension between executive control (under Article 77 rules of business) and statutory autonomy conferred by Parliament charter acts.",
                "INTERVIEW": "Sir/Ma'am, a balanced approach requires functional autonomy for academic and statistical methodology, combined with full audit accountability to the CAG for financial allocations.",
                "TEST_ME": "Here is a quick check: Is the Indian Statistical Institute a Constitutional body, a Statutory body, or an Academic Society under the 1860 Act? (Answer: It is an Academic Society declared an INI by Parliament)."
            }
            return {"response": fallback_map.get(req.mode.upper(), "Autonomy is vital for institutional credibility. Balanced governance ensures public accountability while preserving scientific independence.")}
            
    except Exception as outer_e:
        raise HTTPException(status_code=500, detail=f"AI Mentor execution error: {outer_e}")


# ─── URL Ingestion Endpoint ───────────────────────────────────────────────────

class URLIngestRequest(BaseModel):
    url: str
    source_name: Optional[str] = "Manual Ingest"

@app.post("/api/ingest-url")
def ingest_url(request: URLIngestRequest):
    """Manually ingest a single article URL (crawls, cleans, analyzes, and saves)."""
    import uuid
    url = request.url.strip()
    if not url:
        raise HTTPException(status_code=400, detail="URL cannot be empty")
        
    # Check if duplicate
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT id FROM raw_articles WHERE url = ?;", (url,))
    exists = cur.fetchone() is not None
    
    if exists:
        # Get the processed article ID if it was already processed
        cur.execute(
            "SELECT p.id FROM processed_articles p JOIN raw_articles r ON p.raw_article_id = r.id WHERE r.url = ?;",
            (url,)
        )
        row = cur.fetchone()
        cur.close()
        conn.close()
        if row:
            return {"message": "Article already exists in workspace", "article_id": row["id"]}
        else:
            raise HTTPException(status_code=409, detail="URL already scraped but not processed yet.")
            
    cur.close()
    conn.close()
    
    # 1. Download HTML content
    try:
        raw_html = collector.fetch_article_html(url)
        if not raw_html:
            raise Exception("Empty response")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to fetch content from URL: {e}. Ensure it is a valid public webpage.")
        
    # Extract title from HTML
    title = "Manual Ingested Article"
    try:
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(raw_html, "html.parser")
        if soup.title and soup.title.string:
            title = soup.title.string.strip()
    except:
        pass
        
    # 2. Insert raw record
    conn = get_db_connection()
    cur = conn.cursor()
    raw_id = str(uuid.uuid4())
    try:
        cur.execute(
            "INSERT INTO raw_articles (id, title, url, source, raw_content) VALUES (?, ?, ?, ?, ?);",
            (raw_id, title, url, request.source_name, raw_html)
        )
        conn.commit()
    except Exception as dbe:
        cur.close()
        conn.close()
        raise HTTPException(status_code=500, detail=f"Failed to save raw article in DB: {dbe}")
        
    cur.close()
    conn.close()
    
    # 3. Process through AI pipeline
    try:
        processed_id = article_pipeline.process_article(raw_id, title, url, raw_html)
        return {
            "message": "Successfully ingested and processed article",
            "article_id": processed_id,
            "title": title
        }
    except Exception as e:
        # Clean up the raw entry if pipeline failed so user can try again
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM raw_articles WHERE id = ?;", (raw_id,))
        conn.commit()
        cur.close()
        conn.close()
        raise HTTPException(status_code=500, detail=f"Pipeline processing failed: {e}")

