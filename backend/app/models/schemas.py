"""
Pydantic Models for Request/Response Schemas
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum


class LanguageEnum(str, Enum):
    """Supported languages."""
    TELUGU = "te"
    ENGLISH = "en"


class VerificationLabel(str, Enum):
    """NLI verification labels."""
    ENTAILMENT = "entailment"
    CONTRADICTION = "contradiction"
    NEUTRAL = "neutral"


# ============== Request Models ==============

class QueryRequest(BaseModel):
    """Request model for querying the system."""
    question: str = Field(..., min_length=3, description="User's question")
    language: LanguageEnum = Field(default=LanguageEnum.TELUGU, description="Response language")
    
    class Config:
        json_schema_extra = {
            "example": {
                "question": "రైతు భరోసా పథకం కింద ఎంత మొత్తం అందిస్తారు?",
                "language": "te"
            }
        }


class DocumentUploadRequest(BaseModel):
    """Request model for uploading documents."""
    scheme_name: str = Field(..., description="Name of the government scheme")
    scheme_id: str = Field(..., description="Unique scheme identifier")
    language: LanguageEnum = Field(default=LanguageEnum.TELUGU)


# ============== Response Models ==============

class SourceDocument(BaseModel):
    """A source document used for generating the answer."""
    id: str
    text: str
    scheme_name: Optional[str] = None
    clause_id: Optional[str] = None
    confidence: float = Field(ge=0, le=1)


class ClaimVerification(BaseModel):
    """Verification result for a single claim."""
    claim: str
    verified: bool
    label: VerificationLabel
    confidence: float = Field(ge=0, le=1)


class VerificationResult(BaseModel):
    """Overall verification result for an answer."""
    overall_score: float = Field(ge=0, le=100, description="Verification score 0-100%")
    is_safe: bool = Field(description="Whether the answer passed verification")
    claims: List[ClaimVerification]
    summary: str


class QueryResponse(BaseModel):
    """Response model for query results."""
    query: str
    answer: str
    language: LanguageEnum
    sources: List[SourceDocument]
    verification: VerificationResult
    response_time_ms: float
    
    class Config:
        json_schema_extra = {
            "example": {
                "query": "రైతు భరోసా పథకం కింద ఎంత మొత్తం అందిస్తారు?",
                "answer": "రైతు భరోసా పథకం కింద సంవత్సరానికి ₹13,500 మూడు విడతలుగా అందిస్తారు [Source 1].",
                "language": "te",
                "sources": [
                    {
                        "id": "rb-2024-01",
                        "text": "రైతు భరోసా పథకం...",
                        "scheme_name": "Rythu Bharosa",
                        "confidence": 0.92
                    }
                ],
                "verification": {
                    "overall_score": 95.0,
                    "is_safe": True,
                    "claims": [],
                    "summary": "3/3 claims verified"
                },
                "response_time_ms": 1250.5
            }
        }


class SchemeInfo(BaseModel):
    """Government scheme information."""
    id: str
    name_en: str
    name_te: str
    summary_en: str
    summary_te: str
    eligibility: Optional[str] = None
    benefits: Optional[str] = None
    documents_required: List[str] = []
    official_url: Optional[str] = None


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    version: str
    services: dict
