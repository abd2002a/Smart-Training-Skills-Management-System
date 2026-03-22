from datetime import datetime
from typing import Optional, List, TYPE_CHECKING
from sqlmodel import SQLModel, Field, Relationship

if TYPE_CHECKING:
    from app.models.training import TrainingSkill


class Skill(SQLModel, table=True):
    __tablename__ = "skills"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(unique=True, index=True)
    description: Optional[str] = None
    category: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    # training_skills relationship removed to avoid circular imports


class SkillCreate(SQLModel):
    name: str
    description: Optional[str] = None
    category: Optional[str] = None


class SkillRead(SQLModel):
    id: int
    name: str
    description: Optional[str]
    category: Optional[str]
    created_at: datetime


class SkillUpdate(SQLModel):
    name: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
