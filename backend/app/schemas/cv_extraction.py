"""Pydantic schemas for HR CV Data Extraction API."""
from typing import List, Optional
from pydantic import BaseModel, Field


class ContactInfo(BaseModel):
    email: Optional[str] = None
    phone: Optional[str] = None


class CVExtractionResult(BaseModel):
    """Structured CV extraction output for database integration."""
    full_name: Optional[str] = None
    contact: ContactInfo = Field(default_factory=ContactInfo)
    hard_skills: List[str] = Field(default_factory=list)
    soft_skills: List[str] = Field(default_factory=list)
    tools_and_tech: List[str] = Field(default_factory=list)
    total_years_experience: Optional[int] = None


class CVExtractRequest(BaseModel):
    cv_text: str = Field(..., min_length=1, description="Raw CV text to analyze")
