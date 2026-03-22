from datetime import datetime
from typing import Optional, List, TYPE_CHECKING, Dict, Any
from sqlmodel import SQLModel, Field, Relationship
from sqlalchemy import JSON

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.job import Job
    # TrainingRequest import moved to avoid circular import


# =====================
# Association Tables
# =====================

class EmployeeSkill(SQLModel, table=True):
    __tablename__ = "employee_skills"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    employee_id: int = Field(foreign_key="employees.id", index=True)
    skill_name: str = Field(index=True)
    proficiency_level: int = Field(default=1, ge=1, le=5)  # 1-5 scale
    
    # Relationship
    employee: Optional["Employee"] = Relationship(back_populates="skills")

# =====================
# Employee Model
# =====================

class Employee(SQLModel, table=True):
    __tablename__ = "employees"

    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id", unique=True, index=True)
    job_id: Optional[int] = Field(default=None, foreign_key="jobs.id", index=True)

    employee_code: str = Field(unique=True, index=True)
    department: Optional[str] = None
    cv_path: Optional[str] = None

    hire_date: datetime = Field(default_factory=datetime.utcnow)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    user: Optional["User"] = Relationship(back_populates="employee")
    job: Optional["Job"] = Relationship(back_populates="employees")
    skills: List["EmployeeSkill"] = Relationship(back_populates="employee", cascade_delete=True)

    # Temporarily disabled due to circular import issues
    # training_requests: List["TrainingRequest"] = Relationship(
    #     back_populates="employee",
    #     sa_relationship_kwargs={"cascade": "all, delete-orphan"}
    # )


# =====================
# Schemas
# =====================

class EmployeeCreate(SQLModel):
    user_id: int
    job_id: Optional[int] = None
    employee_code: str
    department: Optional[str] = None
    hire_date: Optional[datetime] = None


class EmployeeRead(SQLModel):
    id: int
    user_id: int
    job_id: Optional[int]
    employee_code: str
    department: Optional[str]
    cv_path: Optional[str]
    hire_date: datetime
    created_at: datetime


class EmployeeReadWithDetails(EmployeeRead):
    user: Optional["UserRead"] = None
    job: Optional["JobRead"] = None
    skills: List["EmployeeSkill"] = []



class EmployeeUpdate(SQLModel):
    job_id: Optional[int] = None
    department: Optional[str] = None


# =====================
# Forward refs
# =====================

from app.models.user import UserRead
from app.models.job import JobRead

EmployeeReadWithDetails.model_rebuild()
