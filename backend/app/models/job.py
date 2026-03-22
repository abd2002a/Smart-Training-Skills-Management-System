from datetime import datetime
from typing import Optional, List, TYPE_CHECKING
from sqlmodel import SQLModel, Field, Relationship

if TYPE_CHECKING:
    from app.models.employee import Employee


class Job(SQLModel, table=True):
    __tablename__ = "jobs"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str = Field(unique=True, index=True)
    description: Optional[str] = None
    department: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    employees: List["Employee"] = Relationship(back_populates="job")


class JobCreate(SQLModel):
    title: str
    description: Optional[str] = None
    department: Optional[str] = None


class JobRead(SQLModel):
    id: int
    title: str
    description: Optional[str]
    department: Optional[str]
    created_at: datetime



class JobUpdate(SQLModel):
    title: Optional[str] = None
    description: Optional[str] = None
    department: Optional[str] = None


JobRead.model_rebuild()
