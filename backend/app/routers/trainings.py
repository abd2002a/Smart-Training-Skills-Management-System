from typing import List, Optional
from datetime import datetime, date
from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session, select
from app.core.database import get_session
from app.core.security import get_current_user, get_current_admin
from app.models.user import User
from app.models.employee import Employee
from app.models.skill import Skill
from app.models.training import (
    Training, TrainingCreate, TrainingRead, TrainingReadWithSkills, TrainingUpdate,
    TrainingSkill, TrainingSkillCreate, TrainingSkillRead,
    TrainingRequest, TrainingRequestCreate, TrainingRequestRead, 
    TrainingRequestReadWithDetails, TrainingRequestUpdate
)
from app.services.ai_service import AIService

router = APIRouter(prefix="/api/trainings", tags=["Trainings"])


def build_training_with_skills(training: Training, session: Session) -> TrainingReadWithSkills:
    # Get skill names for the training skills
    skills_info = []
    for ts in training.training_skills:
        skill = session.get(Skill, ts.skill_id)
        if skill:
            skills_info.append({
                "id": skill.id,
                "name": skill.name,
                "description": skill.description,
                "category": skill.category
            })
    
    return TrainingReadWithSkills(
        id=training.id,
        title=training.title,
        description=training.description,
        instructor=training.instructor,
        max_participants=training.max_participants,
        start_date=training.start_date,
        end_date=training.end_date,
        is_active=training.is_active,
        created_at=training.created_at,
        training_skills=[
            TrainingSkillRead(
                id=ts.id,
                skill_id=ts.skill_id,
                skill_level_gain=ts.skill_level_gain,
                skill_name=session.get(Skill, ts.skill_id).name if session.get(Skill, ts.skill_id) else None
            ) for ts in training.training_skills
        ],
        skills_info=skills_info
    )


@router.get("/", response_model=List[TrainingReadWithSkills])
def get_trainings(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    trainings = session.exec(select(Training)).all()
    return [build_training_with_skills(t, session) for t in trainings]


@router.get("/active", response_model=List[TrainingReadWithSkills])
def get_active_trainings(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    trainings = session.exec(
        select(Training).where(
            Training.is_active == True,
            Training.start_date >= date.today()
        )
    ).all()
    return [build_training_with_skills(t, session) for t in trainings]


@router.get("/{training_id}", response_model=TrainingReadWithSkills)
def get_training(
    training_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    training = session.get(Training, training_id)
    if not training:
        raise HTTPException(status_code=404, detail="Training not found")
    return build_training_with_skills(training, session)


@router.post("/", response_model=TrainingReadWithSkills)
def create_training(
    training_data: TrainingCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_admin)
):
    # Create the training
    training_dict = training_data.model_dump(exclude={"skills"})
    training = Training(**training_dict)
    session.add(training)
    session.commit()
    session.refresh(training)
    
    # Add skills from training data
    if training_data.skills:
        for skill_assignment in training_data.skills:
            # Check if skill exists by name
            skill = session.exec(select(Skill).where(Skill.name == skill_assignment.skill_name)).first()
            
            # If skill doesn't exist, create it with additional info
            if not skill:
                skill = Skill(
                    name=skill_assignment.skill_name,
                    description=skill_assignment.skill_description,
                    category=skill_assignment.skill_category
                )
                session.add(skill)
                session.commit()
                session.refresh(skill)
            
            # Check if this skill is already assigned to this training
            existing = session.exec(
                select(TrainingSkill).where(
                    TrainingSkill.training_id == training.id,
                    TrainingSkill.skill_id == skill.id
                )
            ).first()
            
            if not existing:
                training_skill = TrainingSkill(
                    training_id=training.id,
                    skill_id=skill.id,
                    skill_level_gain=skill_assignment.skill_level_gain
                )
                session.add(training_skill)
        
        session.commit()
        session.refresh(training)
    
    return build_training_with_skills(training, session)


@router.put("/{training_id}", response_model=TrainingRead)
def update_training(
    training_id: int,
    training_data: TrainingUpdate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_admin)
):
    training = session.get(Training, training_id)
    if not training:
        raise HTTPException(status_code=404, detail="Training not found")
    
    for key, value in training_data.model_dump(exclude_unset=True).items():
        setattr(training, key, value)
    
    training.updated_at = datetime.utcnow()
    session.add(training)
    session.commit()
    session.refresh(training)
    return training



@router.post("/{training_id}/skills", response_model=TrainingSkillRead)
def add_training_skill(
    training_id: int,
    skill_data: TrainingSkillCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_admin)
):
    training = session.get(Training, training_id)
    if not training:
        raise HTTPException(status_code=404, detail="Training not found")
    
    skill = session.get(Skill, skill_data.skill_id)
    if not skill:
        raise HTTPException(status_code=404, detail="Skill not found")
    
    existing = session.exec(
        select(TrainingSkill).where(
            TrainingSkill.training_id == training_id,
            TrainingSkill.skill_id == skill_data.skill_id
        )
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Skill already assigned to training")
    
    training_skill = TrainingSkill(
        training_id=training_id,
        skill_id=skill_data.skill_id,
        skill_level_gain=skill_data.skill_level_gain
    )
    session.add(training_skill)
    session.commit()
    session.refresh(training_skill)
    
    return TrainingSkillRead(
        id=training_skill.id,
        skill_id=training_skill.skill_id,
        skill_level_gain=training_skill.skill_level_gain,
        skill=skill
    )


@router.delete("/{training_id}/skills/{skill_id}")
def remove_training_skill(
    training_id: int,
    skill_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_admin)
):
    training_skill = session.exec(
        select(TrainingSkill).where(
            TrainingSkill.training_id == training_id,
            TrainingSkill.skill_id == skill_id
        )
    ).first()
    
    if not training_skill:
        raise HTTPException(status_code=404, detail="Training skill not found")
    
    session.delete(training_skill)
    session.commit()
    return {"message": "Skill removed from training"}


# Training Requests
@router.get("/requests/all", response_model=List[TrainingRequestReadWithDetails])
def get_all_training_requests(
    status_filter: Optional[str] = None,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_admin)
):
    query = select(TrainingRequest)
    if status_filter:
        query = query.where(TrainingRequest.status == status_filter)
    
    requests = session.exec(query).all()
    result = []
    for req in requests:
        # Fetch the training object manually
        training = session.get(Training, req.training_id)
        training_with_skills = build_training_with_skills(training, session) if training else None
        
        result.append(TrainingRequestReadWithDetails(
            id=req.id,
            employee_id=req.employee_id,
            training_id=req.training_id,
            status=req.status,
            ai_eligibility_reason=req.ai_eligibility_reason,
            ai_recommendation_score=req.ai_recommendation_score,
            admin_notes=req.admin_notes,
            requested_at=req.requested_at,
            updated_at=req.updated_at,
            employee=None,
            training=training_with_skills
        ))
    return result


@router.get("/requests/my", response_model=List[TrainingRequestReadWithDetails])
def get_my_training_requests(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    employee = session.exec(
        select(Employee).where(Employee.user_id == current_user.id)
    ).first()
    
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    
    requests = session.exec(
        select(TrainingRequest).where(TrainingRequest.employee_id == employee.id)
    ).all()
    
    result = []
    for req in requests:
        # Fetch the training object manually
        training = session.get(Training, req.training_id)
        training_with_skills = build_training_with_skills(training, session) if training else None
        
        result.append(TrainingRequestReadWithDetails(
            id=req.id,
            employee_id=req.employee_id,
            training_id=req.training_id,
            status=req.status,
            ai_eligibility_reason=req.ai_eligibility_reason,
            ai_recommendation_score=req.ai_recommendation_score,
            admin_notes=req.admin_notes,
            requested_at=req.requested_at,
            updated_at=req.updated_at,
            employee=None,
            training=training_with_skills
        ))
    return result


@router.post("/requests", response_model=TrainingRequestRead)
async def create_training_request(
    request_data: TrainingRequestCreate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    employee = session.exec(
        select(Employee).where(Employee.user_id == current_user.id)
    ).first()
    
    if not employee:
        raise HTTPException(status_code=404, detail="Employee profile not found")
    
    training = session.get(Training, request_data.training_id)
    if not training:
        raise HTTPException(status_code=404, detail="Training not found")
    
    existing = session.exec(
        select(TrainingRequest).where(
            TrainingRequest.employee_id == employee.id,
            TrainingRequest.training_id == request_data.training_id
        )
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="You have already requested this training")
    
    # Create the request with initial status
    training_request = TrainingRequest(
        employee_id=employee.id,
        training_id=request_data.training_id,
        status="requested"
    )
    session.add(training_request)
    session.commit()
    session.refresh(training_request)
    
    # Use AI to evaluate eligibility
    try:
        ai_service = AIService()
        eligibility_result = await ai_service.evaluate_eligibility(
            employee=employee,
            training=training,
            session=session
        )
        status = eligibility_result["status"]
        reason = eligibility_result["reason"]
        score = eligibility_result.get("score", 0.0)

        # 🔁 ربط الأهلية بتوصيات AI: إذا كانت الدورة ضمن Recommended Trainings، اجعل الحالة Eligible دائمًا
        try:
            gaps_result = await ai_service.analyze_skill_gaps(employee, session)
            recommended_ids = {rec["training_id"] for rec in gaps_result.get("recommendations", [])}
            if training.id in recommended_ids:
                if status != "eligible":
                    print(f"[AI] Overriding eligibility to 'eligible' because training {training.id} is recommended for employee {employee.id}")
                status = "eligible"
                # اضمن أن التقييم جيد بما يكفي عند الربط بالتوصيات
                score = max(score, 0.8)
                reason = f"{reason} (This course is also in the AI recommended trainings for this employee.)"
        except Exception as e:
            print(f"[AI] Failed to cross-check recommendations for eligibility: {e}")
        
        training_request.status = status
        training_request.ai_eligibility_reason = reason
        training_request.ai_recommendation_score = score
    except Exception as e:
        # If AI evaluation fails, set default values
        training_request.status = "eligible"  # Default to eligible
        training_request.ai_eligibility_reason = f"AI evaluation failed: {str(e)}"
        training_request.ai_recommendation_score = 0.0
    
    training_request.updated_at = datetime.utcnow()
    
    session.add(training_request)
    session.commit()
    session.refresh(training_request)
    
    return training_request


@router.put("/requests/{request_id}", response_model=TrainingRequestRead)
def update_training_request(
    request_id: int,
    update_data: TrainingRequestUpdate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_admin)
):
    training_request = session.get(TrainingRequest, request_id)
    if not training_request:
        raise HTTPException(status_code=404, detail="Training request not found")
    
    for key, value in update_data.model_dump(exclude_unset=True).items():
        setattr(training_request, key, value)
    
    training_request.updated_at = datetime.utcnow()
    session.add(training_request)
    session.commit()
    session.refresh(training_request)
    
    return training_request


@router.post("/requests/{request_id}/approve", response_model=TrainingRequestRead)
def approve_training_request(
    request_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_admin)
):
    training_request = session.get(TrainingRequest, request_id)
    if not training_request:
        raise HTTPException(status_code=404, detail="Training request not found")
    
    if training_request.status not in ["eligible", "requested"]:
        raise HTTPException(status_code=400, detail="Cannot approve this request")
    
    training_request.status = "approved"
    training_request.updated_at = datetime.utcnow()
    session.add(training_request)
    session.commit()
    session.refresh(training_request)
    
    return training_request


@router.post("/requests/{request_id}/reject", response_model=TrainingRequestRead)
def reject_training_request(
    request_id: int,
    admin_notes: Optional[str] = None,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_admin)
):
    training_request = session.get(TrainingRequest, request_id)
    if not training_request:
        raise HTTPException(status_code=404, detail="Training request not found")
    
    training_request.status = "rejected"
    if admin_notes:
        training_request.admin_notes = admin_notes
    training_request.updated_at = datetime.utcnow()
    session.add(training_request)
    session.commit()
    session.refresh(training_request)
    
    return training_request


@router.delete("/{training_id}")
def delete_training(
    training_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_admin)
):
    training = session.get(Training, training_id)
    if not training:
        raise HTTPException(status_code=404, detail="Training not found")
    
    # Check if there are any training requests for this training
    training_requests = session.exec(
        select(TrainingRequest).where(TrainingRequest.training_id == training_id)
    ).all()
    
    if training_requests:
        # Delete all training requests for this training
        for request in training_requests:
            session.delete(request)
    
    # Delete all training skills for this training
    training_skills = session.exec(
        select(TrainingSkill).where(TrainingSkill.training_id == training_id)
    ).all()
    
    for skill in training_skills:
        session.delete(skill)
    
    # Delete the training
    session.delete(training)
    session.commit()
    
    return {"message": "Training deleted successfully"}
