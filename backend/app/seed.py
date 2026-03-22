from datetime import datetime, date, timedelta
from sqlmodel import Session, select
from app.core.database import engine, create_db_and_tables
from app.core.security import get_password_hash
from app.models.user import User
from app.models.job import Job
from app.models.employee import Employee
from app.models.training import Training, TrainingSkill


def reset_database():
    """Reset the database by deleting all data."""
    create_db_and_tables()
    
    with Session(engine) as session:
        # Delete all data in reverse order of dependencies
        from sqlalchemy import text
        session.exec(text("DELETE FROM training_skills"))
        # employee_skills table no longer exists
        # job_required_skills table no longer exists
        session.exec(text("DELETE FROM training_requests"))
        session.exec(text("DELETE FROM trainings"))
        session.exec(text("DELETE FROM employees"))
        session.exec(text("DELETE FROM skills"))
        session.exec(text("DELETE FROM jobs"))
        session.exec(text("DELETE FROM users"))
        session.commit()
        print("Database reset completed.")


def seed_database():
    create_db_and_tables()
    
    with Session(engine) as session:
        # Check if already seeded
        existing_admin = session.exec(select(User).where(User.email == "admin@company.com")).first()
        if existing_admin:
            print("Database already seeded. Skipping...")
            print("To reset and re-seed, run reset_database() first.")
            return
        
        print("Seeding database...")
        
        # No default skills - skills will be created from CV analysis only
        skills = []
        print("No default skills created - skills will be extracted from employee CVs")
        
        # Create Jobs
        jobs_data = [
            ("Software Developer", "Develops and maintains software applications", "Engineering"),
            ("Senior Developer", "Senior software development role with leadership", "Engineering"),
            ("Data Analyst", "Analyzes data and creates reports", "Analytics"),
            ("Project Manager", "Manages projects and coordinates teams", "Management"),
            ("DevOps Engineer", "Manages infrastructure and deployments", "Engineering"),
            ("UX/UI Designer", "Designs user interfaces and user experiences", "Design"),
            ("QA Engineer", "Quality assurance and software testing", "Engineering"),
            ("Business Analyst", "Analyzes business needs and requirements", "Analytics"),
            ("HR Specialist", "Human resources and talent management", "HR"),
            ("Marketing Specialist", "Digital marketing and brand management", "Marketing"),
            ("Cybersecurity Specialist", "Information security and risk management", "Security"),
            ("Full Stack Developer", "Frontend and backend development", "Engineering"),
        ]
        
        jobs = []
        for title, desc, dept in jobs_data:
            job = Job(title=title, description=desc, department=dept)
            session.add(job)
            jobs.append(job)
        session.commit()
        
        for job in jobs:
            session.refresh(job)
        
        print(f"Created {len(jobs)} jobs")
        
        # No default job skills - will be assigned based on training courses
        print("No default job skills assigned - will be determined from training courses")
        
        # Create Admin User
        admin_user = User(
            email="admin@company.com",
            hashed_password=get_password_hash("admin"),
            full_name="System Administrator",
            role="admin"
        )
        session.add(admin_user)
        session.commit()
        
        # Initialize trainings list
        trainings = []
        session.refresh(admin_user)
        
        print("Created admin user: admin@company.com / admin")
                
        # Create Training Courses with proper skill requirements (skill_level = 5)
        trainings_data = [
            ("Advanced Python Programming", "Deep dive into Python advanced concepts", "Dr. Smith",
             date.today() + timedelta(days=30), date.today() + timedelta(days=35), 
             [("Python", 5, "Programming language mastery"), ("Algorithms", 5, "Problem solving skills")]),
            
            ("React Masterclass", "Complete React.js course from basics to advanced", "Jane React",
             date.today() + timedelta(days=14), date.today() + timedelta(days=18), 
             [("React", 5, "Frontend framework expertise"), ("JavaScript", 5, "Core language skills")]),
            
            ("SQL & Database Optimization", "Advanced SQL and database performance", "DB Expert",
             date.today() + timedelta(days=21), date.today() + timedelta(days=23), 
             [("SQL", 5, "Database query language"), ("Database Design", 5, "Schema optimization")]),
            
            ("Data Analysis Fundamentals", "Introduction to data analysis techniques", "Data Pro",
             date.today() + timedelta(days=7), date.today() + timedelta(days=10), 
             [("Data Analysis", 5, "Statistical analysis skills"), ("Excel", 5, "Spreadsheet proficiency")]),
            
            ("Cloud Computing Essentials", "AWS and Azure fundamentals", "Cloud Guru",
             date.today() + timedelta(days=45), date.today() + timedelta(days=50), 
             [("Cloud Computing", 5, "Cloud platform knowledge"), ("AWS", 5, "Amazon Web Services")]),
            
            ("DevOps & CI/CD Pipeline", "Complete DevOps practices and tools", "DevOps Master",
             date.today() + timedelta(days=60), date.today() + timedelta(days=65), 
             [("DevOps", 5, "Development operations"), ("Docker", 5, "Containerization")]),
            
            ("Project Management Professional", "PMP preparation and best practices", "PM Expert",
             date.today() + timedelta(days=30), date.today() + timedelta(days=40), 
             [("Project Management", 5, "Project planning and execution"), ("Leadership", 5, "Team management")]),
            
            ("Machine Learning Introduction", "Introduction to ML concepts and algorithms", "AI Professor",
             date.today() + timedelta(days=90), date.today() + timedelta(days=100), 
             [("Machine Learning", 5, "ML algorithms and concepts"), ("Python", 5, "Programming for ML")]),
            
            # New training courses
            ("Full Stack Development", "Complete full stack development with Node.js, React and MongoDB", "Full Stack Pro",
             date.today() + timedelta(days=20), date.today() + timedelta(days=35), 
             [("Node.js", 5, "Backend runtime"), ("React", 5, "Frontend framework"), ("MongoDB", 5, "NoSQL database")]),
            
            ("Cybersecurity Fundamentals", "Introduction to information security and risk management", "Security Expert",
             date.today() + timedelta(days=15), date.today() + timedelta(days=25), 
             [("Cybersecurity", 5, "Security concepts"), ("Networking", 5, "Network security"), ("Encryption", 5, "Data protection")]),
            
            ("Agile & Scrum", "Agile methodologies and Scrum framework certification", "Agile Coach",
             date.today() + timedelta(days=10), date.today() + timedelta(days=14), 
             [("Agile", 5, "Agile methodology"), ("Scrum", 5, "Scrum framework"), ("Project Management", 5, "Project delivery")]),
            
            ("UI/UX Design", "User interface and user experience design best practices", "Design Lead",
             date.today() + timedelta(days=25), date.today() + timedelta(days=32), 
             [("Figma", 5, "Design tool"), ("User Research", 5, "UX research"), ("Prototyping", 5, "Interactive prototypes")]),
            
            ("REST API Development", "Building and documenting RESTful APIs", "API Architect",
             date.today() + timedelta(days=12), date.today() + timedelta(days=18), 
             [("REST API", 5, "API design"), ("Node.js", 5, "Backend API"), ("Postman", 5, "API testing")]),
            
            ("Kubernetes & Container Orchestration", "Deploy and manage containers at scale", "K8s Expert",
             date.today() + timedelta(days=40), date.today() + timedelta(days=48), 
             [("Kubernetes", 5, "Container orchestration"), ("Docker", 5, "Containers"), ("DevOps", 5, "CI/CD")]),
            
            ("Digital Marketing", "SEO, social media and content marketing", "Marketing Pro",
             date.today() + timedelta(days=18), date.today() + timedelta(days=24), 
             [("SEO", 5, "Search optimization"), ("Social Media", 5, "Social marketing"), ("Content Marketing", 5, "Content strategy")]),
            
            ("TensorFlow & Deep Learning", "Deep learning with TensorFlow and neural networks", "AI Lead",
             date.today() + timedelta(days=55), date.today() + timedelta(days=70), 
             [("TensorFlow", 5, "Deep learning framework"), ("Python", 5, "Programming"), ("Neural Networks", 5, "AI models")]),
        ]
        
        for title, desc, instructor, start, end, t_skills in trainings_data:
            training = Training(
                title=title,
                description=desc,
                instructor=instructor,
                start_date=start,
                end_date=end,
                max_participants=20
            )
            session.add(training)
            session.commit()
            session.refresh(training)
            
            # Create training skills and their relationships
            if t_skills:
                from app.models.skill import Skill
                from app.models.training import TrainingSkill
                
                for skill_name, skill_level, skill_desc in t_skills:
                    # Check if skill exists
                    skill = session.exec(select(Skill).where(Skill.name == skill_name)).first()
                    if not skill:
                        skill = Skill(name=skill_name, description=skill_desc, category="Training Required")
                        session.add(skill)
                        session.commit()
                        session.refresh(skill)
                    
                    # Create training-skill relationship
                    training_skill = TrainingSkill(
                        training_id=training.id,
                        skill_id=skill.id,
                        skill_level_gain=skill_level
                    )
                    session.add(training_skill)
            
            trainings.append(training)
        
        session.commit()
        
        print(f"Created {len(trainings_data)} training courses")
        
        print("\n=== Database seeding completed! ===")
        print("\nLogin credentials:")
        print("  Admin: admin@company.com / admin")
        print("  Employees: [email]@company.com / password123")


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "--reset":
        reset_database()
        seed_database()
    else:
        seed_database()
