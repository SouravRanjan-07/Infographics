import os
import sys
import uuid
import json
import requests
import feedparser
from datetime import datetime

# Reconfigure stdout to use UTF-8 on Windows to prevent encoding errors
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Adjust sys.path to resolve imports from root directory
root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from app.backend.database.connection import get_db_connection

class RSSCollector:
    def __init__(self, sources_path: str = ""):
        if not sources_path:
            self.sources_path = os.path.join(root_dir, "ingestion", "sources.json")
        else:
            self.sources_path = sources_path
            
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }

    def load_sources(self):
        """Loads configuration from sources.json."""
        if not os.path.exists(self.sources_path):
            print(f"Sources file not found at: {self.sources_path}")
            return []
        with open(self.sources_path, "r") as f:
            return json.load(f)

    def is_url_scraped(self, url: str) -> bool:
        """Checks if a URL has already been scraped to avoid duplication."""
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT id FROM raw_articles WHERE url = ?;", (url,))
        exists = cur.fetchone() is not None
        cur.close()
        conn.close()
        return exists

    def fetch_article_html(self, url: str) -> str:
        """Fetches the raw HTML content of an article with a timeout."""
        try:
            response = requests.get(url, headers=self.headers, timeout=10)
            response.raise_for_status()
            return response.text
        except Exception as e:
            print(f"Failed to fetch content from {url}: {e}")
            return ""

    def ingest_new_articles(self, max_new_per_feed: int = 5) -> list:
        """
        Polls configured RSS sources, fetches new articles,
        and saves them to the database.
        """
        sources = self.load_sources()
        ingested_articles = []
        conn = get_db_connection()
        
        for source in sources:
            source_name = source["name"]
            feed_url = source["url"]
            print(f"\nProcessing feed '{source_name}'...")
            
            try:
                response = requests.get(feed_url, headers=self.headers, timeout=15)
                response.raise_for_status()
                feed = feedparser.parse(response.content)
                if not feed.entries:
                    print(f"No entries found in feed: {source_name}")
                    continue
                    
                new_count = 0
                for entry in feed.entries:
                    if new_count >= max_new_per_feed:
                        print(f"Reached cap of {max_new_per_feed} new articles for this poll session.")
                        break
                        
                    title = entry.get("title", "No Title")
                    url = entry.get("link", "")
                    
                    if not url:
                        continue
                        
                    # Skip duplicate URLs
                    if self.is_url_scraped(url):
                        continue
                        
                    print(f"New article found: '{title}' at {url}")
                    print("Downloading content...")
                    raw_html = self.fetch_article_html(url)
                    
                    if not raw_html:
                        print("Skipping due to empty content.")
                        continue
                        
                    # Insert raw article
                    article_id = str(uuid.uuid4())
                    cur = conn.cursor()
                    cur.execute(
                        """
                        INSERT INTO raw_articles (id, title, url, source, raw_content)
                        VALUES (?, ?, ?, ?, ?);
                        """,
                        (article_id, title, url, source_name, raw_html)
                    )
                    conn.commit()
                    cur.close()
                    
                    ingested_articles.append({
                        "id": article_id,
                        "title": title,
                        "url": url,
                        "source": source_name
                    })
                    new_count += 1
                    
                print(f"Ingested {new_count} new articles from {source_name}.")
                
            except Exception as e:
                print(f"Error processing feed {source_name}: {e}")
                
        conn.close()
        return ingested_articles

if __name__ == "__main__":
    print("=== Run RSS Collector ===")
    collector = RSSCollector()
    new_articles = collector.ingest_new_articles(max_new_per_feed=2)
    print(f"\nTotal new articles ingested: {len(new_articles)}")
