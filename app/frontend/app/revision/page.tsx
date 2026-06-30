"use client";

import { useState, useEffect } from "react";
import styles from "../page.module.css";

interface Flashcard {
  id: string;
  article_id: string;
  article_title: string;
  front: string;
  back: string;
}

export default function RevisionDeck() {
  const [cards, setCards] = useState<Flashcard[]>([]);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [isFlipped, setIsFlipped] = useState(false);
  const [isLoading, setIsLoading] = useState(true);

  const backendUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

  // Fetch all flashcards
  useEffect(() => {
    const fetchCards = async () => {
      setIsLoading(true);
      try {
        const res = await fetch(`${backendUrl}/api/flashcards`);
        if (res.ok) {
          const data = await res.json();
          setCards(data);
        }
      } catch (err) {
        console.warn("FastAPI server offline. Loading mock flashcards database.", err);
        // Fallback mock flashcards
        setCards([
          {
            id: "mc-1",
            article_id: "proc-1",
            article_title: "Significance of the 73rd Constitutional Amendment Act",
            front: "In which year was the Indian Statistical Institute (ISI) founded, and by whom?",
            back: "1931, by Professor Prasanta Chandra Mahalanobis."
          },
          {
            id: "mc-2",
            article_id: "proc-1",
            article_title: "Significance of the 73rd Constitutional Amendment Act",
            front: "Under which Act of Parliament was ISI declared an 'Institution of National Importance'?",
            back: "Indian Statistical Institute Act, 1959."
          },
          {
            id: "mc-3",
            article_id: "proc-1",
            article_title: "Significance of the 73rd Constitutional Amendment Act",
            front: "Which Article of the Indian Constitution outlines the composition of Panchayats?",
            back: "Article 243C"
          },
          {
            id: "mc-4",
            article_id: "proc-1",
            article_title: "Significance of the 73rd Constitutional Amendment Act",
            front: "Name the evacuation operation launched by India to rescue citizens from Ukraine in 2022.",
            back: "Operation Ganga."
          }
        ]);
      } finally {
        setIsLoading(false);
      }
    };
    fetchCards();
  }, []);

  const handleFlip = () => {
    setIsFlipped(!isFlipped);
  };

  const handleNext = () => {
    setIsFlipped(false);
    setTimeout(() => {
      setCurrentIndex((currentIndex + 1) % cards.length);
    }, 150);
  };

  const handlePrev = () => {
    setIsFlipped(false);
    setTimeout(() => {
      setCurrentIndex((currentIndex - 1 + cards.length) % cards.length);
    }, 150);
  };

  return (
    <div className="fade-in">
      <div style={{ textAlign: "center", marginBottom: "3rem" }}>
        <h1 style={{ fontSize: "2rem", fontWeight: 800 }}>Revision Deck</h1>
        <p style={{ color: "var(--text-secondary)", marginTop: "0.25rem" }}>
          Active recall flashcards generated from your UPSC current affairs base.
        </p>
      </div>

      {isLoading ? (
        <div style={{ display: "flex", justifyContent: "center", padding: "8rem" }}>
          <div className="spinner"></div>
        </div>
      ) : cards.length === 0 ? (
        <div className="glass-panel" style={{ padding: "4rem", textAlign: "center", maxWidth: "600px", margin: "0 auto" }}>
          <p style={{ color: "var(--text-muted)", fontSize: "1rem" }}>
            No flashcards cataloged yet. Process some UPSC-relevant news articles first.
          </p>
        </div>
      ) : (
        <div className={styles.deckWrapper}>
          {/* Card Context Tag */}
          <div style={{ textAlign: "center", maxWidth: "100%" }}>
            <span style={{ fontSize: "0.75rem", fontWeight: 700, color: "var(--accent-gold)", textTransform: "uppercase", letterSpacing: "1px" }}>
              Source Context:
            </span>
            <h3 style={{ fontSize: "1rem", color: "var(--text-secondary)", fontWeight: 500, marginTop: "0.25rem", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }}>
              {cards[currentIndex].article_title}
            </h3>
          </div>

          {/* Flipped Card panel container */}
          <div className={styles.cardContainer} onClick={handleFlip}>
            <div className={`${styles.cardInner} ${isFlipped ? styles.cardFlipped : ""}`}>
              {/* Front side */}
              <div className={`${styles.cardFace} ${styles.cardFront}`}>
                <span className={styles.cardHint} style={{ marginBottom: "2rem" }}>Question / Prompt</span>
                <p className={styles.cardText}>{cards[currentIndex].front}</p>
                <span className={styles.cardHint} style={{ marginTop: "auto", fontSize: "0.7rem", border: "1px dashed var(--card-border)", padding: "0.3rem 0.6rem", borderRadius: "4px" }}>
                  Click card to reveal answer
                </span>
              </div>

              {/* Back side */}
              <div className={`${styles.cardFace} ${styles.cardBack}`}>
                <span className={styles.cardHint} style={{ marginBottom: "2rem", color: "var(--accent-gold)" }}>Model Key Answer</span>
                <p className={styles.cardText}>{cards[currentIndex].back}</p>
                <span className={styles.cardHint} style={{ marginTop: "auto", fontSize: "0.7rem", color: "var(--accent-gold)" }}>
                  Click card to flip back
                </span>
              </div>
            </div>
          </div>

          {/* Navigation Controls */}
          <div className={styles.controlsRow}>
            <button className={styles.btnSecondary} onClick={handlePrev}>
              ◀ Prev Card
            </button>
            <span style={{ fontSize: "0.9rem", color: "var(--text-muted)", fontWeight: 600 }}>
              {currentIndex + 1} of {cards.length}
            </span>
            <button className={styles.btnSecondary} onClick={handleNext}>
              Next Card ▶
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
