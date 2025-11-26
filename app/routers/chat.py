from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.models import User, Resume, ChatSession, ChatMessage
from app.schemas import (
    ChatSessionCreate,
    ChatSessionResponse,
    ChatMessageResponse,
    ChatRequest,
    ChatResponse,
    InterviewTipsRequest,
    InterviewTipsResponse,
    ImprovementRequest,
    ImprovementResponse
)
from app.services import groq_service, resume_analyzer_service

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/sessions", response_model=ChatSessionResponse, status_code=status.HTTP_201_CREATED)
def create_chat_session(
    session_data: ChatSessionCreate,
    db: Session = Depends(get_db)
):
    """Create a new chat session"""
    # Verify user exists
    user = db.query(User).filter(User.id == session_data.user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Verify resume exists if provided
    if session_data.resume_id:
        resume = db.query(Resume).filter(Resume.id == session_data.resume_id).first()
        if not resume:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Resume not found"
            )
    
    # Create session
    new_session = ChatSession(
        user_id=session_data.user_id,
        resume_id=session_data.resume_id,
        title=session_data.title,
        context={}
    )
    db.add(new_session)
    db.commit()
    db.refresh(new_session)
    
    return new_session


@router.get("/sessions/{session_id}", response_model=ChatSessionResponse)
def get_chat_session(session_id: int, db: Session = Depends(get_db)):
    """Get chat session by ID"""
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found"
        )
    return session


@router.get("/sessions/user/{user_id}", response_model=List[ChatSessionResponse])
def get_user_chat_sessions(user_id: int, db: Session = Depends(get_db)):
    """Get all chat sessions for a user"""
    sessions = db.query(ChatSession).filter(ChatSession.user_id == user_id).all()
    return sessions


@router.get("/messages/{session_id}", response_model=List[ChatMessageResponse])
def get_chat_messages(session_id: int, db: Session = Depends(get_db)):
    """Get all messages in a chat session"""
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found"
        )
    
    messages = db.query(ChatMessage).filter(
        ChatMessage.session_id == session_id
    ).order_by(ChatMessage.created_at).all()
    
    return messages


@router.post("/message", response_model=ChatResponse)
async def send_message(
    request: ChatRequest,
    db: Session = Depends(get_db)
):
    """Send a message in a chat session and get AI response"""
    # Get session
    session = db.query(ChatSession).filter(ChatSession.id == request.session_id).first()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found"
        )
    
    # Save user message
    user_message = ChatMessage(
        session_id=request.session_id,
        role="user",
        content=request.message
    )
    db.add(user_message)
    db.commit()
    db.refresh(user_message)
    
    # Get conversation history
    messages = db.query(ChatMessage).filter(
        ChatMessage.session_id == request.session_id
    ).order_by(ChatMessage.created_at).all()
    
    # Build messages for Groq
    groq_messages = [
        {
            "role": "system",
            "content": resume_analyzer_service.get_system_prompt()
        }
    ]
    
    # Add resume context if available
    if session.resume_id:
        resume = db.query(Resume).filter(Resume.id == session.resume_id).first()
        if resume:
            groq_messages.append({
                "role": "system",
                "content": f"Resume context:\n{resume.content[:2000]}"  # Limit context size
            })
    
    # Add conversation history (last 10 messages to stay within token limits)
    for msg in messages[-10:]:
        groq_messages.append({
            "role": msg.role,
            "content": msg.content
        })
    
    try:
        # Get AI response
        ai_response = await groq_service.create_async_completion(
            messages=groq_messages,
            temperature=0.7,
            max_tokens=1024
        )
        
        # Save assistant message
        assistant_message = ChatMessage(
            session_id=request.session_id,
            role="assistant",
            content=ai_response
        )
        db.add(assistant_message)
        db.commit()
        db.refresh(assistant_message)
        
        return ChatResponse(
            session_id=request.session_id,
            user_message=user_message,
            assistant_message=assistant_message
        )
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generating response: {str(e)}"
        )


@router.post("/message/stream")
async def send_message_stream(
    request: ChatRequest,
    db: Session = Depends(get_db)
):
    """Send a message and stream the AI response"""
    # Get session
    session = db.query(ChatSession).filter(ChatSession.id == request.session_id).first()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found"
        )
    
    # Save user message
    user_message = ChatMessage(
        session_id=request.session_id,
        role="user",
        content=request.message
    )
    db.add(user_message)
    db.commit()
    
    # Get conversation history
    messages = db.query(ChatMessage).filter(
        ChatMessage.session_id == request.session_id
    ).order_by(ChatMessage.created_at).all()
    
    # Build messages for Groq
    groq_messages = [
        {
            "role": "system",
            "content": resume_analyzer_service.get_system_prompt()
        }
    ]
    
    # Add resume context if available
    if session.resume_id:
        resume = db.query(Resume).filter(Resume.id == session.resume_id).first()
        if resume:
            groq_messages.append({
                "role": "system",
                "content": f"Resume context:\n{resume.content[:2000]}"
            })
    
    # Add conversation history
    for msg in messages[-10:]:
        groq_messages.append({
            "role": msg.role,
            "content": msg.content
        })
    
    # Stream response
    async def generate():
        full_response = ""
        async for chunk in groq_service.create_async_streaming_completion(
            messages=groq_messages,
            temperature=0.7,
            max_tokens=1024
        ):
            full_response += chunk
            yield chunk
        
        # Save complete response
        assistant_message = ChatMessage(
            session_id=request.session_id,
            role="assistant",
            content=full_response
        )
        db.add(assistant_message)
        db.commit()
    
    return StreamingResponse(generate(), media_type="text/plain")


@router.post("/interview-tips", response_model=InterviewTipsResponse)
async def get_interview_tips(
    request: InterviewTipsRequest,
    db: Session = Depends(get_db)
):
    """Get interview preparation tips based on resume"""
    resume = db.query(Resume).filter(Resume.id == request.resume_id).first()
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found"
        )
    
    try:
        tips = await resume_analyzer_service.get_interview_tips(
            resume.content,
            request.job_role
        )
        return InterviewTipsResponse(resume_id=resume.id, tips=tips)
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generating interview tips: {str(e)}"
        )


@router.post("/improvements", response_model=ImprovementResponse)
async def get_improvements(
    request: ImprovementRequest,
    db: Session = Depends(get_db)
):
    """Get improvement suggestions for resume"""
    resume = db.query(Resume).filter(Resume.id == request.resume_id).first()
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found"
        )
    
    try:
        suggestions = await resume_analyzer_service.suggest_improvements(
            resume.content,
            request.section
        )
        return ImprovementResponse(resume_id=resume.id, suggestions=suggestions)
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generating improvement suggestions: {str(e)}"
        )


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_chat_session(session_id: int, db: Session = Depends(get_db)):
    """Delete a chat session"""
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found"
        )
    
    db.delete(session)
    db.commit()
    
    return None
