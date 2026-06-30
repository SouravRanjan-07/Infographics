import sqlite3
import sys

sys.stdout.reconfigure(encoding='utf-8')
conn = sqlite3.connect('database/database.db')
conn.row_factory = sqlite3.Row
cur = conn.cursor()

# Find articles containing peon or Jharkhand
cur.execute("SELECT id, title, gs_paper, relevance_score FROM processed_articles WHERE title LIKE '%peon%' OR title LIKE '%Jharkhand%';")
for r in cur.fetchall():
    print(r['gs_paper'], ':', r['title'], '(', r['relevance_score'], ') ID:', r['id'])

conn.close()
