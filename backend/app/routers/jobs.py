from typing import List
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select
from app.core.database import get_session
from app.core.security import get_current_user, get_current_admin
from app.models.user import User
from app.models.job import Job, JobCreate, JobRead, JobUpdate
from app.models.skill import Skill

router = APIRouter(prefix="/api/jobs", tags=["Jobs"])


@router.get("/", response_model=List[JobRead])
def get_jobs(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    jobs = session.exec(select(Job)).all()
    return jobs


@router.get("/{job_id}", response_model=JobRead)
def get_job(
    job_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    job = session.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    return job


@router.post("/", response_model=JobRead)
def create_job(
    job_data: JobCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_admin)
):
    existing = session.exec(select(Job).where(Job.title == job_data.title)).first()
    if existing:
        raise HTTPException(status_code=400, detail="Job title already exists")
    
    job = Job(**job_data.model_dump())
    session.add(job)
    session.commit()
    session.refresh(job)
    return job


@router.put("/{job_id}", response_model=JobRead)
def update_job(
    job_id: int,
    job_data: JobUpdate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_admin)
):
    job = session.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    for key, value in job_data.model_dump(exclude_unset=True).items():
        setattr(job, key, value)
    
    job.updated_at = datetime.utcnow()
    session.add(job)
    session.commit()
    session.refresh(job)
    return job


@router.delete("/{job_id}")
def delete_job(
    job_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_admin)
):
    job = session.get(Job, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    session.delete(job)
    session.commit()
    return {"message": "Job deleted successfully"}


@router.post("/{job_id}/skills")
def add_job_skill(
    job_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_admin)
):
    return {"message": "Job skills management is disabled. Skills are now managed through training courses."}


@router.delete("/{job_id}/skills/{skill_id}")
def remove_job_skill(
    job_id: int,
    skill_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_admin)
):
    return {"message": "Job skills management is disabled. Skills are now managed through training courses."}
