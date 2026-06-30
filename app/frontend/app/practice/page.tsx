"use client";

import { useState, useEffect } from "react";
import styles from "../page.module.css";

interface PracticeQuestion {
  id: string;
  article_id: string;
  article_title: string;
  type: string;
  question_text: string;
  options: string[] | null;
  correct_option: string | null;
  explanation: string;
  difficulty: string;
}

export default function PracticeCenter() {
  const [activeSubTab, setActiveSubTab] = useState("PRELIMS");
  const [questions, setQuestions] = useState<PracticeQuestion[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [selectedAnswers, setSelectedAnswers] = useState<Record<string, string>>({});
  const [userMainsAnswers, setUserMainsAnswers] = useState<Record<string, string>>({});

  const backendUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

  // Fetch all questions
  useEffect(() => {
    const fetchQuestions = async () => {
      setIsLoading(true);
      try {
        const res = await fetch(`${backendUrl}/api/questions`);
        if (res.ok) {
          const data = await res.json();
          setQuestions(data);
        }
      } catch (err) {
        console.warn("FastAPI server offline. Loading mock practice bank.", err);
        // Fallback mock questions
        setQuestions([
          {
            id: "pq-1",
            article_id: "proc-1",
            article_title: "Significance of the 73rd Constitutional Amendment Act",
            type: "PRELIMS",
            question_text: "Which of the following committees recommended the establishment of a three-tier Panchayati Raj system in India?",
            options: ["Balwant Rai Mehta Committee", "Ashok Mehta Committee", "G V K Rao Committee", "L M Singhvi Committee"],
            correct_option: "A",
            explanation: "The Balwant Rai Mehta Committee, appointed in 1957, recommended the establishment of a three-tier Panchayati Raj system consisting of Gram Panchayat, Panchayat Samiti, and Zilla Parishad.",
            difficulty: "EASY"
          },
          {
            id: "pq-2",
            article_id: "proc-1",
            article_title: "Significance of the 73rd Constitutional Amendment Act",
            type: "MAINS",
            question_text: "Critically examine the issues that continue to impact the effective devolution of functional powers to Panchayati Raj Institutions (PRIs) in India.",
            options: null,
            correct_option: null,
            explanation: `
**Model Answer Outline**:

1. **Introduction**: Briefly explain the 73rd Constitutional Amendment (1992) and its objective to decentralize governance via Part IX.

2. **Core Issues Impacting Devolution**:
   - *Financial autonomy deficit*: Dependency on state grants; lack of taxation power.
   - *Staffing and infrastructure issues*: Inadequate trained staff in Gram Panchayats.
   - *Panchayat Pati system*: Social challenges bypassing structural empowerment.

3. **Way Forward**: Enhance digital audit networks, state finance transparency, and capacity-building programs.
            `,
            difficulty: "HARD"
          },
          {
            id: "pq-3",
            article_id: "proc-2",
            article_title: "In an uncertain world, India’s diplomacy is a shield",
            type: "PRELIMS",
            question_text: "Which Article of the Indian Constitution, under Directive Principles of State Policy, directs the state to promote international peace and security?",
            options: ["Article 49", "Article 50", "Article 51", "Article 52"],
            correct_option: "C",
            explanation: "Article 51 of the Constitution directs the state to promote international peace and security, maintain just relations between nations, and foster respect for international law.",
            difficulty: "EASY"
          }
        ]);
      } finally {
        setIsLoading(false);
      }
    };
    fetchQuestions();
  }, []);

  const handleSelectOption = (qId: string, opt: string) => {
    setSelectedAnswers(prev => ({ ...prev, [qId]: opt }));
  };

  const filteredQuestions = questions.filter(q => q.type === activeSubTab);

  return (
    <div className="fade-in">
      <div style={{ textAlign: "center", marginBottom: "3rem" }}>
        <h1 style={{ fontSize: "2rem", fontWeight: 800 }}>UPSC Practice Center</h1>
        <p style={{ color: "var(--text-secondary)", marginTop: "0.25rem" }}>
          AI-generated UPSC Prelims MCQs and Mains analytical questions.
        </p>
      </div>

      {/* Toggle Tabs */}
      <div className={styles.tabContainer} style={{ justifyContent: "center" }}>
        <button
          className={`${styles.tabBtn} ${activeSubTab === "PRELIMS" ? styles.activeTabBtn : ""}`}
          onClick={() => setActiveSubTab("PRELIMS")}
        >
          📝 Prelims Bank (MCQs)
        </button>
        <button
          className={`${styles.tabBtn} ${activeSubTab === "MAINS" ? styles.activeTabBtn : ""}`}
          onClick={() => setActiveSubTab("MAINS")}
        >
          ✒️ Mains Bank (Descriptive)
        </button>
      </div>

      {isLoading ? (
        <div style={{ display: "flex", justifyContent: "center", padding: "6rem" }}>
          <div className="spinner"></div>
        </div>
      ) : filteredQuestions.length === 0 ? (
        <div className="glass-panel" style={{ padding: "4rem", textAlign: "center", maxWidth: "600px", margin: "0 auto" }}>
          <p style={{ color: "var(--text-muted)", fontSize: "1rem" }}>
            No practice questions cataloged under this section yet.
          </p>
        </div>
      ) : (
        <div style={{ maxWidth: "800px", margin: "0 auto", display: "flex", flexDirection: "column", gap: "2.5rem" }}>
          {filteredQuestions.map((q, idx) => (
            <div key={q.id} className="glass-panel" style={{ padding: "2.5rem", display: "flex", flexDirection: "column", gap: "1.25rem" }}>
              {/* Question Context header */}
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", borderBottom: "1px solid var(--card-border)", paddingBottom: "1rem" }}>
                <span className={styles.scoreLabel} style={{ fontSize: "0.75rem", textTransform: "uppercase" }}>
                  Topic: {q.article_title}
                </span>
                <span className={styles.badge} style={{ background: "rgba(255,255,255,0.05)" }}>
                  Difficulty: {q.difficulty}
                </span>
              </div>

              {/* MCQ Question Mode */}
              {q.type === "PRELIMS" ? (
                <>
                  <p className={styles.questionText}>
                    <strong>Q{idx + 1}.</strong> {q.question_text}
                  </p>

                  {q.options && (
                    <div className={styles.optionsGrid}>
                      {q.options.map((opt, i) => {
                        const letter = ["A", "B", "C", "D"][i];
                        const isSelected = selectedAnswers[q.id] === letter;
                        const isCorrect = q.correct_option === letter;
                        const hasAnswered = selectedAnswers[q.id] !== undefined;

                        let btnClass = styles.optionBtn;
                        if (isSelected) btnClass += ` ${styles.selectedOption}`;
                        if (hasAnswered && isCorrect) btnClass += ` ${styles.correctOption}`;
                        if (hasAnswered && isSelected && !isCorrect) btnClass += ` ${styles.wrongOption}`;

                        return (
                          <button
                            key={i}
                            className={btnClass}
                            onClick={() => !hasAnswered && handleSelectOption(q.id, letter)}
                            disabled={hasAnswered}
                          >
                            <strong>{letter}.</strong> {opt}
                          </button>
                        );
                      })}
                    </div>
                  )}

                  {selectedAnswers[q.id] !== undefined && (
                    <div className={`${styles.explanationBox} fade-in`} style={{
                      background: "rgba(255,255,255,0.01)",
                      borderLeft: "3px solid var(--accent-gold)",
                      padding: "1.25rem 1.5rem",
                      borderRadius: "0 var(--border-radius-sm) var(--border-radius-sm) 0",
                      marginTop: "1rem"
                    }}>
                      <span style={{ fontWeight: 700, color: "var(--accent-gold)", display: "block", marginBottom: "0.5rem" }}>
                        Explanation (Correct Answer: {q.correct_option})
                      </span>
                      <p style={{ color: "var(--text-secondary)", fontSize: "0.9rem", lineHeight: 1.6 }}>
                        {q.explanation}
                      </p>
                    </div>
                  )}
                </>
              ) : (
                /* Mains Descriptive Question Mode */
                <>
                  <p className={styles.questionText}>
                    <strong>Q{idx + 1}.</strong> {q.question_text}
                  </p>

                  <div style={{ display: "flex", flexDirection: "column", gap: "1rem", marginTop: "1rem" }}>
                    <span style={{ fontSize: "0.8rem", color: "var(--text-muted)", fontWeight: 600 }}>
                      Write your thoughts / key points below before checking the answer:
                    </span>
                    <textarea
                      placeholder="Type your structure or outline here..."
                      style={{
                        width: "100%",
                        height: "150px",
                        background: "rgba(13, 20, 35, 0.4)",
                        border: "1px solid var(--card-border)",
                        borderRadius: "var(--border-radius-sm)",
                        padding: "1rem",
                        color: "var(--text-primary)",
                        fontFamily: "inherit",
                        fontSize: "0.9rem",
                        resize: "vertical"
                      }}
                      value={userMainsAnswers[q.id] || ""}
                      onChange={e => setUserMainsAnswers({ ...userMainsAnswers, [q.id]: e.target.value })}
                    />

                    <details style={{
                      cursor: "pointer",
                      border: "1px solid var(--card-border)",
                      borderRadius: "var(--border-radius-sm)",
                      padding: "1rem",
                      background: "rgba(255,255,255,0.01)"
                    }}>
                      <summary style={{ fontWeight: 700, color: "var(--accent-gold)" }}>
                        Reveal AI Model Answer Key
                      </summary>
                      <div style={{
                        marginTop: "1.5rem",
                        whiteSpace: "pre-wrap",
                        color: "var(--text-secondary)",
                        fontSize: "0.9rem",
                        lineHeight: 1.7,
                        borderTop: "1px solid var(--card-border)",
                        paddingTop: "1rem"
                      }}>
                        {q.explanation}
                      </div>
                    </details>
                  </div>
                </>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
