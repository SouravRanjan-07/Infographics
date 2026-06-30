import os
import sys
import uuid
import json
from datetime import datetime
from dotenv import load_dotenv

# Reconfigure stdout to use UTF-8 on Windows to prevent encoding errors
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Adjust sys.path to find root app modules
root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from app.backend.database.connection import get_db_connection
from ingestion.extractors.html_cleaner import HTMLCleaner
from ai.pipelines.relevance_pipeline import RelevancePipeline
from ai.embeddings.embedder import OpenAIEmbedder
from ai.pipelines.analysis_pipeline import AnalysisPipeline
from qdrant_client import QdrantClient
from qdrant_client.http.models import PointStruct

class ArticlePipeline:
    def __init__(self):
        load_dotenv(os.path.join(root_dir, ".env"))
        self.threshold = int(os.getenv("RELEVANCE_THRESHOLD", "70"))
        
        # Connect to local persistent Qdrant
        qdrant_path = os.path.join(root_dir, os.getenv("QDRANT_STORAGE_PATH", "storage/embeddings/qdrant_db"))
        self.qdrant_client = QdrantClient(path=qdrant_path)
        self.collection_name = "articles"
        
        # Pipelines
        self.relevance_pipeline = RelevancePipeline()
        self.embedder = OpenAIEmbedder()
        self.analysis_pipeline = AnalysisPipeline()

    def get_unprocessed_articles(self) -> list:
        """Fetches raw articles that have not yet been evaluated by the AI relevance pipeline."""
        conn = get_db_connection()
        cur = conn.cursor()
        
        # Find raw articles that do not have a processed article reference
        cur.execute(
            """
            SELECT r.id, r.title, r.url, r.source, r.raw_content 
            FROM raw_articles r 
            LEFT JOIN processed_articles p ON r.id = p.raw_article_id 
            WHERE p.raw_article_id IS NULL;
            """
        )
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return rows

    def process_all_pending_articles(self) -> int:
        """Processes all unprocessed raw articles in the database."""
        pending = self.get_unprocessed_articles()
        print(f"Found {len(pending)} pending articles to evaluate.")
        
        processed_count = 0
        for row in pending:
            raw_id = row["id"]
            title = row["title"]
            url = row["url"]
            source = row["source"]
            raw_content = row["raw_content"]
            
            print(f"\nProcessing '{title}' ({source})...")
            try:
                self.process_article(raw_id, title, url, raw_content)
                processed_count += 1
            except Exception as e:
                print(f"Failed to process raw article {raw_id}: {e}")
                
        return processed_count
    def process_article(self, raw_id: str, title: str, url: str, raw_content: str):
        """Processes a single raw article: cleans, analyzes, and saves results."""
        # Check if already processed to prevent duplicate records
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT id FROM processed_articles WHERE raw_article_id = ? OR title = ?;", (raw_id, title))
        existing = cur.fetchone()
        cur.close()
        conn.close()
        if existing:
            print(f"Article '{title}' already processed. Skipping.")
            return existing[0]

        # 1. Clean HTML
        cleaner = HTMLCleaner(base_url=url)
        cleaned_markdown = cleaner.clean_html(raw_content)
        
        # 2. Score relevance & classify
        analysis = self.relevance_pipeline.analyze_article(title, cleaned_markdown)
        print(f"Relevance Score: {analysis.relevance_score} (Threshold: {self.threshold})")
        print(f"GS Paper: {analysis.gs_paper.value}")
        
        # 3. Store processed record in SQLite
        conn = get_db_connection()
        cur = conn.cursor()
        processed_id = str(uuid.uuid4())
        
        try:
            # Map syllabus and entities to JSON strings for SQLite storage
            syllabus_json = json.dumps([m.model_dump() for m in analysis.syllabus_mappings])
            entities_json = json.dumps(analysis.key_entities.model_dump())
            
            cur.execute(
                """
                INSERT INTO processed_articles (
                    id, raw_article_id, title, cleaned_content, summary, 
                    published_at, relevance_score, relevance_explanation, gs_paper,
                    syllabus_mappings, key_entities
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    processed_id,
                    raw_id,
                    title,
                    cleaned_markdown,
                    analysis.summary,
                    datetime.now().isoformat(),
                    analysis.relevance_score,
                    analysis.relevance_explanation,
                    analysis.gs_paper.value,
                    syllabus_json,
                    entities_json
                )
            )
            
            # 4. Generate Embeddings & index in Qdrant ONLY if relevant
            if analysis.relevance_score >= self.threshold:
                print("Article is relevant. Generating embedding and indexing in Qdrant...")
                vector = self.embedder.get_embedding(cleaned_markdown)
                
                # Format processed UUID to standard UUID for Qdrant compatibility
                qdrant_uuid = str(uuid.UUID(processed_id))
                
                self.qdrant_client.upsert(
                    collection_name=self.collection_name,
                    points=[
                        PointStruct(
                            id=qdrant_uuid,
                            vector=vector,
                            payload={
                                "title": title,
                                "url": url,
                                "gs_paper": analysis.gs_paper.value,
                                "relevance_score": analysis.relevance_score,
                                "syllabus": [m.topic for m in analysis.syllabus_mappings]
                            }
                        )
                    ]
                )
                print(f"Indexed in Qdrant under point ID: {qdrant_uuid}")
                
                # Generate UPSC Study Materials (Study Notes, Flashcards, Questions)
                print("Generating UPSC study materials (notes, flashcards, practice questions)...")
                
                # 4.1 Generate Study Notes
                notes = self.analysis_pipeline.generate_study_notes(title, cleaned_markdown)
                cur.execute(
                    """
                    INSERT INTO article_notes (
                         id, article_id, quick_revision_card, complete_topic_explanation, 
                         static_integration, mind_map, pyqs, concept_builder, 
                         related_topics, upsc_thinking, interview_prep
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        str(uuid.uuid4()), 
                        processed_id, 
                        json.dumps(notes.quick_revision_card.model_dump()),
                        notes.complete_topic_explanation,
                        json.dumps([l.model_dump() for l in notes.static_integration]),
                        notes.mind_map,
                        json.dumps([l.model_dump() for l in notes.pyqs]),
                        json.dumps([l.model_dump() for l in notes.concept_builder]),
                        json.dumps([l.model_dump() for l in notes.related_topics]),
                        json.dumps(notes.upsc_thinking.model_dump()),
                        json.dumps([l.model_dump() for l in notes.interview_prep])
                    )
                )
                print("Saved UPSC Knowledge Node in database.")
                
                # 4.2 Generate and save new UPSCStudyModule
                try:
                    print("Generating new topic-centric study module...")
                    study_module = self.analysis_pipeline.generate_study_module(title, cleaned_markdown)
                    study_module_json = json.dumps(study_module.model_dump())
                    cur.execute(
                        "UPDATE processed_articles SET study_module = ? WHERE id = ?;",
                        (study_module_json, processed_id)
                    )
                    print("Saved new UPSCStudyModule in processed_articles table.")
                except Exception as ex:
                    print(f"Failed to save new UPSCStudyModule: {ex}")

                
                # 4.2 Generate Flashcards
                cards = self.analysis_pipeline.generate_flashcards(title, cleaned_markdown)
                for card in cards:
                    cur.execute(
                        """
                        INSERT INTO flashcards (id, article_id, front, back)
                        VALUES (?, ?, ?, ?);
                        """,
                        (str(uuid.uuid4()), processed_id, card.front, card.back)
                    )
                print(f"Saved {len(cards)} revision flashcards.")
                
                # 4.3 Generate Practice Questions
                questions = self.analysis_pipeline.generate_practice_questions(title, cleaned_markdown)
                for q in questions:
                    cur.execute(
                        """
                        INSERT INTO practice_questions (id, article_id, type, question_text, options, correct_option, explanation, difficulty)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                        """,
                        (
                            str(uuid.uuid4()),
                            processed_id,
                            q.type.value,
                            q.question_text,
                            json.dumps(q.options) if q.options else None,
                            q.correct_option,
                            q.explanation,
                            q.difficulty.value
                        )
                    )
                print("Saved practice questions (Prelims & Mains).")
            else:
                print("Article is not relevant. Skipping vector indexing and study material generation to save costs.")
                
            conn.commit()
            print("Successfully saved processed results in SQLite.")
            return processed_id
            
        except Exception as e:
            conn.rollback()
            print(f"Transaction failed, rolled back: {e}")
            raise e
        finally:
            cur.close()
            conn.close()

if __name__ == "__main__":
    print("=== Run Article Pipeline ===")
    pipeline = ArticlePipeline()
    pipeline.process_all_pending_articles()
