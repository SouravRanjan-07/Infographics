import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8')
conn = sqlite3.connect('database/database.db')
conn.row_factory = sqlite3.Row
cur = conn.cursor()

cur.execute("SELECT id, raw_article_id, title FROM processed_articles WHERE title LIKE '%रक्षा अलंकरण%' OR title LIKE '%समर फैंसी फूड%';")
for r in cur.fetchall():
    print("ID:", r["id"])
    print("Raw ID:", r["raw_article_id"])
    print("Title:", r["title"])
    print("-" * 50)

conn.close()
