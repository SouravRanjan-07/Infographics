-- SQLite Schema for UPSC AI Workspace

-- Enable Foreign Keys (run on connection)
PRAGMA foreign_keys = ON;

-- Raw Articles Table
CREATE TABLE IF NOT EXISTS raw_articles (
    id TEXT PRIMARY KEY, -- UUID string
    title TEXT NOT NULL,
    url TEXT UNIQUE NOT NULL,
    source TEXT NOT NULL,
    raw_content TEXT NOT NULL,
    scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Processed Articles Table
CREATE TABLE IF NOT EXISTS processed_articles (
    id TEXT PRIMARY KEY, -- UUID string
    raw_article_id TEXT REFERENCES raw_articles(id) ON DELETE SET NULL,
    title TEXT NOT NULL,
    cleaned_content TEXT NOT NULL,
    summary TEXT,
    published_at TIMESTAMP,
    relevance_score INTEGER CHECK (relevance_score >= 0 AND relevance_score <= 100),
    relevance_explanation TEXT,
    gs_paper TEXT CHECK (gs_paper IN ('GS-1', 'GS-2', 'GS-3', 'GS-4', 'ESSAY', 'NONE')),
    syllabus_mappings TEXT DEFAULT '[]', -- JSON String
    key_entities TEXT DEFAULT '{}',      -- JSON String
    study_module TEXT,                   -- JSON String (UPSCStudyModule)
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_processed_relevance ON processed_articles(relevance_score);
CREATE INDEX IF NOT EXISTS idx_processed_gs_paper ON processed_articles(gs_paper);
CREATE INDEX IF NOT EXISTS idx_raw_url ON raw_articles(url);

-- Deduplication Clusters
CREATE TABLE IF NOT EXISTS deduplication_clusters (
    id TEXT PRIMARY KEY, -- UUID string
    canonical_article_id TEXT NOT NULL REFERENCES processed_articles(id) ON DELETE CASCADE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS cluster_members (
    cluster_id TEXT NOT NULL REFERENCES deduplication_clusters(id) ON DELETE CASCADE,
    article_id TEXT NOT NULL REFERENCES processed_articles(id) ON DELETE CASCADE,
    PRIMARY KEY (cluster_id, article_id)
);

-- Detailed AI-Generated Notes (Redesigned as UPSC Knowledge Nodes)
CREATE TABLE IF NOT EXISTS article_notes (
    id TEXT PRIMARY KEY, -- UUID string
    article_id TEXT UNIQUE NOT NULL REFERENCES processed_articles(id) ON DELETE CASCADE,
    quick_revision_card TEXT NOT NULL, -- JSON String
    complete_topic_explanation TEXT NOT NULL, -- Markdown String
    static_integration TEXT NOT NULL, -- JSON String
    mind_map TEXT NOT NULL, -- Text-based hierarchy or graph
    pyqs TEXT NOT NULL, -- JSON String
    concept_builder TEXT NOT NULL, -- JSON String
    related_topics TEXT NOT NULL, -- JSON String
    upsc_thinking TEXT NOT NULL, -- JSON String
    interview_prep TEXT NOT NULL, -- JSON String
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Revision Flashcards
CREATE TABLE IF NOT EXISTS flashcards (
    id TEXT PRIMARY KEY, -- UUID string
    article_id TEXT NOT NULL REFERENCES processed_articles(id) ON DELETE CASCADE,
    front TEXT NOT NULL,
    back TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_flashcards_article ON flashcards(article_id);

-- Practice Questions (Prelims & Mains)
CREATE TABLE IF NOT EXISTS practice_questions (
    id TEXT PRIMARY KEY, -- UUID string
    article_id TEXT NOT NULL REFERENCES processed_articles(id) ON DELETE CASCADE,
    type TEXT CHECK (type IN ('PRELIMS', 'MAINS')),
    question_text TEXT NOT NULL,
    options TEXT, -- JSON Array of strings e.g. ["Option A", "Option B"]
    correct_option TEXT,
    explanation TEXT NOT NULL,
    difficulty TEXT CHECK (difficulty IN ('EASY', 'MEDIUM', 'HARD')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_questions_article ON practice_questions(article_id);

-- Compiled Revision Resources
CREATE TABLE IF NOT EXISTS revision_resources (
    id TEXT PRIMARY KEY, -- UUID string
    title TEXT NOT NULL,
    type TEXT CHECK (type IN ('DAILY', 'WEEKLY', 'MONTHLY', 'SUBJECT_WISE')),
    content TEXT NOT NULL,
    article_ids TEXT NOT NULL, -- JSON Array of UUID strings
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
