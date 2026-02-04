import uvicorn
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict
from sqlalchemy import create_engine, Column, Integer, String, JSON
from sqlalchemy.orm import declarative_base, sessionmaker, Session

# --- CONFIGURATION ---
DATABASE_URL = "sqlite:///./me_api.db"
Base = declarative_base()
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# --- DATABASE MODELS ---
class ProfileDB(Base):
    __tablename__ = "profile"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    email = Column(String)
    education = Column(JSON) 
    skills = Column(JSON)    
    projects = Column(JSON)  
    work = Column(JSON)      
    links = Column(JSON)     

# --- PYDANTIC MODELS ---
class Project(BaseModel):
    title: str
    description: str
    skills: List[str]
    link: Optional[str] = None

class ProfileCreate(BaseModel):
    name: str
    email: str
    education: List[Dict]
    skills: List[str]
    projects: List[Project]
    work: List[Dict]
    links: Dict[str, str]

# --- APP SETUP ---
app = FastAPI(title="Me-API Playground", description="API for Vaibhav Singh's Portfolio")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# --- SEED DATA (FROM CV + DUMMY AI PROJECTS) ---
def seed_database(db: Session):
    if db.query(ProfileDB).first():
        return # Already seeded
    
    vaibhav_profile = ProfileDB(
        name="Vaibhav Singh",
        email="Mb25016@students.iitmandi.ac.in", 
        education=[
            {
                "institution": "IIT Mandi",
                "degree": "MBA (Data Science & AI)",
                "year": "2025-2027",
                "details": "Roll No: MB25016"
            },
            {
                "institution": "VIPS, GGSIPU",
                "degree": "LLM Corporate Law",
                "year": "2024-2025",
                "details": "Grade: 79.1%"
            },
            {
                "institution": "USLLS, GGSIPU",
                "degree": "BA LLB",
                "year": "2019-2024",
                "details": "Grade: 78.4%"
            }
        ],
        skills=[
            "Corporate Governance", "Compliance Management", "Data Privacy", 
            "Data Analytics", "Python", "AI Ethics", "Legal Research", 
            "Human Resources", "Business Strategy", "Machine Learning"
        ],
        projects=[
            # --- 4 DUMMY COMPLIANCE & AI PROJECTS ---
            {
                "title": "AI-Powered Contract Compliance Auditor",
                "description": "Developed an NLP model to automatically scan legal contracts for non-compliance with corporate governance standards and flag high-risk clauses.",
                "skills": ["Python", "NLP", "Compliance", "Legal Tech"],
                "link": "https://github.com/vaibhavsingh9634/compliance-auditor"
            },
            {
                "title": "DPDP Act Privacy Bot",
                "description": "Built a RAG-based chatbot trained on the Digital Personal Data Protection Act to assist HR and Legal teams in answering data privacy queries instantly.",
                "skills": ["GenAI", "RAG", "Data Privacy", "Legal Research"],
                "link": "https://github.com/vaibhavsingh9634/privacy-bot"
            },
            {
                "title": "Algorithmic Bias Detection System",
                "description": "Created a framework to evaluate hiring algorithms for bias against protected groups, ensuring compliance with employment laws.",
                "skills": ["AI Ethics", "Data Analytics", "HR Compliance", "Python"],
                "link": None
            },
            {
                "title": "Corporate Fraud Detection Engine",
                "description": "Utilized machine learning on financial transaction logs to detect anomalies indicative of regulatory breaches or corporate fraud.",
                "skills": ["Machine Learning", "Forensics", "Corporate Law", "Data Science"],
                "link": None
            }
        ],
        work=[
            {
                "company": "B.B. Sharma Association",
                "role": "Associate",
                "duration": "Aug '24 - Aug '25",
                "details": "Handled civil, criminal, and labor matters. Drafted legal briefs and attended hearings."
            },
            {
                "company": "Adv. Pradeep Rai (Supreme Court)",
                "role": "Legal Intern",
                "duration": "Jan '22",
                "details": "Worked on financial fraud cases and Writs in Supreme Court."
            }
        ],
        links={
            "linkedin": "https://www.linkedin.com/in/vaibhavsingh9634", 
            "github": "https://github.com/vaibhavsingh9634"
        }
    )
    db.add(vaibhav_profile)
    db.commit()

# --- API ENDPOINTS ---

@app.on_event("startup")
def startup_event():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    seed_database(db)
    db.close()

@app.get("/health", status_code=200)
def health_check():
    return {"status": "active", "db": "connected"}

@app.get("/profile")
def get_profile(db: Session = Depends(get_db)):
    profile = db.query(ProfileDB).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile

@app.put("/profile")
def update_profile(updated_data: ProfileCreate, db: Session = Depends(get_db)):
    profile = db.query(ProfileDB).first()
    if not profile:
        profile = ProfileDB(**updated_data.dict())
        db.add(profile)
    else:
        for key, value in updated_data.dict().items():
            setattr(profile, key, value)
    db.commit()
    db.refresh(profile)
    return profile

@app.get("/projects")
def get_projects(skill: Optional[str] = None, db: Session = Depends(get_db)):
    profile = db.query(ProfileDB).first()
    if not profile:
        return []
    
    projects = profile.projects
    if skill:
        projects = [p for p in projects if any(skill.lower() in s.lower() for s in p['skills'])]
    
    return projects

@app.get("/skills/top")
def get_top_skills(limit: int = 5, db: Session = Depends(get_db)):
    profile = db.query(ProfileDB).first()
    if not profile:
        return []
    return profile.skills[:limit]

@app.get("/search")
def search(q: str, db: Session = Depends(get_db)):
    profile = db.query(ProfileDB).first()
    if not profile:
        return {}
    
    q = q.lower()
    results = {
        "projects": [p for p in profile.projects if q in p['title'].lower() or q in p['description'].lower()],
        "skills": [s for s in profile.skills if q in s.lower()]
    }
    return results

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)