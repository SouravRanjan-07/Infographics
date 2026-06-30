"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import styles from "./page.module.css";

interface ArticleSummary {
  id: string;
  title: string;
  summary: string;
  relevance_score: number;
  gs_paper: string;
  created_at: string;
  similarity_score?: number;
}

export default function Dashboard() {
  const router = useRouter();
  const [metrics, setMetrics] = useState({
    totalArticles: 0,
    totalCards: 0,
    totalQuestions: 0,
    avgRelevance: 0,
  });
  const [recentArticles, setRecentArticles] = useState<ArticleSummary[]>([]);
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState<ArticleSummary[] | null>(null);
  const [isSearching, setIsSearching] = useState(false);
  const [isSyncing, setIsSyncing] = useState(false);
  const [syncStatus, setSyncStatus] = useState("");

  const backendUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

  // Load Dashboard Data
  const loadDashboardData = async () => {
    try {
      // 1. Fetch Articles
      const articlesRes = await fetch(`${backendUrl}/api/articles`);
      if (articlesRes.ok) {
        const articles: ArticleSummary[] = await articlesRes.json();
        
        // Show articles with any score >= 40 (fallback gives 50 to general news)
        const relevantOnly = articles.filter(a => a.relevance_score >= 40);
        setRecentArticles(relevantOnly.slice(0, 8));
        
        // Calc average score
        const totalScore = articles.reduce((acc, curr) => acc + curr.relevance_score, 0);
        const avg = articles.length > 0 ? Math.round(totalScore / articles.length) : 0;
        
        setMetrics(prev => ({
          ...prev,
          totalArticles: articles.length,
          avgRelevance: avg
        }));
      }

      // 2. Fetch Flashcards Count
      const cardsRes = await fetch(`${backendUrl}/api/flashcards`);
      if (cardsRes.ok) {
        const cards = await cardsRes.json();
        setMetrics(prev => ({ ...prev, totalCards: cards.length }));
      }

      // 3. Fetch Questions Count
      const questionsRes = await fetch(`${backendUrl}/api/questions`);
      if (questionsRes.ok) {
        const questions = await questionsRes.json();
        setMetrics(prev => ({ ...prev, totalQuestions: questions.length }));
      }

    } catch (err) {
      console.warn("Failed to contact FastAPI server. Running in offline/mock display mode.", err);
      // Heuristic fallback mock data if local server is offline
      setMetrics({
        totalArticles: 6,
        totalCards: 4,
        totalQuestions: 3,
        avgRelevance: 70,
      });
      setRecentArticles([
        {
          id: "1",
          title: "Significance of the 73rd Constitutional Amendment Act",
          summary: "Summary of Panchayati Raj institutions evolution and local self-government empowerment.",
          relevance_score: 90,
          gs_paper: "GS-2",
          created_at: new Date().toISOString()
        },
        {
          id: "2",
          title: "In an uncertain world, India’s diplomacy is a shield",
          summary: "Summary of India's foreign policy challenges, strategic autonomy, diaspora welfare, and energy security.",
          relevance_score: 80,
          gs_paper: "GS-2",
          created_at: new Date().toISOString()
        },
        {
          id: "3",
          title: "Why the Indian Statistical Institute must retain its society structure",
          summary: "Autonomy vs governance issues of Statutory planning bodies like ISI.",
          relevance_score: 75,
          gs_paper: "GS-3",
          created_at: new Date().toISOString()
        }
      ]);
    }
  };

  useEffect(() => {
    loadDashboardData();
  }, []);

  // Handle Ingest Sync
  const triggerIngestSync = async () => {
    setIsSyncing(true);
    setSyncStatus("Contacting ingestion feeds...");
    try {
      const res = await fetch(`${backendUrl}/api/ingest`, { method: "POST" });
      if (res.ok) {
        const data = await res.json();
        setSyncStatus("Ingestion pipeline started in background successfully!");
        setTimeout(() => {
          setSyncStatus("");
          loadDashboardData();
        }, 3000);
      } else {
        setSyncStatus("Sync call returned an error.");
      }
    } catch (err) {
      console.error(err);
      setSyncStatus("Sync failed: Local backend server offline.");
      setTimeout(() => setSyncStatus(""), 3000);
    } finally {
      setIsSyncing(false);
    }
  };

  // Handle Semantic Search
  const handleSearchSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!searchQuery.trim()) {
      setSearchResults(null);
      return;
    }

    setIsSearching(true);
    try {
      const res = await fetch(`${backendUrl}/api/search?q=${encodeURIComponent(searchQuery)}`);
      if (res.ok) {
        const data = await res.json();
        setSearchResults(data);
      } else {
        setSearchResults([]);
      }
    } catch (err) {
      console.warn("Search failed: Backend offline. Generating mock matches.", err);
      // Mock search filters
      const q = searchQuery.toLowerCase();
      const mockMatches = recentArticles.filter(
        a => a.title.toLowerCase().includes(q) || a.summary.toLowerCase().includes(q)
      ).map(a => ({ ...a, similarity_score: 0.85 }));
      setSearchResults(mockMatches);
    } finally {
      setIsSearching(false);
    }
  };

  return (
    <div className="fade-in">
      {/* Header Panel */}
      <div className={styles.header}>
        <div>
          <h1 style={{ fontSize: "2rem", fontWeight: 800 }}>UPSC Current Affairs Workspace</h1>
          <p style={{ color: "var(--text-secondary)", marginTop: "0.25rem" }}>
            AI-powered personal news filtering and study notes workspace.
          </p>
        </div>
        <button 
          onClick={triggerIngestSync} 
          disabled={isSyncing}
          className={styles.btnPrimary}
        >
          <span>🔄</span> {isSyncing ? "Syncing..." : "Sync News"}
        </button>
      </div>

      {syncStatus && (
        <div style={{
          background: "rgba(229, 193, 88, 0.1)",
          border: "1px solid var(--accent-gold)",
          color: "var(--accent-gold)",
          padding: "1rem",
          borderRadius: "var(--border-radius-md)",
          marginTop: "1.5rem",
          fontWeight: 500
        }}>
          {syncStatus}
        </div>
      )}

      {/* Metrics Banner */}
      <div className={styles.statsGrid} style={{ marginTop: "2.5rem" }}>
        <div className={`${styles.statCard} glass-panel`}>
          <span className={styles.statLabel}>Processed News</span>
          <span className={styles.statVal}>{metrics.totalArticles}</span>
          <span className={styles.statDesc}>Articles cataloged</span>
        </div>
        <div className={`${styles.statCard} glass-panel`}>
          <span className={styles.statLabel}>Revision Deck</span>
          <span className={styles.statVal}>{metrics.totalCards}</span>
          <span className={styles.statDesc}>Active flashcards</span>
        </div>
        <div className={`${styles.statCard} glass-panel`}>
          <span className={styles.statLabel}>Practice Bank</span>
          <span className={styles.statVal}>{metrics.totalQuestions}</span>
          <span className={styles.statDesc}>MCQs & Mains questions</span>
        </div>
        <div className={`${styles.statCard} glass-panel`}>
          <span className={styles.statLabel}>Average Relevance</span>
          <span className={styles.statVal} style={{ color: "var(--accent-gold)" }}>
            {metrics.avgRelevance}%
          </span>
          <span className={styles.statDesc}>Syllabus match rate</span>
        </div>
      </div>

      {/* Interactive Main Area */}
      <div className={styles.dashboardGrid} style={{ marginTop: "2.5rem" }}>
        {/* Left Column: Recent High-Relevance Articles */}
        <div>
          <h2 className={styles.sectionTitle}>
            <span>⭐</span> High-Relevance Study Material
          </h2>
          
          <div className={styles.cardList}>
            {recentArticles.length === 0 ? (
              <div className="glass-panel" style={{ padding: "3rem", textAlign: "center", color: "var(--text-muted)" }}>
                No processed current affairs found. Click "Sync News" above to trigger ingestion.
              </div>
            ) : (
              recentArticles.map(art => (
                <div 
                  key={art.id} 
                  className={`${styles.articleCard} glass-panel`}
                  onClick={() => router.push(`/syllabus?id=${art.id}`)}
                >
                  <div className={styles.articleMeta}>
                    <span className={`${styles.badge} ${
                      art.gs_paper === "GS-1" ? styles.badgeGS1 :
                      art.gs_paper === "GS-2" ? styles.badgeGS2 :
                      art.gs_paper === "GS-3" ? styles.badgeGS3 :
                      art.gs_paper === "GS-4" ? styles.badgeGS4 :
                      styles.badgeOther
                    }`}>
                      {art.gs_paper}
                    </span>
                    <span className={styles.scoreLabel}>Score: {art.relevance_score}/100</span>
                    <span className={styles.sourceLabel}>
                      {new Date(art.created_at).toLocaleDateString(undefined, {
                        month: "short",
                        day: "numeric",
                        year: "numeric"
                      })}
                    </span>
                  </div>
                  <h3 className={styles.articleTitle}>{art.title}</h3>
                  <p className={styles.articleSummary}>{art.summary}</p>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Right Column: Semantic Search Engine */}
        <div>
          <h2 className={styles.sectionTitle}>
            <span>🔍</span> Semantic Concept Search
          </h2>
          
          <div className="glass-panel" style={{ padding: "2rem", display: "flex", flexDirection: "column", gap: "1.5rem" }}>
            <p style={{ fontStyle: "italic", fontSize: "0.85rem", color: "var(--text-secondary)" }}>
              Query your second brain. Search by concept (e.g. "devolution of funds" or "bilateral diplomacy") rather than exact keywords.
            </p>
            
            <form onSubmit={handleSearchSubmit} className={styles.searchWrapper}>
              <input 
                type="text"
                placeholder="Type concepts to search..."
                className={styles.searchInput}
                value={searchQuery}
                onChange={e => setSearchQuery(e.target.value)}
              />
              <button 
                type="submit" 
                disabled={isSearching}
                style={{
                  position: "absolute",
                  right: "8px",
                  background: "none",
                  border: "none",
                  cursor: "pointer",
                  fontSize: "1.2rem"
                }}
              >
                {isSearching ? "⏳" : "🔍"}
              </button>
            </form>

            {searchResults !== null && (
              <div style={{ marginTop: "1rem" }}>
                <h4 style={{ fontSize: "0.9rem", fontWeight: 700, color: "var(--accent-gold)", marginBottom: "1rem" }}>
                  Search Results ({searchResults.length})
                </h4>
                
                <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
                  {searchResults.length === 0 ? (
                    <div style={{ fontSize: "0.85rem", color: "var(--text-muted)", textAlign: "center", padding: "1.5rem" }}>
                      No matching concepts found.
                    </div>
                  ) : (
                    searchResults.map(res => (
                      <div 
                        key={res.id} 
                        style={{
                          padding: "1rem",
                          border: "1px solid var(--card-border)",
                          borderRadius: "var(--border-radius-sm)",
                          background: "rgba(255, 255, 255, 0.01)",
                          display: "flex",
                          flexDirection: "column",
                          gap: "0.5rem"
                        }}
                      >
                        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                          <span className={styles.badge} style={{ padding: "0.2rem 0.4rem", fontSize: "0.6rem", background: "rgba(255,255,255,0.05)" }}>
                            {res.gs_paper}
                          </span>
                          <span style={{ fontSize: "0.75rem", fontWeight: 700, color: "var(--accent-gold)" }}>
                            Match: {res.similarity_score !== undefined ? `${Math.round(res.similarity_score * 100)}%` : "High"}
                          </span>
                        </div>
                        <h5 style={{ fontSize: "0.95rem", fontWeight: 700 }}>{res.title}</h5>
                      </div>
                    ))
                  )}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
