from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime


# User schemas
class UserBase(BaseModel):
    email: EmailStr
    name: str


class UserCreate(UserBase):
    pass


class UserResponse(UserBase):
    id: int
    created_at: datetime
    
    class Config:
        from_attributes = True


# Resume schemas
class ResumeBase(BaseModel):
    filename: str


class ResumeCreate(ResumeBase):
    pass


class ResumeResponse(ResumeBase):
    id: int
    user_id: int
    file_path: str
    content: str
    analysis: Optional[dict] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class ResumeAnalysisRequest(BaseModel):
    resume_id: int


class ResumeAnalysisResponse(BaseModel):
    resume_id: int
    analysis: str


# Chat schemas
class ChatSessionCreate(BaseModel):
    user_id: int
    resume_id: Optional[int] = None
    title: Optional[str] = "New Chat"


class ChatSessionResponse(BaseModel):
    id: int
    user_id: int
    resume_id: Optional[int]
    title: str
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


class ChatMessageCreate(BaseModel):
    session_id: int
    content: str


class ChatMessageResponse(BaseModel):
    id: int
    session_id: int
    role: str
    content: str
    created_at: datetime
    
    class Config:
        from_attributes = True


class ChatRequest(BaseModel):
    session_id: int
    message: str


class ChatResponse(BaseModel):
    session_id: int
    user_message: ChatMessageResponse
    assistant_message: ChatMessageResponse


# Interview tips schemas
class InterviewTipsRequest(BaseModel):
    resume_id: int
    job_role: Optional[str] = None


class InterviewTipsResponse(BaseModel):
    resume_id: int
    tips: str


# Improvement suggestions schemas
class ImprovementRequest(BaseModel):
    resume_id: int
    section: Optional[str] = None


class ImprovementResponse(BaseModel):
    resume_id: int
    suggestions: str


# Generic response
class MessageResponse(BaseModel):
    message: str
    detail: Optional[str] = None


# Speech-to-text schemas
class TranscriptionRequest(BaseModel):
    model: str = Field(default="whisper-large-v3-turbo", description="Model to use for transcription")
    language: Optional[str] = Field(default=None, description="Language of the audio (ISO-639-1 format)")
    prompt: Optional[str] = Field(default=None, description="Optional prompt to guide the model's style (max 224 tokens)")
    response_format: str = Field(default="json", description="Output format: json, verbose_json, or text")
    temperature: float = Field(default=0.0, ge=0.0, le=1.0, description="Sampling temperature (0-1)")
    timestamp_granularities: Optional[List[str]] = Field(default=None, description="Timestamp granularities: word, segment")
    
    class Config:
        json_schema_extra = {
            "example": {
                "model": "whisper-large-v3-turbo",
                "language": "en",
                "response_format": "verbose_json",
                "temperature": 0.0,
                "timestamp_granularities": ["word", "segment"]
            }
        }


class TranscriptionResponse(BaseModel):
    text: str
    language: Optional[str] = None
    duration: Optional[float] = None
    words: Optional[List[dict]] = None
    segments: Optional[List[dict]] = None


class TranslationRequest(BaseModel):
    model: str = Field(default="whisper-large-v3", description="Model to use for translation")
    prompt: Optional[str] = Field(default=None, description="Optional prompt to guide the model's style (max 224 tokens)")
    response_format: str = Field(default="json", description="Output format: json, verbose_json, or text")
    temperature: float = Field(default=0.0, ge=0.0, le=1.0, description="Sampling temperature (0-1)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "model": "whisper-large-v3",
                "response_format": "json",
                "temperature": 0.0
            }
        }


class TranslationResponse(BaseModel):
    text: str
    duration: Optional[float] = None


# Text-to-speech schemas
class TextToSpeechRequest(BaseModel):
    text: str = Field(..., description="Text to convert to speech (max 10K characters)", max_length=10000)
    model: str = Field(default="playai-tts", description="Model: playai-tts (English) or playai-tts-arabic (Arabic)")
    voice: str = Field(default="Fritz-PlayAI", description="Voice to use for generation")
    response_format: str = Field(default="wav", description="Output format: wav")
    
    class Config:
        json_schema_extra = {
            "example": {
                "text": "I love building and shipping new features for our users!",
                "model": "playai-tts",
                "voice": "Fritz-PlayAI",
                "response_format": "wav"
            }
        }
