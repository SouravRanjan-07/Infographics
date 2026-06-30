import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8')
conn = sqlite3.connect('database/database.db')
conn.row_factory = sqlite3.Row
cur = conn.cursor()

cur.execute("SELECT title, url, source FROM raw_articles WHERE title LIKE '%रक्षा अलंकरण%' OR title LIKE '%समर फैंसी फूड%';")
for r in cur.fetchall():
    print("Title:", r["title"])
    print("URL:", r["url"])
    print("Source:", r["source"])
    print("-" * 50)

conn.close()
