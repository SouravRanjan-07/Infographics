import type { Metadata } from "next";
import { Inter } from "next/font/google";
import Link from "next/link";
import "./globals.css";
import styles from "./page.module.css";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-sans",
});

export const metadata: Metadata = {
  title: "UPSC Infographics",
  description: "An Infographic-Powered Personal Current Affairs Intelligence System for UPSC CSE preparation.",
};

// Client-side active class handler is not needed if we check pathname inside page subcomponents,
// but for layout.tsx, since it's a Server Component, we can keep links static and plain, 
// and let the respective page endpoints style themselves, or render a simple navbar.

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={`${inter.variable}`}>
      <body className={inter.className}>
        <div className={styles.container}>
          {/* Persistent Sidebar Navigation */}
          <aside className={styles.sidebar}>
            <div className={styles.logoSection}>
              <h1 className={styles.logoTitle}>Infographics</h1>
              <span className={styles.logoSubtitle}>UPSC Workspace</span>
            </div>
            
            <nav className={styles.navSection}>
              <Link href="/" className={styles.navLink}>
                <span>📊</span> Dashboard
              </Link>
              <Link href="/syllabus" className={styles.navLink}>
                <span>📖</span> Syllabus Reader
              </Link>
              <Link href="/revision" className={styles.navLink}>
                <span>🎴</span> Revision Deck
              </Link>
              <Link href="/practice" className={styles.navLink}>
                <span>📝</span> Practice Center
              </Link>
            </nav>
            
            <div className={styles.sidebarFooter}>
              <div className={styles.statusIndicator}>
                <span className={styles.statusDot}></span>
                <span>System Online</span>
              </div>
            </div>
          </aside>

          {/* Main Content Area */}
          <main className={styles.mainContent}>
            {children}
          </main>
        </div>
      </body>
    </html>
  );
}
