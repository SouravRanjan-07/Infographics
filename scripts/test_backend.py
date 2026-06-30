import os
import sys
import time
import subprocess
import requests

# Reconfigure stdout to use UTF-8 on Windows to prevent encoding errors
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Adjust sys.path to find root app modules
root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

BASE_URL = "http://localhost:8080"

def test_api_endpoints():
    print("\n--- Sending Requests to FastAPI Server ---")
    
    # 1. Test Root
    res = requests.get(f"{BASE_URL}/")
    print(f"Root endpoint: {res.status_code} | Response: {res.json()}")
    assert res.status_code == 200, "Root failed!"
    
    # 2. Test Articles List
    res = requests.get(f"{BASE_URL}/api/articles")
    articles = res.json()
    print(f"List articles: {res.status_code} | Total: {len(articles)}")
    assert res.status_code == 200, "Articles list failed!"
    
    if not articles:
        print("Error: No processed articles found to run detailed tests.")
        return
        
    # Get a processed article ID for detailed checks
    # Prefer the ISI article we processed in Milestone 4 if possible
    article_id = None
    for a in articles:
        if "Statistical Institute" in a["title"]:
            article_id = a["id"]
            break
    if not article_id:
        article_id = articles[0]["id"]
        
    print(f"Using test article ID: {article_id}")
    
    # 3. Test Single Article Details
    res = requests.get(f"{BASE_URL}/api/articles/{article_id}")
    detail = res.json()
    print(f"Article details: {res.status_code} | Title: '{detail['title']}'")
    print(f"Has notes: {detail['notes'] is not None} | Total flashcards: {len(detail['flashcards'])} | Total questions: {len(detail['practice_questions'])}")
    assert res.status_code == 200, "Article detail failed!"
    if detail['notes']:
        assert "Context and Background" in detail['notes']['notes_content'], "Study notes structure incorrect!"
        
    # 4. Test Flashcards Endpoint
    res = requests.get(f"{BASE_URL}/api/flashcards")
    cards = res.json()
    print(f"List flashcards: {res.status_code} | Total cards: {len(cards)}")
    assert res.status_code == 200, "Flashcards list failed!"
    
    # 5. Test Questions Endpoint
    res = requests.get(f"{BASE_URL}/api/questions")
    questions = res.json()
    print(f"List questions: {res.status_code} | Total questions: {len(questions)}")
    assert res.status_code == 200, "Questions list failed!"
    
    # 6. Test Ingestion Trigger (Post)
    res = requests.post(f"{BASE_URL}/api/ingest")
    print(f"Trigger ingest: {res.status_code} | Message: {res.json()['message']}")
    assert res.status_code == 200, "Ingestion trigger failed!"
    
    # 7. Test Semantic Search
    search_query = "Panchayati Raj autonomy"
    res = requests.get(f"{BASE_URL}/api/search", params={"q": search_query})
    search_results = res.json()
    print(f"Semantic search for '{search_query}': {res.status_code} | Results: {len(search_results)}")
    assert res.status_code == 200, "Semantic search failed!"
    for r in search_results:
        print(f" - Title: '{r['title']}' | Score: {r['similarity_score']} | GS Paper: {r['gs_paper']}")

if __name__ == "__main__":
    print("=== UPSC AI Workspace: FastAPI Backend Test ===")
    
    # Start uvicorn server in a separate subprocess on port 8080 (to avoid conflict)
    # We execute uvicorn via python -m uvicorn app.backend.main:app
    cmd = [sys.executable, "-m", "uvicorn", "app.backend.main:app", "--port", "8080", "--log-level", "warning"]
    print(f"Launching FastAPI backend process: {' '.join(cmd)}")
    
    proc = subprocess.Popen(cmd, cwd=root_dir)
    
    # Wait for server to boot up
    print("Waiting 3 seconds for server to start...")
    time.sleep(3.0)
    
    try:
        test_api_endpoints()
        print("\n=== SUCCESS: All FastAPI backend API checks passed! ===")
        exit_code = 0
    except Exception as e:
        print(f"\n=== FAILURE: API checks failed with error: {e} ===")
        import traceback
        traceback.print_exc()
        exit_code = 1
    finally:
        # Shut down backend server process
        print("\nShutting down backend server...")
        proc.terminate()
        proc.wait()
        print("Server process shut down successfully.")
        
    sys.exit(exit_code)
