from datetime import datetime, date
from typing import Optional, List, TYPE_CHECKING
from sqlmodel import SQLModel, Field, Relationship

if TYPE_CHECKING:
    from app.models.employee import Employee


class TrainingSkill(SQLModel, table=True):
    __tablename__ = "training_skills"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    training_id: int = Field(foreign_key="trainings.id", index=True)
    skill_id: int = Field(foreign_key="skills.id", index=True)
    skill_level_gain: int = Field(default=5, ge=1, le=5)
    
    training: Optional["Training"] = Relationship()
    skill: Optional["Skill"] = Relationship()


class Training(SQLModel, table=True):
    __tablename__ = "trainings"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str = Field(index=True)
    description: Optional[str] = None
    instructor: Optional[str] = None
    max_participants: int = Field(default=20)
    start_date: date
    end_date: date
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    training_skills: List["TrainingSkill"] = Relationship(back_populates="training")
    # training_requests: List["TrainingRequest"] = Relationship(back_populates="training")


class TrainingRequest(SQLModel, table=True):
    __tablename__ = "training_requests"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    employee_id: int = Field(foreign_key="employees.id", index=True)
    training_id: int = Field(foreign_key="trainings.id", index=True)
    status: str = Field(default="requested")  # requested, eligible, not_eligible, approved, rejected, in_progress, finished
    ai_eligibility_reason: Optional[str] = None
    ai_recommendation_score: Optional[float] = None
    admin_notes: Optional[str] = None
    requested_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    # employee: Optional["Employee"] = Relationship(back_populates="training_requests")
    # training: Optional["Training"] = Relationship(back_populates="training_requests")


# Create/Read schemas
class TrainingSkillAssignment(SQLModel):
    skill_name: str
    skill_level_gain: int = Field(default=5, ge=1, le=5)
    skill_description: Optional[str] = None
    skill_category: Optional[str] = None


class TrainingCreate(SQLModel):
    title: str
    description: Optional[str] = None
    instructor: Optional[str] = None
    max_participants: int = 20
    start_date: date
    end_date: date
    skills: List[TrainingSkillAssignment] = []


class TrainingRead(SQLModel):
    id: int
    title: str
    description: Optional[str]
    instructor: Optional[str]
    max_participants: int
    start_date: date
    end_date: date
    is_active: bool
    created_at: datetime


class TrainingReadWithSkills(TrainingRead):
    training_skills: List["TrainingSkillRead"] = []
    skills_info: List[dict] = []  # For displaying skill names without full relationship


class TrainingSkillCreate(SQLModel):
    skill_id: int
    skill_level_gain: int = Field(default=5, ge=1, le=5)


class TrainingSkillRead(SQLModel):
    id: int
    skill_id: int
    skill_level_gain: int
    skill_name: Optional[str] = None  # Will be populated by the service


class TrainingUpdate(SQLModel):
    title: Optional[str] = None
    description: Optional[str] = None
    instructor: Optional[str] = None
    max_participants: Optional[int] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    is_active: Optional[bool] = None


class TrainingRequestCreate(SQLModel):
    training_id: int


class TrainingRequestRead(SQLModel):
    id: int
    employee_id: int
    training_id: int
    status: str
    ai_eligibility_reason: Optional[str]
    ai_recommendation_score: Optional[float]
    admin_notes: Optional[str]
    requested_at: datetime
    updated_at: datetime


class TrainingRequestReadWithDetails(TrainingRequestRead):
    employee: Optional["EmployeeReadWithDetails"] = None
    training: Optional["TrainingReadWithSkills"] = None


class TrainingRequestUpdate(SQLModel):
    status: Optional[str] = None
    admin_notes: Optional[str] = None


# Import at the end to avoid circular imports
from app.models.employee import EmployeeReadWithDetails
# TrainingSkillRead.model_rebuild()
# TrainingReadWithSkills.model_rebuild()
# TrainingRequestReadWithDetails.model_rebuild()