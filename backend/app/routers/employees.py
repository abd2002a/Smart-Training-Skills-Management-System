import os
import shutil
from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlmodel import Session, select
from sqlalchemy import text
from pydantic import BaseModel
from app.core.database import get_session
from app.core.security import get_current_user, get_current_admin, get_password_hash
from app.models.user import User
from app.models.employee import (
    Employee, EmployeeRead, EmployeeReadWithDetails,
    EmployeeUpdate
)

from app.services.ai_service import AIService

router = APIRouter(prefix="/api/employees", tags=["Employees"])

UPLOAD_DIR = "uploads/cvs"
os.makedirs(UPLOAD_DIR, exist_ok=True)

def build_employee_details(employee: Employee) -> EmployeeReadWithDetails:
    return EmployeeReadWithDetails(
        id=employee.id,
        user_id=employee.user_id,
        job_id=employee.job_id,
        employee_code=employee.employee_code,
        department=employee.department,
        cv_path=employee.cv_path,
        skills=employee.skills,
        hire_date=employee.hire_date,
        created_at=employee.created_at,
        user=employee.user,
        job=employee.job
    )

@router.get("/", response_model=List[EmployeeReadWithDetails])
def get_employees(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_admin)
):
    employees = session.exec(select(Employee)).all()
    return [build_employee_details(emp) for emp in employees]

@router.post("/", response_model=EmployeeReadWithDetails)
async def create_employee(
    email: str = Form(...),
    password: str = Form(...),
    full_name: str = Form(...),
    department: Optional[str] = Form(None),
    cv_file: UploadFile = File(...),
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_admin)
):
    if len(password.strip()) < 8:
        raise HTTPException(status_code=400, detail="Password must be at least 8 characters")
    
    # Enforce CV upload: do not allow creating an employee without a CV file
    if not cv_file:
        raise HTTPException(status_code=400, detail="CV file is required to create an employee")
    
    # Check if email exists
    existing = session.exec(select(User).where(User.email == email)).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create user
    user = User(
        email=email,
        hashed_password=get_password_hash(password),
        full_name=full_name,
        role="employee"
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    
    # Generate employee code (compact, no gaps)
    # Find the smallest positive integer not used yet in employee_code sequence (EMP0001, EMP0002, ...)
    existing_codes = session.exec(select(Employee.employee_code)).all()
    used_numbers = set()
    for code_tuple in existing_codes:
        code = code_tuple[0] if isinstance(code_tuple, tuple) else code_tuple
        if isinstance(code, str) and code.startswith("EMP"):
            try:
                num = int(code[3:])
                if num > 0:
                    used_numbers.add(num)
            except ValueError:
                continue
    next_num = 1
    while next_num in used_numbers:
        next_num += 1
    employee_code = f"EMP{next_num:04d}"
    
    # Handle CV Upload
    cv_path = None
    cv_text = ""
    file_ext = os.path.splitext(cv_file.filename)[1]
    file_name = f"{employee_code}_cv{file_ext}"
    cv_path = os.path.join(UPLOAD_DIR, file_name)
    with open(cv_path, "wb") as buffer:
        shutil.copyfileobj(cv_file.file, buffer)
    
    # Extract text from CV file
    cv_text = ""
    try:
        # Try to read as text file first
        with open(cv_path, 'r', encoding='utf-8', errors='ignore') as f:
            cv_text = f.read().strip()
            
        # If it's a PDF file, extract text using PyPDF2
        if file_ext.lower() == '.pdf':
            import PyPDF2
            pdf_text = ""
            with open(cv_path, 'rb') as pdf_file:
                pdf_reader = PyPDF2.PdfReader(pdf_file)
                for page in pdf_reader.pages:
                    pdf_text += page.extract_text() + "\n"
            pdf_text = pdf_text.strip()
            
            # For PDF files, always use PDF extraction if it contains text
            # The text file extraction of a PDF will contain binary data
            if len(pdf_text) > 50:  # PDF extraction has meaningful content
                cv_text = pdf_text
                print(f"Using PDF extracted text: {len(cv_text)} characters")
            elif len(pdf_text) < 50:  # Both extractions are too short
                cv_text = ""
                print("Warning: No valid text could be extracted from PDF")
            else:
                print(f"Using text file extraction: {len(cv_text)} characters (fallback)")
        
        # Validate extracted text
        if len(cv_text) < 50:
            cv_text = ""
            print(f"Warning: Extracted CV text is too short ({len(cv_text)} chars)")
        else:
            print(f"Successfully extracted {len(cv_text)} characters from CV")
            
    except Exception as e:
        print(f"Error extracting text from CV: {e}")
        cv_text = ""

    # Create employee (job_id will be set by AI after CV analysis)
    employee = Employee(
        user_id=user.id,
        job_id=None,
        employee_code=employee_code,
        department=department,
        cv_path=cv_path
    )
    session.add(employee)
    session.commit()
    session.refresh(employee)
    
    # Analyze CV and add skills via AI, then determine job
    if cv_text:
        print(f"Processing CV for employee {employee.employee_code}")
        ai_service = AIService()
        await ai_service.sync_employee_skills(employee.id, cv_text, session)
        session.refresh(employee)
        # Log the skills that were added
        if employee.skills:
            print(f"Added {len(employee.skills)} skills to employee {employee.employee_code}: {[s.skill_name for s in employee.skills]}")
        else:
            print(f"No skills extracted from CV for employee {employee.employee_code}")
        
        # AI determines the best matching job
        job_id = await ai_service.determine_job_from_cv(cv_text, session)
        if job_id:
            employee.job_id = job_id
            session.add(employee)
            session.commit()
            session.refresh(employee)
            print(f"AI assigned job_id={job_id} to employee {employee.employee_code}")
        else:
            print(f"AI could not determine a job for employee {employee.employee_code}")
    
    return build_employee_details(employee)

@router.get("/me", response_model=EmployeeReadWithDetails)
def get_my_employee_profile(
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    employee = session.exec(
        select(Employee).where(Employee.user_id == current_user.id)
    ).first()
    
    if not employee:
        raise HTTPException(status_code=404, detail="Employee profile not found")
    
    return build_employee_details(employee)

@router.get("/{employee_id}", response_model=EmployeeReadWithDetails)
def get_employee(
    employee_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_user)
):
    employee = session.get(Employee, employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    
    if current_user.role != "admin" and employee.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    return build_employee_details(employee)

@router.put("/{employee_id}", response_model=EmployeeRead)
def update_employee(
    employee_id: int,
    employee_data: EmployeeUpdate,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_admin)
):
    employee = session.get(Employee, employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    
    for key, value in employee_data.model_dump(exclude_unset=True).items():
        setattr(employee, key, value)
    
    employee.updated_at = datetime.utcnow()
    session.add(employee)
    session.commit()
    session.refresh(employee)
    return employee

# Import needed for the delete function
from sqlmodel import select

@router.delete("/{employee_id}")
def delete_employee(
    employee_id: int,
    session: Session = Depends(get_session),
    current_user: User = Depends(get_current_admin)
):
    employee = session.get(Employee, employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    
    user = session.get(User, employee.user_id)
    
    # Delete associated training requests using raw SQL to avoid circular import
    result = session.exec(text(f"SELECT COUNT(*) FROM training_requests WHERE employee_id = {employee_id}")).first()
    deleted_requests_count = result[0] if result else 0
    
    session.exec(text(f"DELETE FROM training_requests WHERE employee_id = {employee_id}"))
    
    # Employee skills are now stored in cv_skills JSON field, no need to delete separately
    
    # Delete CV file if exists
    if employee.cv_path and os.path.exists(employee.cv_path):
        os.remove(employee.cv_path)
        
    session.delete(employee)
    if user:
        session.delete(user)
    
    session.commit()
    
    return {
        "message": f"Employee deleted successfully",
        "training_requests_deleted": deleted_requests_count
    }

# Skills addition is now handled via CV analysis, but we keep the manual endpoints for flexibility if needed, 
# or we can remove them as requested. The user said "delete anything related to manual skills addition".
# However, the AI analysis still populates EmployeeSkill table.
# I will remove the manual add_employee_skill and remove_employee_skill endpoints to comply with "حذف أي شيء يخص المهارات" 
# meaning manual management.
