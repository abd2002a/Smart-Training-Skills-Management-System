from sqlmodel import SQLModel, create_engine, Session
from app.core.config import settings

engine = create_engine(
    settings.DATABASE_URL, 
    echo=False,
    connect_args={"check_same_thread": False}  # SQLite specific
)


def create_db_and_tables():
    # Create tables in specific order to avoid foreign key issues
    from app.models.skill import Skill
    from app.models.user import User
    from app.models.job import Job
    from app.models.employee import Employee, EmployeeSkill
    from app.models.training import Training, TrainingSkill, TrainingRequest
    
    # Create tables in order of dependencies
    tables_in_order = [
        User.__table__,
        Skill.__table__,
        Job.__table__,
        Employee.__table__,
        EmployeeSkill.__table__,
        Training.__table__,
        TrainingSkill.__table__,
        TrainingRequest.__table__,
    ]
    
    for table in tables_in_order:
        table.create(engine, checkfirst=True)


def get_session():
    with Session(engine) as session:
        yield session
