import os
import sys
import json
from typing import List, Optional
from pydantic import BaseModel, Field
from openai import OpenAI
from dotenv import load_dotenv

# Reconfigure stdout to use UTF-8 on Windows to prevent encoding errors
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# Adjust sys.path to find root app modules
root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from app.backend.models.schemas import GSPaperEnum, SyllabusMapping, KeyEntities

# Define the structured output Pydantic model for OpenAI
class UPSCRelevanceAnalysis(BaseModel):
    relevance_score: int = Field(..., ge=0, le=100, description="UPSC relevance rating from 0 (completely irrelevant) to 100 (mandatory read).")
    relevance_explanation: str = Field(..., description="Detailed explanation of why the article is relevant (e.g., links to static topics) or irrelevant.")
    gs_paper: GSPaperEnum = Field(..., description="General Studies Paper mapping. Use NONE if score < 70 or not related to syllabus.")
    syllabus_mappings: List[SyllabusMapping] = Field(
        default_factory=list, 
        description="List of specific syllabus topics. Leave empty if article is irrelevant."
    )
    key_entities: KeyEntities = Field(
        default_factory=KeyEntities, 
        description="Extracted key government schemes, bills/acts, organizations, and constitutional provisions."
    )
    summary: str = Field(..., description="A clear, objective, 3-4 sentence study summary of the news.")

class RelevancePipeline:
    def __init__(self):
        load_dotenv(os.path.join(root_dir, ".env"))
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key or "your-openai-api-key" in api_key:
            print("Warning: Valid OPENAI_API_KEY not found in environment. Using mock key or offline fallback.")
            
        self.client = OpenAI(api_key=api_key)
        self.model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    def analyze_article(self, title: str, content: str) -> UPSCRelevanceAnalysis:
        """
        Sends the article title and content to OpenAI to analyze relevance,
        classify it, and parse structured details.
        """
        system_prompt = (
            "You are an expert UPSC Civil Services Examination instructor and syllabus designer. "
            "Your task is to analyze current affairs articles and assess their relevance to the UPSC syllabus. "
            "Be strict in grading relevance. Score range: "
            "- 90-100: Critical news (landmark Supreme Court judgments, major policy shifts, national budgets, bills, key international treaties).\n"
            "- 70-80: Relevant news (government schemes, socio-economic reports, environment developments, bilateral relations, science discoveries).\n"
            "- 50-60: Marginal news (minor policy adjustments, regional developments with national significance).\n"
            "- <50: Irrelevant (crimes, celebrity gossip, stock market daily updates, state-specific local politics, business deals, sports scores).\n\n"
            "Assess syllabus mappings according to these categories:\n"
            "- GS-1: History, Art & Culture, Indian Society, World & Physical Geography.\n"
            "- GS-2: Constitution, Polity, Governance, Social Justice, International Relations.\n"
            "- GS-3: Economy, Agriculture, Science & Technology, Environment & Disaster, Internal Security.\n"
            "- GS-4: Ethics, Integrity, Aptitude, Administrative Values.\n"
            "- ESSAY: Broader philosophical or socio-economic issues.\n\n"
            "Return the output as a JSON structure adhering strictly to the schema provided."
        )

        user_content = f"Title: {title}\n\nContent:\n{content}"

        try:
            # Use OpenAI Structured Outputs (beta.chat.completions.parse)
            completion = self.client.beta.chat.completions.parse(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_content}
                ],
                response_format=UPSCRelevanceAnalysis,
                timeout=30
            )
            return completion.choices[0].message.parsed
        except Exception as e:
            # Check if there is an auth issue or connection failure
            print(f"OpenAI API call failed: {e}. Falling back to a heuristic mock generator for testing.")
            return self._generate_fallback_analysis(title, content)

    def _generate_fallback_analysis(self, title: str, content: str) -> UPSCRelevanceAnalysis:
        """Generates a robust keyword-based analysis when OpenAI is offline or quota exceeded."""
        title_lower = title.lower()
        content_combined = (title + " " + content).lower()
        
        score = 50
        gs = GSPaperEnum.NONE
        explanation = "Keyword-based heuristic evaluation (AI offline)."
        mappings = []
        schemes = []
        bills = []
        orgs = []
        const_provisions = []
        
        # GS-2: Polity, Constitution, Governance, IR
        gs2_keywords = [
            "amendment", "constitution", "parliament", "lok sabha", "rajya sabha",
            "supreme court", "high court", "judiciary", "governor", "president",
            "panchayat", "municipality", "election commission", "article 370",
            "federalism", "centre-state", "bilateral", "diplomacy", "foreign policy",
            "united nations", "g20", "brics", "quad", "treaty", "agreement",
            "minister", "cabinet", "governance", "welfare scheme", "rti", "cag",
            "social justice", "reservation", "obc", "sc/st", "minority",
            "india-", "-india", "geopolitical", "mea", "ministry of external"
        ]
        # GS-3: Economy, Environment, Science, Security
        gs3_keywords = [
            "gdp", "inflation", "rbi", "fiscal", "budget", "economy", "economic",
            "export", "import", "trade", "manufacturing", "agriculture", "crop",
            "farmer", "msp", "food security", "poverty", "employment", "jobs",
            "climate", "carbon", "emission", "renewable", "solar", "environment",
            "forest", "biodiversity", "species", "pollution", "disaster",
            "nuclear", "isro", "space", "satellite", "ai", "artificial intelligence",
            "semiconductor", "defence", "security", "naxal", "cyber", "border",
            "startup", "msme", "infrastructure", "fdi", "bank", "sebi", "niti aayog",
            "statistical", "data", "digital", "5g", "upi", "fintech"
        ]
        # GS-1: History, Culture, Geography, Society
        gs1_keywords = [
            "history", "heritage", "culture", "art", "civilization", "ancient",
            "mughal", "colonial", "independence", "freedom fighter", "geography",
            "river", "mountain", "monsoon", "tribe", "indigenous", "society",
            "women", "gender", "census", "demographic", "urbanization", "migration"
        ]
        # GS-4: Ethics
        gs4_keywords = [
            "ethics", "corruption", "integrity", "whistleblower", "transparency",
            "accountability", "moral", "value", "civil servant", "bureaucracy"
        ]
        # Essay
        essay_keywords = [
            "debate", "philosophy", "freedom", "democracy", "future of india",
            "development", "vision", "inequality", "justice"
        ]
        
        gs2_hits = sum(1 for kw in gs2_keywords if kw in content_combined)
        gs3_hits = sum(1 for kw in gs3_keywords if kw in content_combined)
        gs1_hits = sum(1 for kw in gs1_keywords if kw in content_combined)
        gs4_hits = sum(1 for kw in gs4_keywords if kw in content_combined)
        essay_hits = sum(1 for kw in essay_keywords if kw in content_combined)
        
        max_hits = max(gs1_hits, gs2_hits, gs3_hits, gs4_hits, essay_hits)
        
        if max_hits >= 3:
            if gs2_hits == max_hits:
                score = 75
                gs = GSPaperEnum.GS2
                explanation = f"Heuristic: Strong GS-2 relevance detected ({gs2_hits} keyword matches in polity/IR domain)."
                mappings.append(SyllabusMapping(subject="Polity & Governance", topic="Current Affairs"))
            elif gs3_hits == max_hits:
                score = 75
                gs = GSPaperEnum.GS3
                explanation = f"Heuristic: Strong GS-3 relevance detected ({gs3_hits} keyword matches in economy/S&T domain)."
                mappings.append(SyllabusMapping(subject="Economy & Science", topic="Current Affairs"))
            elif gs1_hits == max_hits:
                score = 72
                gs = GSPaperEnum.GS1
                explanation = f"Heuristic: GS-1 relevance detected ({gs1_hits} keyword matches in history/culture domain)."
                mappings.append(SyllabusMapping(subject="History & Culture", topic="Current Affairs"))
            elif gs4_hits == max_hits:
                score = 70
                gs = GSPaperEnum.GS4
                explanation = f"Heuristic: GS-4 relevance detected ({gs4_hits} keyword matches in ethics domain)."
                mappings.append(SyllabusMapping(subject="Ethics", topic="Current Affairs"))
            elif essay_hits == max_hits:
                score = 70
                gs = GSPaperEnum.ESSAY
                explanation = f"Heuristic: Essay relevance detected ({essay_hits} philosophical keyword matches)."
                mappings.append(SyllabusMapping(subject="Essay", topic="Current Affairs"))
        elif max_hits >= 1:
            score = 55
            explanation = "Heuristic: Partial UPSC keyword match — marginal relevance."
        else:
            score = 35
            explanation = "Heuristic: No clear UPSC syllabus keywords detected."
        
        return UPSCRelevanceAnalysis(
            relevance_score=score,
            relevance_explanation=explanation,
            gs_paper=gs,
            syllabus_mappings=mappings,
            key_entities=KeyEntities(
                schemes=schemes,
                bills=bills,
                organizations=orgs,
                constitutional_provisions=const_provisions
            ),
            summary=f"[Heuristic Analysis] {title}. This article was classified offline using keyword matching as AI quota was exceeded. Re-sync after restoring your OpenAI API key for full AI-powered notes."
        )

if __name__ == "__main__":
    print("=== Testing Relevance Pipeline ===")
    pipeline = RelevancePipeline()
    res = pipeline.analyze_article(
        "Significance of the 73rd Constitutional Amendment Act",
        "The 73rd Amendment of 1992 added Part IX and Article 243 to empower local bodies."
    )
    print("Analyzed Output:")
    print(res.model_dump_json(indent=2))
