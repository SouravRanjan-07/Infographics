import os
import sys
import uuid
import sqlite3

# Reconfigure stdout to use UTF-8 on Windows to prevent encoding errors
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Adjust sys.path to find root modules
root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from ingestion.rss.collector import RSSCollector
from ingestion.extractors.html_cleaner import HTMLCleaner
from app.backend.database.connection import get_db_connection

# A sample RSS/HTML mock for fallback testing if internet/feed is offline
MOCK_HTML_PAGE = """
<!DOCTYPE html>
<html>
<head>
    <title>Syllabus and Static links in UPSC preparation</title>
    <style>body { font-family: sans-serif; } .ad-banner { display:none; }</style>
    <script>console.log("ad script");</script>
</head>
<body>
    <header class="header">
        <nav>
            <a href="/home">Home</a> | <a href="/about">About Us</a>
        </nav>
    </header>
    <div id="main-content" class="post-content">
        <h1>Syllabus and Static Linkages in UPSC</h1>
        <p class="meta">Published on 2026-06-29 by UPSC AI Expert</p>
        <div class="ad-banner">Advertisement Banner Here</div>
        <p>Current affairs must be linked with static portions of the syllabus. For example, <strong>Article 243</strong> should be cross-referenced with local self-government articles.</p>
        <h2>Key Recommendations</h2>
        <ul>
            <li>Read daily press releases from PIB.</li>
            <li>Connect schemes to the respective Ministries.</li>
        </ul>
        <table border="1">
            <thead>
                <tr>
                    <th>Syllabus Code</th>
                    <th>Subject Name</th>
                </tr>
            </thead>
            <tbody>
                <tr>
                    <td>GS-2</td>
                    <td>Polity and Governance</td>
                </tr>
                <tr>
                    <td>GS-3</td>
                    <td>Economy and Security</td>
                </tr>
            </tbody>
        </table>
    </div>
    <aside class="sidebar">
        <h3>Related Stories</h3>
        <ul>
            <li><a href="/story-1">Story 1</a></li>
        </ul>
    </aside>
    <footer class="footer">
        <p>© 2026 UPSC AI Workspace. All rights reserved.</p>
    </footer>
</body>
</html>
"""

def test_mock_ingestion_and_cleaning():
    print("\n--- Running Ingestion Test with Local Mock Data ---")
    conn = get_db_connection()
    cur = conn.cursor()
    
    # 1. Insert mock raw article
    mock_id = str(uuid.uuid4())
    mock_url = f"https://mock-upsc-source.org/news-{mock_id}"
    print(f"Writing mock raw article to DB: {mock_url}")
    cur.execute(
        """
        INSERT INTO raw_articles (id, title, url, source, raw_content)
        VALUES (?, ?, ?, ?, ?);
        """,
        (mock_id, "Mock Test: Syllabus and Static Linkages", mock_url, "Mock Source", MOCK_HTML_PAGE)
    )
    conn.commit()
    
    # 2. Fetch and clean it
    cur.execute("SELECT raw_content FROM raw_articles WHERE id = ?;", (mock_id,))
    row = cur.fetchone()
    raw_content = row["raw_content"]
    
    cleaner = HTMLCleaner(base_url=mock_url)
    cleaned_md = cleaner.clean_html(raw_content)
    
    print("\nCleaned Markdown Output:")
    print("=" * 60)
    print(cleaned_md)
    print("=" * 60)
    
    # Validate cleaning results
    assert "Advertisement Banner" not in cleaned_md, "Ad banner was not stripped!"
    assert "About Us" not in cleaned_md, "Header navigation was not stripped!"
    assert "© 2026" not in cleaned_md, "Footer was not stripped!"
    assert "# Syllabus and Static Linkages in UPSC" in cleaned_md, "Header h1 conversion failed!"
    assert "GS-2 | Polity and Governance" in cleaned_md, "Table parsing failed!"
    assert "- Read daily press releases from PIB." in cleaned_md, "List formatting failed!"
    
    # Clean up mock row
    cur.execute("DELETE FROM raw_articles WHERE id = ?;", (mock_id,))
    conn.commit()
    cur.close()
    conn.close()
    print("Mock test completed and verified successfully!")

def test_live_rss_ingestion():
    print("\n--- Running Live RSS Ingestion (from sources.json) ---")
    collector = RSSCollector()
    
    # Run poll, capture maximum 1 new article per feed to avoid spamming
    new_articles = collector.ingest_new_articles(max_new_per_feed=1)
    
    if not new_articles:
        print("No new live articles ingested (already up-to-date or offline).")
        return
        
    print(f"Successfully ingested {len(new_articles)} new live articles.")
    
    # Clean and output the first ingested live article
    first = new_articles[0]
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT raw_content FROM raw_articles WHERE id = ?;", (first["id"],))
    raw_html = cur.fetchone()["raw_content"]
    cur.close()
    conn.close()
    
    cleaner = HTMLCleaner(base_url=first["url"])
    cleaned_text = cleaner.clean_html(raw_html)
    
    print(f"\nLive Cleaned Sample: '{first['title']}' ({first['url']})")
    print("-" * 50)
    print(cleaned_text[:600] + "\n...")
    print("-" * 50)

if __name__ == "__main__":
    print("=== Ingestion & HTML Extraction Test Suite ===")
    try:
        # 1. Run local mock verification
        test_mock_ingestion_and_cleaning()
        
        # 2. Try running live RSS ingestion
        test_live_rss_ingestion()
        
        print("\n=== SUCCESS: Ingestion & Cleaner verification passed! ===")
        sys.exit(0)
    except Exception as e:
        print(f"\n=== FAILURE: Ingestion tests failed: {e} ===")
        import traceback
        traceback.print_exc()
        sys.exit(1)
