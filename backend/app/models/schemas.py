from datetime import datetime

from pydantic import BaseModel, Field


# --- Games ---

class GameBase(BaseModel):
    name: str
    slug: str
    source_url: str | None = None


class GameOut(GameBase):
    id: int
    created_at: datetime
    versions: list["GameVersionOut"] = []

    model_config = {"from_attributes": True}


class GameVersionOut(BaseModel):
    id: int
    version_label: str
    edition_year: int | None = None
    language: str
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Query ---

class QueryRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    session_token: str | None = None
    version_id: int | None = None
    game_id: int | None = None


class SourceCitation(BaseModel):
    page: int | None = None
    section: str | None = None
    excerpt: str


class QueryResponse(BaseModel):
    answer: str
    confidence_level: int = Field(..., ge=1, le=3, description="1=Direct, 2=Inference, 3=Ambiguity")
    confidence_label: str
    citations: list[SourceCitation] = []
    session_token: str
    logic_chain: str | None = None
    house_rule_suggestion: str | None = None


# --- OCR ---

class OCRRequest(BaseModel):
    session_token: str | None = None
    version_id: int | None = None
    game_id: int | None = None


class OCRResponse(BaseModel):
    extracted_text: str
    query_response: QueryResponse


# --- Session ---

class SessionInfo(BaseModel):
    session_token: str
    game_id: int | None
    version_id: int | None
    recent_questions: list[str] = []

    model_config = {"from_attributes": True}
