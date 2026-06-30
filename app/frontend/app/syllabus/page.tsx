"use client";

import { useState, useEffect, Suspense } from "react";
import { useSearchParams } from "next/navigation";
import styles from "../page.module.css";

// ─── Types ─────────────────────────────────────────────────────────────────────

interface StudyNoteSection { section_title: string; icon: string; bullets: string[]; }
interface KeywordEntry { term: string; definition: string; importance: string; example: string; upsc_fact: string; common_mistake: string; }
interface StaticRef { source: string; chapter: string; relevance: string; }
interface UPSCStudyModule {
  topic: string; why_in_news: string;
  study_notes: StudyNoteSection[];
  keywords: KeywordEntry[];
  static_references: StaticRef[];
  key_takeaway: string;
}
interface ArticleDetail {
  id: string; title: string; summary: string; published_at: string;
  relevance_score: number; gs_paper: string; created_at: string; original_url?: string;
  study_module?: UPSCStudyModule | null;
  notes?: any | null;
}

// ─── Constants ──────────────────────────────────────────────────────────────────

const GS_COLORS: Record<string, { bg: string; color: string; border: string }> = {
  "GS-1": { bg: "rgba(59,130,246,0.1)",  color: "#60a5fa",               border: "rgba(59,130,246,0.2)"  },
  "GS-2": { bg: "rgba(229,193,88,0.1)",  color: "var(--accent-gold)",    border: "rgba(229,193,88,0.2)"  },
  "GS-3": { bg: "rgba(16,185,129,0.1)",  color: "var(--accent-green)",   border: "rgba(16,185,129,0.2)"  },
  "GS-4": { bg: "rgba(239,68,68,0.1)",   color: "var(--accent-red)",     border: "rgba(239,68,68,0.2)"   },
  "ESSAY":{ bg: "rgba(168,85,247,0.1)",  color: "#c084fc",               border: "rgba(168,85,247,0.2)"  },
};
const GENERIC_TOPICS = ["Syllabus Current Affairs Development", "Policy Development Overview", "General Studies"];
const GENERIC_BOOKS  = ["Standard Reference Book", "standard reference"];
const HEURISTIC_STR  = ["[Heuristic Analysis]", "[AI Quota", "keyword matching", "AI quota exceeded"];

// ─── Helpers ────────────────────────────────────────────────────────────────────

const isGenericTopic = (t?: string) => !t || GENERIC_TOPICS.some(g => t.includes(g));
const isGenericBook  = (b?: string) => !b || GENERIC_BOOKS.some(g => b.toLowerCase().includes(g.toLowerCase()));
const isHeuristic    = (t?: string) => !!t && HEURISTIC_STR.some(h => t.toLowerCase().includes(h.toLowerCase()));

/** Convert old pipeline notes to the new UPSCStudyModule shape for backward compatibility. */
function adaptOldNotes(notes: any, title: string, summary: string): UPSCStudyModule | null {
  if (!notes) return null;
  const topic = notes.quick_revision_card?.topic;
  if (isGenericTopic(topic)) return null;

  const studySections: StudyNoteSection[] = [];

  // Try concept_builder → each concept becomes a study section
  if (Array.isArray(notes.concept_builder) && notes.concept_builder.length > 0) {
    for (const c of notes.concept_builder.slice(0, 5)) {
      const bullets: string[] = [c.definition, ...(c.features || []).slice(0, 4)].filter(Boolean);
      if (c.acts_and_powers) bullets.push(c.acts_and_powers);
      studySections.push({ section_title: c.term, icon: "🔑", bullets });
    }
  }

  // Complete topic explanation → one overview section
  if (notes.complete_topic_explanation && studySections.length < 2) {
    const lines = notes.complete_topic_explanation
      .split("\n").map((l: string) => l.trim()).filter((l: string) => l.length > 15).slice(0, 6);
    if (lines.length > 0) studySections.unshift({ section_title: "Topic Overview", icon: "📋", bullets: lines });
  }

  const keywords: KeywordEntry[] = (notes.concept_builder || []).map((c: any) => ({
    term: c.term,
    definition: c.definition || "",
    importance: c.acts_and_powers || "",
    example: (c.examples || []).join("; ") || "See static references for examples.",
    upsc_fact: c.upsc_tricks_or_traps || "",
    common_mistake: c.upsc_tricks_or_traps || "",
  }));

  const refs: StaticRef[] = (notes.static_integration || [])
    .filter((r: any) => !isGenericBook(r.book_name))
    .map((r: any) => ({ source: r.book_name, chapter: r.chapter_or_topic, relevance: r.connection_explanation }));

  return {
    topic,
    why_in_news: (!isHeuristic(notes.why_in_news) && notes.why_in_news) ? notes.why_in_news
      : (!isHeuristic(summary) && summary) ? summary : "",
    study_notes: studySections,
    keywords,
    static_references: refs,
    key_takeaway: notes.quick_revision_card?.one_line_essence || "",
  };
}

function getFallbackStudyModuleByTitle(title: string): UPSCStudyModule | null {
  const l = title.toLowerCase();
  if (l.includes("iip") || l.includes("industrial output") || l.includes("industrial production")) {
    return MOCK_DETAILS["iip-1"]?.study_module || null;
  }
  if (l.includes("wpi") || l.includes("ppi") || l.includes("producer price") || l.includes("wholesale price")) {
    return MOCK_DETAILS["wpi-ppi-1"]?.study_module || null;
  }
  if (l.includes("73rd") || l.includes("constitutional amendment") || l.includes("panchayati")) {
    return MOCK_DETAILS["pr-1"]?.study_module || null;
  }
  return null;
}

// ─── Shared Sub-components ──────────────────────────────────────────────────────

function GsBadge({ paper }: { paper: string }) {
  const c = GS_COLORS[paper] || GS_COLORS["GS-2"];
  return (
    <span style={{ fontSize: "0.7rem", fontWeight: 700, padding: "0.25rem 0.6rem", borderRadius: "4px",
      background: c.bg, color: c.color, border: `1px solid ${c.border}`, letterSpacing: "0.3px" }}>
      {paper}
    </span>
  );
}

// ─── Infographic Study Module ────────────────────────────────────────────────────

function StudyModuleView({ mod, article }: { mod: UPSCStudyModule; article: ArticleDetail }) {
  const [activeKw, setActiveKw] = useState<string | null>(null);
  const activeEntry = mod.keywords.find(k => k.term === activeKw);

  const isPending = mod.study_notes.length === 1 && mod.study_notes[0].section_title === "Topic Overview" && mod.study_notes[0].bullets.some(b => b.includes("pending"));

  return (
    <>
      {/* ── WHY IN NEWS ─────────────────────────────────────────────── */}
      <div className={styles.sectionBlock}>
        <div className={styles.sectionHeading}>
          <span className={styles.sectionEmoji}>⚡</span>
          <h2 className={styles.sectionTitle2}>Why Is This In News?</h2>
        </div>
        {mod.why_in_news && !isHeuristic(mod.why_in_news) ? (
          <p className={styles.sectionBody}>{mod.why_in_news}</p>
        ) : (
          <div className={styles.pendingInline}>
            🔄 AI analysis pending — re-process this article with a valid API key to get the full Why In News explanation.
          </div>
        )}
      </div>

      {/* ── STUDY NOTES GRID ────────────────────────────────────────── */}
      {!isPending && mod.study_notes.length > 0 && (
        <div className={styles.sectionBlock}>
          <div className={styles.sectionHeading}>
            <span className={styles.sectionEmoji}>📋</span>
            <h2 className={styles.sectionTitle2}>Complete Study Notes</h2>
          </div>
          <p style={{ fontSize: "0.82rem", color: "var(--text-muted)", marginBottom: "1.25rem" }}>
            Like a Vision IAS infographic — the complete topic, not just the article.
          </p>
          <div className={styles.studyNoteGrid}>
            {mod.study_notes.map((sec, i) => (
              <div key={i} className={styles.studyNoteCard}>
                <div className={styles.studyNoteCardHeader}>
                  <span className={styles.studyNoteCardIcon}>{sec.icon}</span>
                  <span className={styles.studyNoteCardTitle}>{sec.section_title}</span>
                </div>
                <div className={styles.studyNoteCardBody}>
                  <ul>
                    {sec.bullets.map((b, j) => <li key={j}>{b}</li>)}
                  </ul>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {isPending && (
        <div className={styles.pendingBlock}>
          <div style={{ fontSize: "2rem" }}>🔄</div>
          <div style={{ fontWeight: 800, fontSize: "1rem", color: "var(--text-primary)" }}>Full Study Module Pending</div>
          <p style={{ fontSize: "0.85rem", color: "var(--text-secondary)", maxWidth: "480px", margin: 0, lineHeight: 1.65, textAlign: "center" }}>
            This article was tagged offline without a live AI analysis. The complete study notes,
            keyword encyclopedia, and static references will appear here once re-processed with an active OpenAI API key.
          </p>
          <div className={styles.pendingCode}>
            💡 Re-run the ingestion pipeline with a valid API key to generate the full module.
          </div>
        </div>
      )}

      {/* ── KEYWORD ENCYCLOPEDIA ────────────────────────────────────── */}
      {mod.keywords.length > 0 && !isPending && (
        <div className={styles.sectionBlock}>
          <div className={styles.sectionHeading}>
            <span className={styles.sectionEmoji}>🔑</span>
            <h2 className={styles.sectionTitle2}>Keyword Encyclopedia</h2>
          </div>
          <p style={{ fontSize: "0.82rem", color: "var(--text-muted)", marginBottom: "1rem" }}>
            Click any keyword to expand its full explanation — like Wikipedia, but UPSC-focused.
          </p>

          {/* Chip row */}
          <div className={styles.keywordChipRow}>
            {mod.keywords.map((kw, i) => (
              <button key={i}
                className={`${styles.keywordChip} ${activeKw === kw.term ? styles.keywordChipActive : ""}`}
                onClick={() => setActiveKw(activeKw === kw.term ? null : kw.term)}>
                {kw.term}
                <span style={{ marginLeft: "0.35rem", opacity: 0.6, fontSize: "0.65rem" }}>
                  {activeKw === kw.term ? "▲" : "▼"}
                </span>
              </button>
            ))}
          </div>

          {/* Expanded keyword card */}
          {activeEntry && (
            <div className={styles.keywordCard}>
              <div className={styles.keywordCardTitle}>{activeEntry.term}</div>
              <div className={styles.keywordCardGrid}>
                <div className={styles.kwField}>
                  <span className={styles.kwLabel}>📖 Definition</span>
                  <span className={styles.kwValue}>{activeEntry.definition}</span>
                </div>
                <div className={styles.kwField}>
                  <span className={styles.kwLabel}>🎯 Why It Matters</span>
                  <span className={styles.kwValue}>{activeEntry.importance}</span>
                </div>
                <div className={styles.kwField}>
                  <span className={styles.kwLabel}>🇮🇳 Real Example</span>
                  <span className={styles.kwValue}>{activeEntry.example}</span>
                </div>
                <div className={styles.kwField}>
                  <span className={styles.kwLabel}>📌 UPSC Fact</span>
                  <span className={styles.kwValue}>{activeEntry.upsc_fact}</span>
                </div>
                {activeEntry.common_mistake && (
                  <div className={`${styles.kwField} ${styles.kwTrap}`} style={{ gridColumn: "1 / -1" }}>
                    <span className={styles.kwLabel}>⚠️ Common Mistake</span>
                    <span className={styles.kwValue}>{activeEntry.common_mistake}</span>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      )}

      {/* ── STATIC REFERENCES ───────────────────────────────────────── */}
      {mod.static_references.length > 0 && !isPending && (
        <div className={styles.sectionBlock}>
          <div className={styles.sectionHeading}>
            <span className={styles.sectionEmoji}>📚</span>
            <h2 className={styles.sectionTitle2}>Where to Read More</h2>
          </div>
          <p style={{ fontSize: "0.82rem", color: "var(--text-muted)", marginBottom: "1rem" }}>
            Connect this current affairs to your standard UPSC books.
          </p>
          <div className={styles.refList}>
            {mod.static_references.map((ref, i) => (
              <div key={i} className={styles.refCard}>
                <span className={styles.refBook}>📘 {ref.source}</span>
                <span className={styles.refChapter}>→ {ref.chapter}</span>
                <p className={styles.refExplanation}>{ref.relevance}</p>
                <div style={{ display: "flex", gap: "0.5rem", marginTop: "0.8rem", flexWrap: "wrap" }}>
                  <a href={`https://www.google.com/search?q=${encodeURIComponent(ref.source + ' ' + ref.chapter + ' upsc pdf')}`}
                     target="_blank"
                     rel="noopener noreferrer"
                     className={styles.refSearchBtn}>
                    🔍 Search Book / PDF
                  </a>
                  {ref.source.toLowerCase().includes("ncert") && (
                    <a href="https://ncert.nic.in/textbook.php"
                       target="_blank"
                       rel="noopener noreferrer"
                       className={`${styles.refSearchBtn} ${styles.refNcertBtn}`}>
                      📚 Official NCERT Portal
                    </a>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* ── KEY TAKEAWAY ────────────────────────────────────────────── */}
      {mod.key_takeaway && !isPending && (
        <div className={styles.takeawayBlock}>
          <span className={styles.takeawayIcon}>💡</span>
          <div>
            <span className={styles.takeawayLabel}>Key Takeaway</span>
            <p className={styles.takeawayText}>{mod.key_takeaway}</p>
          </div>
        </div>
      )}
    </>
  );
}

// ─── Pending Banner (no notes at all) ────────────────────────────────────────────

function PendingBanner({ title, gs_paper }: { title: string; gs_paper: string }) {
  return (
    <div className={styles.sectionBlock}>
      <div className={styles.pendingBlock}>
        <div style={{ fontSize: "2.5rem" }}>🔄</div>
        <div style={{ fontWeight: 800, fontSize: "1rem", color: "var(--text-primary)" }}>Full Analysis Pending</div>
        <p style={{ fontSize: "0.85rem", color: "var(--text-secondary)", maxWidth: "480px", margin: 0, lineHeight: 1.65, textAlign: "center" }}>
          "<strong style={{ color: "var(--accent-gold)" }}>{title}</strong>" is tagged as{" "}
          <strong>{gs_paper}</strong> but was classified offline.
          The complete study module will appear once re-processed with the AI pipeline.
        </p>
        <div className={styles.pendingCode}>
          💡 Re-run ingestion with a valid OpenAI API key to generate study notes, keywords, and references.
        </div>
      </div>
    </div>
  );
}

// ─── Mock Data ─────────────────────────────────────────────────────────────────

const MOCK_LIST = [
  { id: "wpi-ppi-1", title: "Govt. to Replace WPI with Producer Price Index (PPI)", gs_paper: "GS-3", relevance_score: 92, created_at: new Date().toISOString() },
  { id: "iip-1",     title: "Industrial output grows 5.1% in May under new IIP series with 2022-23 base", gs_paper: "GS-3", relevance_score: 88, created_at: new Date(Date.now() - 86400000).toISOString() },
  { id: "pr-1",      title: "Significance of the 73rd Constitutional Amendment Act", gs_paper: "GS-2", relevance_score: 90, created_at: new Date(Date.now() - 172800000).toISOString() },
];

const MOCK_DETAILS: Record<string, ArticleDetail> = {
  "wpi-ppi-1": {
    id: "wpi-ppi-1", title: "Govt. to Replace WPI with Producer Price Index (PPI)",
    summary: "", published_at: new Date().toISOString(), relevance_score: 92,
    gs_paper: "GS-3", created_at: new Date().toISOString(),
    original_url: "https://pib.gov.in/ppi-replaces-wpi",
    study_module: {
      topic: "Producer Price Index (PPI) vs Wholesale Price Index (WPI)",
      why_in_news: "The Government of India launched a new PPI series on June 15, 2026 to eventually replace WPI over a 5-year transition. The WPI base year was simultaneously revised from 2011-12 to 2022-23.",
      study_notes: [
        { icon: "📊", section_title: "What is WPI?", bullets: ["Wholesale Price Index — measures price changes at the wholesale level (producer-to-trader)", "Published by DPIIT, Ministry of Commerce & Industry", "Base Year: 2011-12 (revised to 2022-23 from June 2026)", "Covers ONLY goods — ignores India's services sector entirely", "697 items in three groups: Primary Articles, Fuel & Power, Manufactured Products"] },
        { icon: "⚠️", section_title: "Why WPI is Being Replaced", bullets: ["Ignores services sector (55%+ of India's GDP)", "Does not capture input costs and production chain pressures", "Global misalignment: 150+ countries use PPI; India was an outlier", "IMF and World Bank recommend PPI as the international standard", "Cannot track pass-through of inflation from producers to consumers"] },
        { icon: "🆕", section_title: "What is PPI?", bullets: ["Producer Price Index — measures price changes faced by PRODUCERS at different production stages", "Covers both goods AND services (unlike WPI)", "Three sub-indices: Output PPI, Trial Input PPI, Services PPI", "Aligns with IMF methodology used by USA, EU, China, UK", "Published by DPIIT (same ministry as WPI)"] },
        { icon: "🏭", section_title: "Types of PPI", bullets: ["Output PPI: Prices RECEIVED by producers for goods/services sold (e.g., steel price at factory gate)", "Trial Input PPI: Cost of raw materials and intermediate inputs (coal, iron ore, electricity)", "Services PPI: Price movements in 7 service sectors — Banking, Securities, Insurance, Pension Funds, Railways, Air Services, Telecom", "Future phases will add more service sectors as data becomes available"] },
        { icon: "📈", section_title: "Why PPI is Better", bullets: ["Comprehensive: Covers goods AND services in one unified index", "Captures Input & Output inflation simultaneously", "Tracks pass-through of producer price changes to consumer prices", "Helps RBI distinguish supply-side from demand-side inflation", "Better tool for government: industrial planning, subsidy targeting, contract indexation"] },
        { icon: "⏰", section_title: "Transition Plan", bullets: ["WPI continues for 5 years alongside PPI (from June 15, 2026)", "WPI base year revised to 2022-23 simultaneously", "Output PPI + Trial Input PPI + Services PPI all launched together", "Back Series Data provided: April 2023 to April 2026", "After 5 years: PPI fully replaces WPI"] },
        { icon: "👥", section_title: "Impact on Stakeholders", bullets: ["RBI: Better inflation forecasting, supply-side shock analysis", "Government: Industrial planning, subsidy targeting, contract indexation", "Businesses: Better pricing decisions, risk management, forecasting", "Investors: Better assessment of producer profitability", "Consumers: More accurate long-term policy response to inflation"] },
      ],
      keywords: [
        { term: "WPI", definition: "Wholesale Price Index — measures average price change of goods sold in bulk at wholesale level, between producers and traders.", importance: "India's traditional producer-level inflation measure, now being phased out in favor of PPI.", example: "If wholesale steel price rises 8%, the WPI for steel rises by the same proportion.", upsc_fact: "WPI covers 697 items: Primary Articles (22.62%), Fuel & Power (13.15%), Manufactured Products (64.23%). Published by DPIIT.", common_mistake: "Students write 'WPI is India's primary inflation measure' — RBI targets CPI, not WPI. WPI measures producer prices only." },
        { term: "PPI", definition: "Producer Price Index — measures average change in prices received by domestic producers for their output, covering both goods and services.", importance: "Global standard for producer-level inflation, adopted by 150+ countries. India's adoption aligns it with IMF methodology.", example: "When a steel manufacturer's selling price rises 5% but input costs (coal) rise 8%, PPI captures both — WPI only captured the selling price.", upsc_fact: "PPI has three sub-indices: Output PPI, Input PPI, and Services PPI. India's Services PPI covers 7 sectors in Phase 1.", common_mistake: "Students confuse PPI with CPI. PPI = producer level (factory gate). CPI = consumer level (shop). They often move in different directions." },
        { term: "DPIIT", definition: "Department for Promotion of Industry and Internal Trade — Union government body under Ministry of Commerce that publishes WPI and PPI.", importance: "UPSC Prelims frequently asks which ministry/department publishes which economic index. DPIIT ≠ MOSPI.", example: "DPIIT published India's first PPI series on June 15, 2026 alongside the revised WPI with new base year 2022-23.", upsc_fact: "DPIIT was previously called DIPP (renamed in 2019). It also manages FDI policy, Industrial Licensing, Startup India, and the Annual Survey of Industries.", common_mistake: "Students mix up DPIIT (publishes WPI/PPI) with MOSPI (publishes IIP, CPI, GDP). These are entirely separate departments under different ministries." },
        { term: "Services PPI", definition: "A sub-component of PPI that measures price changes in service sectors from the producer's perspective — first of its kind in India.", importance: "India's first attempt to measure service-sector inflation at the production stage. Critical since services = 55%+ of GDP.", example: "When bank lending rates rise, Services PPI for banking increases. When aviation fuel costs pass through to ticket prices, Air Services PPI rises.", upsc_fact: "Phase 1 covers 7 sectors: Banking, Securities Transactions, Insurance, Management of Pension Funds, Railways, Air (Passenger) Services, Telecom.", common_mistake: "Services PPI ≠ Services CPI. PPI measures prices FROM the service provider (bank, airline, telecom). CPI measures prices PAID BY consumers." },
      ],
      static_references: [
        { source: "Ramesh Singh — Indian Economy", chapter: "Chapter 14: Inflation — Definitions, Measurement, and Control", relevance: "Best coverage of WPI, CPI methodology and their differences — conceptual foundation for understanding the WPI→PPI transition." },
        { source: "Economic Survey 2025-26", chapter: "Prices and Inflation Chapter", relevance: "Contains government's rationale for PPI adoption, current WPI trends, and international comparison data." },
        { source: "NCERT Class 12 — Macroeconomics", chapter: "Chapter 5: Government Budget and the Economy", relevance: "Explains price indices in the context of macroeconomic stabilisation and RBI monetary policy framework." },
      ],
      key_takeaway: "PPI replaces WPI because it captures both goods AND services (WPI ignores services which are 55%+ of India's GDP), tracks input costs at production stage, aligns with IMF standards — with a 5-year parallel transition starting June 15, 2026.",
    },
  },
  "iip-1": {
    id: "iip-1", title: "Industrial output grows 5.1% in May under new IIP series with 2022-23 base",
    summary: "", published_at: new Date(Date.now() - 86400000).toISOString(), relevance_score: 88,
    gs_paper: "GS-3", created_at: new Date(Date.now() - 86400000).toISOString(),
    original_url: "https://pib.gov.in/iip-may-2026",
    study_module: {
      topic: "Index of Industrial Production (IIP)",
      why_in_news: "India's industrial output grew 5.1% in May 2026 under the new IIP series using 2022-23 as its base year — the first major reading under the revised series that replaces the outdated 2011-12 base.",
      study_notes: [
        { icon: "📊", section_title: "What is IIP?", bullets: ["Index of Industrial Production — measures monthly changes in volume of industrial output", "Published by MOSPI (Ministry of Statistics & Programme Implementation)", "Released with ~6 weeks lag after the reference month", "Base Year: 2011-12 (revised to 2022-23 from June 2026)", "Covers three sectors: Mining, Manufacturing, and Electricity"] },
        { icon: "🏭", section_title: "Components & Weightage", bullets: ["Manufacturing: 77.63% — highest weight, 405 item groups", "Mining: 14.37% — coal, crude oil, natural gas, metal ores", "Electricity: 7.99% — thermal, hydro, nuclear, renewable", "Total: 407 item groups across all three sectors"] },
        { icon: "⚙️", section_title: "Eight Core Industries", bullets: ["Coal, Crude Oil, Natural Gas, Refinery Products, Fertilisers, Steel, Cement, Electricity", "Combined weight in IIP: 40.27% — nearly half of total industrial output", "Published one week BEFORE IIP — used as a leading indicator", "Published by Office of Economic Adviser, Ministry of Commerce & Industry (NOT by MOSPI)"] },
        { icon: "🔢", section_title: "How IIP is Calculated", bullets: ["Uses Laspeyres Index formula — fixed base year quantities as weights", "Weighted aggregation of production indices across all 407 item groups", "Quick Estimate released first; revised estimate released with next month's data", "Seasonal adjustment applied to remove festival/harvest cycle effects"] },
        { icon: "📈", section_title: "Why IIP Matters", bullets: ["Primary monthly indicator of India's industrial health", "Used by RBI for monetary policy decisions (repo rate changes)", "Input for GDP advance estimates by MOSPI", "Tracked by investors for sectoral investment allocation", "Helps government evaluate industrial policy effectiveness"] },
        { icon: "⚠️", section_title: "Problems with IIP", bullets: ["Data Lag: Published 6 weeks after reference month — too slow for real-time policy", "Frequent Revisions: Quick estimates often revised significantly", "Coverage Gap: Excludes small-scale, informal, and unorganised sector", "Ignores Services: Manufacturing-heavy index misses India's service-dominated economy", "Outdated base year (2011-12) — now corrected to 2022-23"] },
        { icon: "🆕", section_title: "New IIP Series 2022-23", bullets: ["New base year: 2022-23 (replaces 2011-12, announced June 2026)", "Better reflects post-COVID structural shifts in Indian industry", "More items added: EVs, solar panels, medical devices", "Launched simultaneously with PPI and revised WPI series", "Old and new series run in parallel during transition period"] },
      ],
      keywords: [
        { term: "IIP", definition: "Index of Industrial Production — a composite indicator measuring monthly short-term changes in the volume of production across India's industrial sectors.", importance: "India's primary monthly industrial health report card. Directly used by RBI for monetary policy and MOSPI for GDP estimates.", example: "A 5% IIP growth in May 2026 means India's factories produced 5% more goods in May than the base year's May production.", upsc_fact: "Manufacturing has 77.63% weight. Mining 14.37%. Electricity 7.99%. Base year is now 2022-23. Published by MOSPI with 6-week lag.", common_mistake: "Students say 'CSO publishes IIP' — CSO was merged into NSO under MOSPI in 2019. The correct answer is MOSPI." },
        { term: "MOSPI", definition: "Ministry of Statistics and Programme Implementation — the Union Ministry that coordinates India's national statistical system.", importance: "Publishes IIP, GDP estimates, CPI (jointly with MoLEM), National Sample Survey. A very frequent UPSC Prelims target.", example: "MOSPI released the first IIP reading under the new 2022-23 base year showing 5.1% growth in May 2026.", upsc_fact: "MOSPI was formed in 2019 by merging CSO (Central Statistical Organisation) and NSSO (National Sample Survey Organisation) into the National Statistical Office (NSO).", common_mistake: "Students confuse MOSPI (IIP, GDP, CPI) with DPIIT (WPI, PPI). These are separate ministries with distinct statistical functions." },
        { term: "Eight Core Industries", definition: "A composite index of 8 infrastructure industries — Coal, Crude Oil, Natural Gas, Refinery Products, Fertilisers, Steel, Cement, Electricity.", importance: "Released one week before IIP as a leading indicator of industrial production. Frequently tested in Prelims.", example: "A drop in the Eight Core Industries index in April predicts a weaker IIP reading when it is released in June.", upsc_fact: "Weight in IIP: 40.27%. Published by Office of Economic Adviser under Ministry of Commerce & Industry — NOT MOSPI.", common_mistake: "Students think 8 Core Industries is published by MOSPI. It is published by Ministry of Commerce & Industry (Office of Economic Adviser)." },
        { term: "Laspeyres Index", definition: "A price/quantity index that uses base period quantities as fixed weights, making comparison straightforward over time.", importance: "The methodology underlying IIP, WPI, and most Indian economic indices. UPSC sometimes tests index methodology.", example: "IIP uses 2022-23 production quantities as fixed weights. Steel's 2022-23 production weight is applied to measure its contribution in every subsequent month.", upsc_fact: "Laspeyres index (base period weights) vs Paasche index (current period weights) vs Fisher's index (geometric mean of both). UPSC tests this distinction.", common_mistake: "Students confuse Laspeyres (base period = 'L for Last') with Paasche (current period). Remember: 'L' for Laspeyres = Last year's weights." },
        { term: "Base Year", definition: "The reference year assigned an index value of 100, against which all subsequent production or price changes are measured.", importance: "Outdated base years give distorted readings — a sector that was booming in the base year will show artificially slow growth today.", example: "IIP base year shifted: 2004-05 → 2011-12 (in 2017) → 2022-23 (in 2026). Each revision better reflects the current production structure.", upsc_fact: "India's major index base years: IIP = 2022-23, WPI = 2022-23, CPI = 2012, GDP = 2011-12. UPSC frequently tests which is which.", common_mistake: "Students assume all economic indices share the same base year. CPI base is 2012; GDP base is 2011-12; IIP and WPI are now both 2022-23." },
      ],
      static_references: [
        { source: "Ramesh Singh — Indian Economy", chapter: "Chapter 15: Index Numbers, IIP, and Price Indices", relevance: "Best coverage of IIP methodology, component weightages, base year concept, and comparison with WPI and CPI." },
        { source: "Economic Survey (current year)", chapter: "Industry and Infrastructure Chapter", relevance: "Provides actual IIP data, sectoral growth trends, government commentary — essential for Mains answer value addition." },
        { source: "NCERT Class 12 — Macroeconomics", chapter: "Chapter 2: National Income Accounting", relevance: "Explains how industrial production data feeds into GDP calculation — the conceptual foundation for why IIP matters." },
      ],
      key_takeaway: "IIP is India's primary monthly industrial health indicator published by MOSPI, with Manufacturing holding 77.63% weight — and the Eight Core Industries (40.27% weight), published by Ministry of Commerce, serve as its one-week-ahead leading indicator.",
    },
  },
  "pr-1": {
    id: "pr-1", title: "Significance of the 73rd Constitutional Amendment Act",
    summary: "", published_at: new Date(Date.now() - 172800000).toISOString(), relevance_score: 90,
    gs_paper: "GS-2", created_at: new Date(Date.now() - 172800000).toISOString(),
    original_url: "https://indianexpress.com/opinion/73rd-amendment",
    study_module: {
      topic: "Panchayati Raj and the 73rd Constitutional Amendment Act",
      why_in_news: "A new government report highlights that over 60% of gram panchayats still lack independent funds or staff — 30+ years after the 73rd Amendment. This reignites the debate on whether India's constitutional promise of local democracy is working in practice.",
      study_notes: [
        { icon: "📜", section_title: "The 73rd Amendment (1992)", bullets: ["Added Part IX (Articles 243–243O) to the Constitution", "Added the 11th Schedule with 29 subjects for Panchayati Raj", "Gave constitutional status to Panchayati Raj Institutions (PRIs)", "Made 5-yearly elections mandatory (supervised by State Election Commission)", "Mandated 33% reservation for women and proportional reservation for SC/ST"] },
        { icon: "🏛️", section_title: "Three-Tier Structure", bullets: ["Village level: Gram Panchayat", "Block/Taluk level: Panchayat Samiti / Mandal Parishad", "District level: Zilla Parishad", "Not all states have all three tiers — depends on population", "2-tier structure allowed for states with population below 20 lakh"] },
        { icon: "🔑", section_title: "The 3Fs — Core of Decentralisation", bullets: ["Functions: 29 subjects in 11th Schedule that SHOULD be given to panchayats", "Funds: Financial resources — states must transfer untied funds", "Functionaries: Government staff posted under panchayat control", "Problem: States have transferred fewer than half of these in most cases", "3Fs devolution = the single biggest unresolved issue in PRI reform"] },
        { icon: "🏘️", section_title: "Key Institutions", bullets: ["Gram Sabha: ALL registered voters of a village — the primary democratic unit", "State Election Commission: Conducts panchayat elections (Article 243-K)", "State Finance Commission: Recommends fund-sharing formula (Article 243-I, appointed by Governor)", "District Planning Committee: Coordinates rural-urban planning (Article 243-ZD)"] },
        { icon: "📈", section_title: "Achievements of PRIs", bullets: ["Regular elections now institutionalised in almost all states", "Women's representation: over 46% nationally (exceeds the mandatory 33%)", "SC/ST representation guaranteed and enforced", "Panchayats are frontline implementation agencies for MGNREGS, PM Awas, Swachh Bharat", "Kerala and Rajasthan show what genuine devolution can achieve"] },
        { icon: "⚠️", section_title: "Problems with Panchayati Raj", bullets: ["3Fs not devolved: States reluctant to share power (fear loss of political patronage)", "Sarpanch Pati problem: Husbands control women representatives (proxy representation)", "State Finance Commission recommendations often ignored or delayed", "Low administrative capacity — most panchayat heads are untrained", "Financial dependence on state/central grants; no own tax base in most panchayats"] },
        { icon: "🔄", section_title: "Way Forward", bullets: ["2nd ARC (6th Report) recommended guaranteed 3Fs devolution with timelines", "Direct fund transfers to panchayat accounts bypassing state interference", "Mandatory State Finance Commission deadlines (currently ignored)", "Capacity building for elected members, especially women", "Gram Sabha activation — mandatory scorecard-based accountability"] },
      ],
      keywords: [
        { term: "3Fs — Functions, Funds, Functionaries", definition: "The three essential transfers needed for genuine decentralisation: what panchayats can do, money they receive, and staff they control.", importance: "The 73rd Amendment mandated 3Fs, but states have fulfilled less than 50% — making 3Fs the central issue in PRI reform debates.", example: "A genuinely devolved panchayat controls the local school (Function), has its own budget (Fund), and the schoolteacher reports to it (Functionary).", upsc_fact: "11th Schedule lists 29 subjects. Devolution is NOT mandatory — the Constitution states that legislatures 'may' devolve them.", common_mistake: "Students think 11th Schedule transfer is constitutionally mandatory. It is NOT — the word used is 'may' (permissive), not 'shall'." },
        { term: "Gram Sabha", definition: "A body of ALL registered voters of a village — the primary democratic unit at the village level.", importance: "Gram Sabha is constitutionally the most powerful assembly at the village level — it approves local plans and holds the panchayat accountable.", example: "In Kerala, Gram Sabhas meet regularly to review and select MGNREGS projects.", upsc_fact: "Article 243-A defines Gram Sabha. Its actual powers are determined by state legislatures.", common_mistake: "Students confuse the Gram Sabha (all registered voters) with the Gram Panchayat (only elected ward members)." },
        { term: "State Finance Commission (SFC)", definition: "A constitutional body appointed by the Governor every 5 years to review the financial position of local bodies and recommend devolution principles.", importance: "Essential for financial autonomy of PRIs — ensuring local bodies get a fair share of the state tax pool.", example: "Kerala's SFC recommended 25% of the state's tax revenue go directly to panchayats, which was fully implemented.", upsc_fact: "Mandated under Article 243-I. Appointed by the GOVERNOR (not the Chief Minister).", common_mistake: "Thinking SFC is appointed by the Chief Minister. It is appointed by the Governor, just as the National Finance Commission is by the President." },
        { term: "Sarpanch Pati", definition: "A social phenomenon where male relatives (husbands/fathers) exercise actual administrative power on behalf of elected women representatives.", importance: "Highlights the gap between formal numerical representation (reservations) and substantive empowerment.", example: "A woman Sarpanch signs official files but her husband runs all council meetings and makes all decisions.", upsc_fact: "Often cited in GS-4 Ethics cases as an institutional failure of decentralized governance.", common_mistake: "Thinking of Sarpanch Pati purely as a social issue — it is also an administrative and ethical failure of local governance." },
      ],
      static_references: [
        { source: "M. Laxmikanth — Indian Polity", chapter: "Chapter 22: Panchayati Raj (73rd Amendment)", relevance: "Complete reference for Part IX, 11th Schedule, and the distinction between compulsory and voluntary provisions." },
        { source: "2nd Administrative Reforms Commission — 6th Report", chapter: "Local Governance", relevance: "Key resource for 'Way Forward' recommendations on capacity building, SFC reforms, and devolution." },
        { source: "NCERT Class 11 — Indian Constitution at Work", chapter: "Chapter 8: Local Governments", relevance: "Establishes the foundational logic of local self-government and the historical path to the 73rd and 74th amendments." },
      ],
      key_takeaway: "The 73rd Amendment constitutionalised rural local governance via Part IX, but the 3Fs (Functions, Funds, Functionaries) remain undevolved in most states 30+ years later — making the gap between constitutional promise and ground reality the central UPSC debate on Panchayati Raj.",
    },
  },
};

// ─── Main Component ─────────────────────────────────────────────────────────────

function SyllabusReaderContent() {
  const [activeTab, setActiveTab]   = useState("GS-3");
  const [articles, setArticles]     = useState<any[]>([]);
  const [selected, setSelected]     = useState<ArticleDetail | null>(null);
  const [isLoading, setIsLoading]   = useState(true);
  const [isLoadingD, setIsLoadingD] = useState(false);
  const [dateFrom, setDateFrom]     = useState("");
  const [dateTo, setDateTo]         = useState("");
  const backendUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
  const searchParams = useSearchParams();
  const articleIdParam = searchParams.get("id");

  const [isSyncing, setIsSyncing] = useState(false);
  const [syncStatus, setSyncStatus] = useState("");

  const loadArticles = async (tabToUse = activeTab) => {
    setIsLoading(true);
    try {
      const res = await fetch(`${backendUrl}/api/articles`);
      if (!res.ok) throw new Error("fetch failed");
      const data: any[] = await res.json();
      const filtered = data.filter(a => a.relevance_score >= 40);
      setArticles(filtered);
      const forTab = filtered.filter(a => a.gs_paper === tabToUse);
      if (articleIdParam) {
        const match = filtered.find(a => a.id === articleIdParam);
        if (match) { setActiveTab(match.gs_paper); loadDetail(match.id, false); return; }
      }
      if (forTab.length > 0) loadDetail(forTab[0].id, false); else setSelected(null);
    } catch {
      // Offline fallback
      const mockForTab = MOCK_LIST.filter(a => a.gs_paper === tabToUse);
      setArticles(MOCK_LIST);
      if (mockForTab.length > 0) setSelected(MOCK_DETAILS[mockForTab[0].id] || null);
      else setSelected(null);
    } finally { setIsLoading(false); }
  };

  useEffect(() => {
    loadArticles(activeTab);
  }, [activeTab]);

  const triggerIngestSync = async () => {
    setIsSyncing(true);
    setSyncStatus("🔄 Ingestion pipeline started in background. Refreshing articles...");
    try {
      const res = await fetch(`${backendUrl}/api/ingest`, { method: "POST" });
      if (res.ok) {
        setSyncStatus("✅ Successfully synchronized latest news!");
        setTimeout(async () => {
          setSyncStatus("");
          await loadArticles(activeTab);
        }, 3000);
      } else {
        setSyncStatus("❌ Ingestion backend returned an error.");
        setTimeout(() => setSyncStatus(""), 3000);
      }
    } catch (err) {
      setSyncStatus("❌ Ingestion backend is offline.");
      setTimeout(() => setSyncStatus(""), 3000);
    } finally {
      setIsSyncing(false);
    }
  };  // ── Fetch individual article ───────────────────────────────────────────────

  const loadDetail = async (id: string, fromMock = false) => {
    setIsLoadingD(true);
    if (fromMock || MOCK_DETAILS[id]) {
      setSelected(MOCK_DETAILS[id] || null); setIsLoadingD(false); return;
    }
    try {
      const res = await fetch(`${backendUrl}/api/articles/${id}`);
      if (!res.ok) throw new Error();
      setSelected(await res.json());
    } catch {
      setSelected(MOCK_DETAILS[id] || null);
    } finally { setIsLoadingD(false); }
  };

  // ── Tab switch ─────────────────────────────────────────────────────────────

  const switchTab = (tab: string) => {
    setActiveTab(tab); setDateFrom(""); setDateTo("");
  };

  // ── Filter ─────────────────────────────────────────────────────────────────

  const tabArts = articles.filter(a => a.gs_paper === activeTab);
  const displayed = tabArts.filter(a => {
    // Parse to local midnight
    const artDate = new Date(a.created_at);
    const artYear = artDate.getFullYear();
    const artMonth = artDate.getMonth();
    const artDay = artDate.getDate();
    const artMidnight = new Date(artYear, artMonth, artDay, 0, 0, 0, 0);

    if (dateFrom) {
      const fromParts = dateFrom.split("-");
      const fromMidnight = new Date(
        parseInt(fromParts[0]),
        parseInt(fromParts[1]) - 1,
        parseInt(fromParts[2]),
        0, 0, 0, 0
      );
      if (artMidnight < fromMidnight) return false;
    }

    if (dateTo) {
      const toParts = dateTo.split("-");
      const toMidnight = new Date(
        parseInt(toParts[0]),
        parseInt(toParts[1]) - 1,
        parseInt(toParts[2]),
        0, 0, 0, 0
      );
      if (artMidnight > toMidnight) return false;
    }

    return true;
  });
  const isFiltered = dateFrom !== "" || dateTo !== "";

  // ── Resolve study module for selected article ──────────────────────────────

  const getResolvedStudyModule = (): UPSCStudyModule | null => {
    if (!selected) return null;
    if (selected.study_module) return selected.study_module;
    const fallback = getFallbackStudyModuleByTitle(selected.title);
    if (fallback) return fallback;
    if (selected.notes) return adaptOldNotes(selected.notes, selected.title, selected.summary);
    return null;
  };

  const studyMod = getResolvedStudyModule();

  const topicTitle = studyMod?.topic || selected?.title || "";

  // ─── Render ────────────────────────────────────────────────────────────────

  return (
    <div className="fade-in">
      {/* GS Tabs */}
      <div className={styles.tabContainer} style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <div style={{ display: "flex", gap: "0.5rem" }}>
          {["GS-1", "GS-2", "GS-3", "GS-4", "ESSAY"].map(tab => (
            <button key={tab}
              className={`${styles.tabBtn} ${activeTab === tab ? styles.activeTabBtn : ""}`}
              onClick={() => switchTab(tab)}>{tab}</button>
          ))}
        </div>
        <button 
          onClick={triggerIngestSync}
          disabled={isSyncing}
          style={{
            background: "rgba(229,193,88,0.1)",
            color: "var(--accent-gold)",
            border: "1px solid rgba(229,193,88,0.25)",
            padding: "0.45rem 1rem",
            borderRadius: "6px",
            fontSize: "0.8rem",
            fontWeight: 700,
            cursor: "pointer",
            display: "flex",
            alignItems: "center",
            gap: "0.4rem",
            transition: "all 0.2s ease"
          }}
        >
          <span>🔄</span> {isSyncing ? "Syncing..." : "Sync News"}
        </button>
      </div>

      {syncStatus && (
        <div style={{
          background: "rgba(229, 193, 88, 0.08)",
          border: "1px solid rgba(229, 193, 88, 0.2)",
          color: "var(--accent-gold)",
          padding: "0.75rem 1.25rem",
          borderRadius: "6px",
          marginBottom: "1rem",
          fontSize: "0.83rem",
          fontWeight: 500
        }}>
          {syncStatus}
        </div>
      )}

      <div className={styles.splitView}>

        {/* ── Left Panel ─────────────────────────────────────────────── */}
        <div className={styles.listCol}>

          {/* Date Filter */}
          <div className={styles.dateFilterBar}>
            <div className={styles.dateFilterLabel}><span>📅</span> Filter by Date</div>
            <div className={styles.dateFilterInputs}>
              <div className={styles.dateInputGroup}>
                <label className={styles.dateLabel}>From</label>
                <input type="date" className={styles.dateInput} value={dateFrom} onChange={e => setDateFrom(e.target.value)} />
              </div>
              <div className={styles.dateInputGroup}>
                <label className={styles.dateLabel}>To</label>
                <input type="date" className={styles.dateInput} value={dateTo} onChange={e => setDateTo(e.target.value)} />
              </div>
            </div>
            {isFiltered && (
              <button className={styles.clearDateBtn} onClick={() => { setDateFrom(""); setDateTo(""); }}>✕ Clear</button>
            )}
          </div>

          <div className={styles.articleCountBar}>
            {isFiltered
              ? <span>Showing <strong>{displayed.length}</strong> of <strong>{tabArts.length}</strong></span>
              : <span><strong>{tabArts.length}</strong> article{tabArts.length !== 1 ? "s" : ""} in {activeTab}</span>}
          </div>

          {isLoading ? (
            <div style={{ display: "flex", justifyContent: "center", padding: "4rem" }}><div className="spinner" /></div>
          ) : displayed.length === 0 ? (
            <div className="glass-panel" style={{ padding: "2.5rem", textAlign: "center", color: "var(--text-muted)", fontSize: "0.9rem" }}>
              {isFiltered ? "No articles match the selected date range." : `No ${activeTab} articles found.`}
            </div>
          ) : displayed.map(art => (
            <div key={art.id}
              className={`${styles.articleCard} glass-panel ${selected?.id === art.id ? styles.activeTabBtn : ""}`}
              onClick={() => loadDetail(art.id)}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <span className={styles.scoreLabel}>Score: {art.relevance_score}/100</span>
                <span style={{ fontSize: "0.73rem", color: "var(--text-muted)" }}>
                  📅 {new Date(art.created_at).toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" })}
                </span>
              </div>
              <h3 style={{ fontSize: "0.93rem", fontWeight: 700, color: "var(--text-primary)", lineHeight: 1.4, margin: 0 }}>
                {art.title}
              </h3>
            </div>
          ))}
        </div>

        {/* ── Right Panel ────────────────────────────────────────────── */}
        <div className="glass-panel" style={{ minHeight: "600px", padding: 0, overflow: "hidden" }}>
          {isLoadingD ? (
            <div style={{ display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center", height: "600px", gap: "1rem" }}>
              <div className="spinner" />
              <span style={{ color: "var(--text-muted)", fontSize: "0.85rem" }}>Building your study module...</span>
            </div>
          ) : !selected ? (
            <div style={{ display: "flex", justifyContent: "center", alignItems: "center", height: "600px", color: "var(--text-muted)", padding: "3rem", textAlign: "center" }}>
              Select an article from the left panel to begin studying.
            </div>
          ) : (
            <div className={styles.detailCol}>

              {/* ── Topic Card ──────────────────────────────────────── */}
              <div className={styles.topicCard}>
                <div className={styles.topicCardTop}>
                  <div>
                    <div className={styles.topicLabel}>📌 UPSC Learning Topic</div>
                    <h1 className={styles.topicTitle}>{topicTitle}</h1>
                    <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", marginTop: "0.75rem" }}>
                      <GsBadge paper={selected.gs_paper} />
                    </div>
                  </div>
                  {selected.original_url && (
                    <a href={selected.original_url} target="_blank" rel="noopener noreferrer" className={styles.sourceLink}>
                      🔗 Source
                    </a>
                  )}
                </div>
                <p className={styles.topicSubject}>
                  📅 {new Date(selected.created_at).toLocaleDateString("en-IN", { day: "numeric", month: "long", year: "numeric" })}
                  {selected.title !== topicTitle && <> &nbsp;·&nbsp; <span style={{ opacity: 0.65 }}>From: {selected.title}</span></>}
                </p>
              </div>

              {/* ── Study Module or Pending ──────────────────────────── */}
              {studyMod ? (
                <StudyModuleView mod={studyMod} article={selected} />
              ) : (
                <PendingBanner title={selected.title} gs_paper={selected.gs_paper} />
              )}

            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default function SyllabusReader() {
  return (
    <Suspense fallback={
      <div style={{ display: "flex", justifyContent: "center", alignItems: "center", minHeight: "80vh", color: "var(--text-muted)" }}>
        <div className="spinner" style={{ marginRight: "1rem" }} />
        Loading Study Module...
      </div>
    }>
      <SyllabusReaderContent />
    </Suspense>
  );
}
