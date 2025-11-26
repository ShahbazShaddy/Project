from fastapi import APIRouter, File, UploadFile, Form, HTTPException, status, Body
from fastapi.responses import JSONResponse, Response
from typing import Optional, List, Literal
import os

from app.services.groq_service import groq_service
from app.schemas import TranscriptionResponse, TranslationResponse, TextToSpeechRequest

router = APIRouter(prefix="/speech", tags=["speech"])


# Supported audio formats
SUPPORTED_FORMATS = {
    'flac', 'mp3', 'mp4', 'mpeg', 'mpga', 'm4a', 'ogg', 'wav', 'webm'
}

# Max file sizes
MAX_FILE_SIZE_FREE = 25 * 1024 * 1024  # 25 MB
MAX_FILE_SIZE_DEV = 100 * 1024 * 1024  # 100 MB


def validate_audio_file(file: UploadFile, max_size: int = MAX_FILE_SIZE_FREE) -> None:
    """Validate audio file format and size"""
    # Check file extension
    file_ext = file.filename.split('.')[-1].lower() if '.' in file.filename else ''
    if file_ext not in SUPPORTED_FORMATS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format. Supported formats: {', '.join(SUPPORTED_FORMATS)}"
        )
    
    # Check file size (if available)
    if hasattr(file, 'size') and file.size and file.size > max_size:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File size exceeds maximum limit of {max_size / (1024*1024):.0f} MB"
        )


@router.post("/transcribe", response_model=TranscriptionResponse)
async def transcribe_audio(
    file: UploadFile = File(..., description="Audio file to transcribe"),
    model: str = Form(default="whisper-large-v3-turbo", description="Model: whisper-large-v3-turbo or whisper-large-v3"),
    language: Optional[str] = Form(default=None, description="Language code (ISO-639-1, e.g., 'en', 'es')"),
    prompt: Optional[str] = Form(default=None, description="Optional prompt to guide transcription (max 224 tokens)"),
    response_format: Literal["json", "verbose_json", "text"] = Form(default="json", description="Output format"),
    temperature: float = Form(default=0.0, ge=0.0, le=1.0, description="Sampling temperature (0-1)"),
    timestamp_granularities: Optional[str] = Form(default=None, description="Comma-separated: word,segment")
):
    """
    Transcribe audio to text using Groq's Whisper models
    
    **Supported Models:**
    - `whisper-large-v3-turbo`: Fast, multilingual (recommended for most use cases)
    - `whisper-large-v3`: Higher accuracy, multilingual
    
    **Supported Languages:**
    - Multilingual support (specify language code for better accuracy)
    - Examples: 'en' (English), 'es' (Spanish), 'fr' (French), 'de' (German)
    
    **Response Formats:**
    - `json`: Simple text output
    - `verbose_json`: Includes timestamps and metadata
    - `text`: Plain text response
    
    **Best Practices:**
    - Specify the language for better accuracy and lower latency
    - Use prompts to guide style or specify unfamiliar words/names
    - Set temperature to 0 for consistent, deterministic results
    - Use `verbose_json` with timestamp_granularities for detailed timing info
    
    **File Requirements:**
    - Max size: 25 MB (free tier), 100 MB (dev tier)
    - Supported formats: flac, mp3, mp4, mpeg, mpga, m4a, ogg, wav, webm
    - Minimum length: 0.01 seconds (billed minimum: 10 seconds)
    """
    try:
        # Validate file
        validate_audio_file(file)
        
        # Validate model
        if model not in ["whisper-large-v3-turbo", "whisper-large-v3"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid model. Use 'whisper-large-v3-turbo' or 'whisper-large-v3'"
            )
        
        # Parse timestamp granularities
        granularities = None
        if timestamp_granularities and response_format == "verbose_json":
            granularities = [g.strip() for g in timestamp_granularities.split(',')]
            valid_granularities = {'word', 'segment'}
            if not all(g in valid_granularities for g in granularities):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid timestamp granularities. Use 'word' and/or 'segment'"
                )
        
        # Read file content
        file_content = await file.read()
        
        # Create a file-like object
        from io import BytesIO
        audio_file = BytesIO(file_content)
        
        # Transcribe audio
        result = await groq_service.transcribe_audio_async(
            file=audio_file,
            filename=file.filename,
            model=model,
            language=language,
            prompt=prompt,
            response_format=response_format,
            temperature=temperature,
            timestamp_granularities=granularities
        )
        
        # Format response based on format type
        if response_format == "text":
            return TranscriptionResponse(text=result.get("text", ""))
        elif response_format == "verbose_json":
            return TranscriptionResponse(
                text=result.get("text", ""),
                language=result.get("language"),
                duration=result.get("duration"),
                words=result.get("words"),
                segments=result.get("segments")
            )
        else:  # json
            return TranscriptionResponse(
                text=result.get("text", ""),
                language=result.get("language"),
                duration=result.get("duration")
            )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Transcription failed: {str(e)}"
        )


@router.post("/translate", response_model=TranslationResponse)
async def translate_audio(
    file: UploadFile = File(..., description="Audio file to translate to English"),
    model: str = Form(default="whisper-large-v3", description="Model: whisper-large-v3 (turbo not supported)"),
    prompt: Optional[str] = Form(default=None, description="Optional prompt to guide translation (max 224 tokens)"),
    response_format: Literal["json", "verbose_json", "text"] = Form(default="json", description="Output format"),
    temperature: float = Form(default=0.0, ge=0.0, le=1.0, description="Sampling temperature (0-1)")
):
    """
    Translate audio to English text using Groq's Whisper models
    
    **Note:** Translation always outputs English text, regardless of input language.
    
    **Supported Models:**
    - `whisper-large-v3`: High accuracy translation (turbo version not supported for translation)
    
    **Response Formats:**
    - `json`: Simple text output with duration
    - `verbose_json`: Includes additional metadata
    - `text`: Plain text response
    
    **Best Practices:**
    - Use prompts to guide style or specify unfamiliar words/names
    - Set temperature to 0 for consistent, deterministic results
    - Translation is optimized for non-English to English conversion
    
    **File Requirements:**
    - Max size: 25 MB (free tier), 100 MB (dev tier)
    - Supported formats: flac, mp3, mp4, mpeg, mpga, m4a, ogg, wav, webm
    - Minimum length: 0.01 seconds (billed minimum: 10 seconds)
    """
    try:
        # Validate file
        validate_audio_file(file)
        
        # Validate model (whisper-large-v3-turbo doesn't support translation)
        if model not in ["whisper-large-v3"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid model for translation. Use 'whisper-large-v3'"
            )
        
        # Read file content
        file_content = await file.read()
        
        # Create a file-like object
        from io import BytesIO
        audio_file = BytesIO(file_content)
        
        # Translate audio
        result = await groq_service.translate_audio_async(
            file=audio_file,
            filename=file.filename,
            model=model,
            prompt=prompt,
            response_format=response_format,
            temperature=temperature
        )
        
        # Format response
        if response_format == "text":
            return TranslationResponse(text=result.get("text", ""))
        else:
            return TranslationResponse(
                text=result.get("text", ""),
                duration=result.get("duration")
            )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Translation failed: {str(e)}"
        )


@router.get("/models")
async def list_speech_models():
    """
    List available speech-to-text models and their capabilities
    """
    return {
        "models": [
            {
                "id": "whisper-large-v3-turbo",
                "name": "Whisper Large V3 Turbo",
                "description": "Fast multilingual transcription with excellent price/performance",
                "supported_languages": "Multilingual",
                "transcription": True,
                "translation": False,
                "cost_per_hour": "$0.04",
                "real_time_speed_factor": 216,
                "word_error_rate": "12%"
            },
            {
                "id": "whisper-large-v3",
                "name": "Whisper Large V3",
                "description": "High accuracy multilingual transcription and translation",
                "supported_languages": "Multilingual",
                "transcription": True,
                "translation": True,
                "cost_per_hour": "$0.111",
                "real_time_speed_factor": 189,
                "word_error_rate": "10.3%"
            }
        ],
        "supported_formats": list(SUPPORTED_FORMATS),
        "max_file_size_mb": {
            "free_tier": MAX_FILE_SIZE_FREE / (1024 * 1024),
            "dev_tier": MAX_FILE_SIZE_DEV / (1024 * 1024)
        },
        "recommendations": {
            "error_sensitive_multilingual": "whisper-large-v3",
            "best_price_performance": "whisper-large-v3-turbo"
        }
    }


@router.get("/supported-languages")
async def list_supported_languages():
    """
    List commonly supported languages for transcription
    
    Note: Whisper models support 90+ languages. This list shows the most common ones.
    """
    return {
        "languages": [
            {"code": "en", "name": "English"},
            {"code": "es", "name": "Spanish"},
            {"code": "fr", "name": "French"},
            {"code": "de", "name": "German"},
            {"code": "it", "name": "Italian"},
            {"code": "pt", "name": "Portuguese"},
            {"code": "nl", "name": "Dutch"},
            {"code": "pl", "name": "Polish"},
            {"code": "ru", "name": "Russian"},
            {"code": "zh", "name": "Chinese"},
            {"code": "ja", "name": "Japanese"},
            {"code": "ko", "name": "Korean"},
            {"code": "ar", "name": "Arabic"},
            {"code": "hi", "name": "Hindi"},
            {"code": "tr", "name": "Turkish"}
        ],
        "note": "Whisper models support 90+ languages. For best results, specify the language code."
    }


# Text-to-Speech API
@router.post("/text-to-speech")
async def text_to_speech(request: TextToSpeechRequest = Body(...)):
    """
    Convert text to lifelike audio using Groq's text-to-speech API
    
    **Supported Models:**
    - `playai-tts`: High-quality TTS for English (19 voices available)
    - `playai-tts-arabic`: High-quality TTS for Arabic (4 voices available)
    
    **English Voices (playai-tts):**
    - Arista-PlayAI, Atlas-PlayAI, Basil-PlayAI, Briggs-PlayAI
    - Calum-PlayAI, Celeste-PlayAI, Cheyenne-PlayAI, Chip-PlayAI
    - Cillian-PlayAI, Deedee-PlayAI, Fritz-PlayAI, Gail-PlayAI
    - Indigo-PlayAI, Mamaw-PlayAI, Mason-PlayAI, Mikail-PlayAI
    - Mitch-PlayAI, Quinn-PlayAI, Thunder-PlayAI
    
    **Arabic Voices (playai-tts-arabic):**
    - Ahmad-PlayAI, Amira-PlayAI, Khalid-PlayAI, Nasser-PlayAI
    
    **Parameters:**
    - **text**: Input text to convert (max 10K characters)
    - **model**: TTS model to use
    - **voice**: Voice for audio generation
    - **response_format**: Audio format (currently only 'wav' supported)
    
    **Response:**
    Returns WAV audio file as binary data
    
    **Use Cases:**
    - Customer support agents
    - Game character voices
    - Audiobook narration
    - Accessibility features
    - Voice assistants
    """
    try:
        # Validate model
        if request.model not in ["playai-tts", "playai-tts-arabic"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid model. Use 'playai-tts' or 'playai-tts-arabic'"
            )
        
        # Validate voice based on model
        english_voices = [
            "Arista-PlayAI", "Atlas-PlayAI", "Basil-PlayAI", "Briggs-PlayAI",
            "Calum-PlayAI", "Celeste-PlayAI", "Cheyenne-PlayAI", "Chip-PlayAI",
            "Cillian-PlayAI", "Deedee-PlayAI", "Fritz-PlayAI", "Gail-PlayAI",
            "Indigo-PlayAI", "Mamaw-PlayAI", "Mason-PlayAI", "Mikail-PlayAI",
            "Mitch-PlayAI", "Quinn-PlayAI", "Thunder-PlayAI"
        ]
        
        arabic_voices = [
            "Ahmad-PlayAI", "Amira-PlayAI", "Khalid-PlayAI", "Nasser-PlayAI"
        ]
        
        if request.model == "playai-tts" and request.voice not in english_voices:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid voice for playai-tts. Choose from: {', '.join(english_voices)}"
            )
        
        if request.model == "playai-tts-arabic" and request.voice not in arabic_voices:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid voice for playai-tts-arabic. Choose from: {', '.join(arabic_voices)}"
            )
        
        # Validate response format
        if request.response_format != "wav":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Currently only 'wav' format is supported"
            )
        
        # Validate text length
        if len(request.text) > 10000:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Text exceeds maximum length of 10,000 characters"
            )
        
        if not request.text.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Text cannot be empty"
            )
        
        # Generate speech
        audio_content = await groq_service.text_to_speech_async(
            text=request.text,
            model=request.model,
            voice=request.voice,
            response_format=request.response_format
        )
        
        # Return audio file
        return Response(
            content=audio_content,
            media_type="audio/wav",
            headers={
                "Content-Disposition": f"attachment; filename=speech.{request.response_format}"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generating speech: {str(e)}"
        )


@router.get("/tts-voices")
async def list_tts_voices():
    """
    List all available text-to-speech voices for both English and Arabic models
    """
    return {
        "english": {
            "model": "playai-tts",
            "voices": [
                "Arista-PlayAI", "Atlas-PlayAI", "Basil-PlayAI", "Briggs-PlayAI",
                "Calum-PlayAI", "Celeste-PlayAI", "Cheyenne-PlayAI", "Chip-PlayAI",
                "Cillian-PlayAI", "Deedee-PlayAI", "Fritz-PlayAI", "Gail-PlayAI",
                "Indigo-PlayAI", "Mamaw-PlayAI", "Mason-PlayAI", "Mikail-PlayAI",
                "Mitch-PlayAI", "Quinn-PlayAI", "Thunder-PlayAI"
            ]
        },
        "arabic": {
            "model": "playai-tts-arabic",
            "voices": [
                "Ahmad-PlayAI", "Amira-PlayAI", "Khalid-PlayAI", "Nasser-PlayAI"
            ]
        },
        "note": "Experiment with different voices to find the best fit for your application"
    }
