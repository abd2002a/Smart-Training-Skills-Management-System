"""HR Data Extraction API: parse CV text into structured JSON."""
from fastapi import APIRouter, Depends
from app.core.security import get_current_admin
from app.models.user import User
from app.schemas.cv_extraction import CVExtractRequest, CVExtractionResult
from app.services.ai_service import AIService

router = APIRouter(prefix="/api/cv", tags=["CV Extraction"])


@router.post("/extract", response_model=CVExtractionResult)
async def extract_cv_data(
    body: CVExtractRequest,
    current_user: User = Depends(get_current_admin),
):
    """
    Parse CV text and return structured JSON: full_name, contact (email, phone),
    hard_skills, soft_skills, tools_and_tech, total_years_experience.
    Uses AI (Ollama); missing fields are null; skills keep original language.
    """
    ai_service = AIService()
    result = await ai_service.extract_cv_structured(body.cv_text)
    return CVExtractionResult(**result)
