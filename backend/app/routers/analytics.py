from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select
from app.core.database import get_session
from app.core.security import get_current_user, get_current_admin
from app.models.user import User
from app.models.employee import Employee, EmployeeSkill
from app.models.training import TrainingRequest, TrainingSkill
from app.models.job import Job
from app.models.skill import Skill
from app.models.training import Training
from app.services.ai_service import AIService

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


# ✅ هذا أولاً (الـ specific route)
@router.get("/skill-gaps/me")
async def get_my_skill_gaps(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    employee = session.exec(
        select(Employee).where(Employee.user_id == current_user.id)
    ).first()
    
    if not employee:
        raise HTTPException(status_code=404, detail="Employee profile not found")
    
    ai_service = AIService()
    result = await ai_service.analyze_skill_gaps(employee, session)
    return result


# ✅ هذا ثانياً (الـ generic route)
@router.get("/skill-gaps/{employee_id}")
async def get_employee_skill_gaps(
    employee_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    employee = session.get(Employee, employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    
    # Check access
    if current_user.role != "admin" and employee.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    ai_service = AIService()
    result = await ai_service.analyze_skill_gaps(employee, session)
    return result


@router.get("/training-recommendations/{employee_id}")
async def get_training_recommendations(
    employee_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    employee = session.get(Employee, employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    
    # Check access
    if current_user.role != "admin" and employee.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    ai_service = AIService()
    result = await ai_service.analyze_skill_gaps(employee, session)
    return {
        "employee_id": employee_id,
        "employee_name": employee.user.full_name if employee.user else "Unknown",
        "recommendations": result.get("recommendations", [])
    }


@router.get("/organization-report")
async def get_organization_report(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_admin)
):
    ai_service = AIService()
    employees = session.exec(select(Employee)).all()
    report = await ai_service.generate_report(employees, session)
    return report


@router.get("/dashboard-stats")
async def get_dashboard_stats(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_admin)
):
    
    employees_count = len(session.exec(select(Employee)).all())
    jobs_count = len(session.exec(select(Job)).all())
    skills_count = len(session.exec(select(Skill)).all())
    trainings_count = len(session.exec(select(Training)).all())
    
    # Training requests stats
    requests = session.exec(select(TrainingRequest)).all()
    requests_by_status = {}
    for req in requests:
        requests_by_status[req.status] = requests_by_status.get(req.status, 0) + 1
    
    return {
        "employees": employees_count,
        "jobs": jobs_count,
        "skills": skills_count,
        "trainings": trainings_count,
        "training_requests": {
            "total": len(requests),
            "by_status": requests_by_status
        }
    }


@router.get("/training-matches/{training_id}")
async def get_training_matches(
    training_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_admin)
):
    """
    Returns all employees sorted by how well their CV skills
    match the required skills of the given training course.
    Uses skill names for matching since EmployeeSkill stores skill_name directly.
    """
    training = session.get(Training, training_id)
    if not training:
        raise HTTPException(status_code=404, detail="Training not found")

    # Step 1: Get required skill NAMES for this training via TrainingSkill → Skill
    training_skill_links = session.exec(
        select(TrainingSkill).where(TrainingSkill.training_id == training_id)
    ).all()

    required_skill_names = []
    for ts in training_skill_links:
        skill = session.get(Skill, ts.skill_id)
        if skill:
            required_skill_names.append(skill.name.lower())

    if not required_skill_names:
        return {
            "training_id": training_id,
            "training_title": training.title,
            "required_skills": [],
            "matched_employees": []
        }

    # Step 2: For each employee, compare their EmployeeSkill.skill_name against required names
    employees = session.exec(select(Employee)).all()
    results = []

    for emp in employees:
        emp_skills = session.exec(
            select(EmployeeSkill).where(EmployeeSkill.employee_id == emp.id)
        ).all()
        # Build a lowercase set of employee skill names for fast lookup
        emp_skill_names = {es.skill_name.lower() for es in emp_skills}

        matched = []
        missing = []

        for req_skill in required_skill_names:
            if req_skill in emp_skill_names:
                matched.append(req_skill.title())
            else:
                missing.append(req_skill.title())

        total_required = len(required_skill_names)
        match_score = len(matched) / total_required if total_required > 0 else 0

        results.append({
            "employee_id": emp.id,
            "employee_code": emp.employee_code,
            "employee_name": emp.user.full_name if emp.user else "Unknown",
            "match_score": round(match_score, 2),
            "matched_skills": matched,
            "missing_skills": missing
        })

    # Only keep employees who have at least one matching skill (eligible employees)
    eligible_results = [r for r in results if r["match_score"] > 0]
    eligible_results.sort(key=lambda x: x["match_score"], reverse=True)

    return {
        "training_id": training_id,
        "training_title": training.title,
        "required_skills": [s.title() for s in required_skill_names],
        "matched_employees": eligible_results
    }