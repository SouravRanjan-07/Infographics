from datetime import datetime
from enum import Enum
from typing import List, Dict, Optional, Any
from pydantic import BaseModel, Field, HttpUrl, UUID4

class GSPaperEnum(str, Enum):
    GS1 = "GS-1"
    GS2 = "GS-2"
    GS3 = "GS-3"
    GS4 = "GS-4"
    ESSAY = "ESSAY"
    NONE = "NONE"

class QuestionTypeEnum(str, Enum):
    PRELIMS = "PRELIMS"
    MAINS = "MAINS"

class DifficultyEnum(str, Enum):
    EASY = "EASY"
    MEDIUM = "MEDIUM"
    HARD = "HARD"

class RevisionTypeEnum(str, Enum):
    DAILY = "DAILY"
    WEEKLY = "WEEKLY"
    MONTHLY = "MONTHLY"
    SUBJECT_WISE = "SUBJECT_WISE"

# --- Raw Article Schemas ---
class RawArticleBase(BaseModel):
    title: str = Field(..., description="Title of the scraped article")
    url: str = Field(..., description="URL source of the article")
    source: str = Field(..., description="Name of the news source or RSS feed")
    raw_content: str = Field(..., description="Raw HTML or uncleaned text content")

class RawArticleCreate(RawArticleBase):
    pass

class RawArticle(RawArticleBase):
    id: UUID4
    scraped_at: datetime

    class Config:
        from_attributes = True

# --- Processed Article Schemas ---
class SyllabusMapping(BaseModel):
    subject: str = Field(..., description="E.g., Polity, Economy, Geography")
    topic: str = Field(..., description="E.g., Parliament, Inflation, Monsoons")

class KeyEntities(BaseModel):
    schemes: List[str] = Field(default_factory=list, description="Government schemes mentioned")
    bills: List[str] = Field(default_factory=list, description="Bills/Acts/Amendments mentioned")
    organizations: List[str] = Field(default_factory=list, description="Organizations mentioned (e.g. WHO, NITI Aayog)")
    constitutional_provisions: List[str] = Field(default_factory=list, description="Articles/Parts of Constitution")

class ProcessedArticleBase(BaseModel):
    title: str
    cleaned_content: str
    summary: Optional[str] = None
    published_at: Optional[datetime] = None
    relevance_score: int = Field(..., ge=0, le=100, description="UPSC relevance rating")
    relevance_explanation: Optional[str] = None
    gs_paper: GSPaperEnum = GSPaperEnum.NONE
    syllabus_mappings: List[SyllabusMapping] = Field(default_factory=list)
    key_entities: KeyEntities = Field(default_factory=KeyEntities)

class ProcessedArticleCreate(ProcessedArticleBase):
    raw_article_id: Optional[UUID4] = None

class ProcessedArticle(ProcessedArticleBase):
    id: UUID4
    raw_article_id: Optional[UUID4] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# --- Study Notes Schemas ---
class StaticLinkage(BaseModel):
    resource: str = Field(..., description="E.g., Laxmikanth, Ramesh Singh, NCERT")
    chapter: str = Field(..., description="Chapter title or number")

class ArticleNotesBase(BaseModel):
    notes_content: str = Field(..., description="Detailed markdown study notes")
    static_linkages: List[StaticLinkage] = Field(default_factory=list)

class ArticleNotesCreate(ArticleNotesBase):
    article_id: UUID4

class ArticleNotes(ArticleNotesBase):
    id: UUID4
    article_id: UUID4
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# --- Flashcard Schemas ---
class FlashcardBase(BaseModel):
    front: str = Field(..., description="Question or Prompt")
    back: str = Field(..., description="Answer or details")

class FlashcardCreate(FlashcardBase):
    article_id: UUID4

class Flashcard(FlashcardBase):
    id: UUID4
    article_id: UUID4
    created_at: datetime

    class Config:
        from_attributes = True

# --- Practice Question Schemas ---
class PracticeQuestionBase(BaseModel):
    type: QuestionTypeEnum
    question_text: str
    options: Optional[List[str]] = Field(default=None, description="Only for PRELIMS MCQs")
    correct_option: Optional[str] = Field(default=None, description="Only for PRELIMS MCQs (e.g. A, B, C, D)")
    explanation: str = Field(..., description="Explanation or model answer details")
    difficulty: DifficultyEnum = DifficultyEnum.MEDIUM

class PracticeQuestionCreate(PracticeQuestionBase):
    article_id: UUID4

class PracticeQuestion(PracticeQuestionBase):
    id: UUID4
    article_id: UUID4
    created_at: datetime

    class Config:
        from_attributes = True

# --- Revision Resource Schemas ---
class RevisionResourceBase(BaseModel):
    title: str
    type: RevisionTypeEnum
    content: str = Field(..., description="Compiled digest summary")
    article_ids: List[UUID4] = Field(..., description="List of processed article IDs included")

class RevisionResourceCreate(RevisionResourceBase):
    pass

class RevisionResource(RevisionResourceBase):
    id: UUID4
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
