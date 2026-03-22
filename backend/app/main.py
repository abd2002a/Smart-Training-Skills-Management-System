from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import os
import asyncio
from datetime import date, datetime

from sqlmodel import Session, select
from app.core.config import settings
from app.core.database import create_db_and_tables, engine
from app.core.security import get_password_hash
from app.models.user import User
from app.models.training import Training, TrainingRequest
from app.routers import auth, jobs, employees, trainings, analytics, cv_extract


def ensure_admin_user():
    """Create admin user if missing (e.g. fresh DB or seed not run from this folder)."""
    with Session(engine) as session:
        admin = session.exec(select(User).where(User.email == "admin@company.com")).first()
        if not admin:
            admin = User(
                email="admin@company.com",
                hashed_password=get_password_hash("admin"),
                full_name="System Administrator",
                role="admin",
            )
            session.add(admin)
            session.commit()
            print("[Startup] Created default admin: admin@company.com / admin")


def auto_finish_expired_trainings():
    """Check for trainings whose end_date has passed and mark approved/in_progress requests as finished."""
    today = date.today()
    with Session(engine) as session:
        expired_trainings = session.exec(
            select(Training).where(Training.end_date < today)
        ).all()

        if not expired_trainings:
            return

        finished_count = 0
        for training in expired_trainings:
            requests = session.exec(
                select(TrainingRequest).where(
                    TrainingRequest.training_id == training.id,
                    TrainingRequest.status.in_(["approved", "in_progress"])
                )
            ).all()

            for req in requests:
                req.status = "finished"
                req.updated_at = datetime.utcnow()
                session.add(req)
                finished_count += 1

        if finished_count > 0:
            session.commit()
            print(f"[Scheduler] Auto-finished {finished_count} training request(s) for expired courses.")


async def scheduler_loop():
    """Background loop that runs auto_finish_expired_trainings every hour."""
    while True:
        try:
            auto_finish_expired_trainings()
        except Exception as e:
            print(f"[Scheduler] Error: {e}")
        await asyncio.sleep(3600)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    create_db_and_tables()
    ensure_admin_user()
    auto_finish_expired_trainings()
    task = asyncio.create_task(scheduler_loop())
    yield
    # Shutdown
    task.cancel()


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3001", "http://localhost:5174", "http://127.0.0.1:5174", "http://localhost:5175", "http://127.0.0.1:5175", "http://localhost:5176", "http://127.0.0.1:5176"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router)
app.include_router(jobs.router)
app.include_router(employees.router)
app.include_router(trainings.router)
app.include_router(analytics.router)
app.include_router(cv_extract.router)

# Mount uploads directory to serve CV files
if not os.path.exists("uploads/cvs"):
    os.makedirs("uploads/cvs", exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")


@app.get("/")
def root():
    return {
        "message": "Smart Training & Skills Management System API",
        "version": settings.VERSION,
        "docs": "/docs"
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}
