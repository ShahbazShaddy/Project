from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from typing import List
import os
import shutil
from datetime import datetime

from app.database import get_db
from app.models import User, Resume
from app.schemas import (
    ResumeResponse, 
    ResumeAnalysisRequest, 
    ResumeAnalysisResponse,
    MessageResponse
)
from app.utils import resume_parser, validate_file_size, validate_file_extension
from app.services import resume_analyzer_service

router = APIRouter(prefix="/resumes", tags=["resumes"])

# Upload directory
UPLOAD_DIR = "uploads/resumes"
os.makedirs(UPLOAD_DIR, exist_ok=True)


@router.post("/upload/{user_id}", response_model=ResumeResponse, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    user_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Upload and parse a resume file"""
    # Verify user exists
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Validate file
    try:
        validate_file_extension(file.filename)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    
    # Create unique filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    file_extension = os.path.splitext(file.filename)[1]
    unique_filename = f"{user_id}_{timestamp}{file_extension}"
    file_path = os.path.join(UPLOAD_DIR, unique_filename)
    
    # Save file
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Validate file size
        file_size = os.path.getsize(file_path)
        validate_file_size(file_size)
        
    except Exception as e:
        # Clean up file if save failed
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save file: {str(e)}"
        )
    
    # Extract text from resume
    try:
        content = resume_parser.extract_text(file_path)
        if not content or len(content) < 50:
            os.remove(file_path)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not extract sufficient text from resume. Please ensure the file contains readable text."
            )
    except Exception as e:
        os.remove(file_path)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error parsing resume: {str(e)}"
        )
    
    # Create resume record
    new_resume = Resume(
        user_id=user_id,
        filename=file.filename,
        file_path=file_path,
        content=content
    )
    db.add(new_resume)
    db.commit()
    db.refresh(new_resume)
    
    return new_resume


@router.get("/{resume_id}", response_model=ResumeResponse)
def get_resume(resume_id: int, db: Session = Depends(get_db)):
    """Get resume by ID"""
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found"
        )
    return resume


@router.get("/user/{user_id}", response_model=List[ResumeResponse])
def get_user_resumes(user_id: int, db: Session = Depends(get_db)):
    """Get all resumes for a user"""
    resumes = db.query(Resume).filter(Resume.user_id == user_id).all()
    return resumes


@router.post("/analyze", response_model=ResumeAnalysisResponse)
async def analyze_resume(
    request: ResumeAnalysisRequest,
    db: Session = Depends(get_db)
):
    """Analyze a resume and provide feedback"""
    resume = db.query(Resume).filter(Resume.id == request.resume_id).first()
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found"
        )
    
    try:
        # Get analysis from Groq
        analysis = await resume_analyzer_service.analyze_resume(resume.content)
        
        # Store analysis in database
        resume.analysis = {"analysis": analysis, "timestamp": datetime.now().isoformat()}
        db.commit()
        
        return ResumeAnalysisResponse(resume_id=resume.id, analysis=analysis)
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error analyzing resume: {str(e)}"
        )


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_resume(resume_id: int, db: Session = Depends(get_db)):
    """Delete a resume"""
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found"
        )
    
    # Delete file from disk
    if os.path.exists(resume.file_path):
        os.remove(resume.file_path)
    
    # Delete from database
    db.delete(resume)
    db.commit()
    
    return None
