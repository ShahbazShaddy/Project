from groq import Groq, AsyncGroq
from app.config import get_settings
from typing import List, Dict, AsyncGenerator, Optional, BinaryIO, Literal
import json

# Updated to load settings dynamically


class GroqService:
    """Service for interacting with Groq API - always fetches fresh API key from .env"""
    
    def __init__(self):
        self.model = "llama-3.3-70b-versatile"
    
    @property
    def client(self) -> Groq:
        """Get Groq client with fresh API key from environment"""
        settings = get_settings()
        return Groq(api_key=settings.groq_api_key)
    
    @property
    def async_client(self) -> AsyncGroq:
        """Get async Groq client with fresh API key from environment"""
        settings = get_settings()
        return AsyncGroq(api_key=settings.groq_api_key)
        
    def create_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 2048,
        stop: Optional[str] = None
    ) -> str:
        """
        Create a synchronous chat completion
        
        Args:
            messages: List of message dictionaries with 'role' and 'content'
            temperature: Controls randomness (0-1)
            max_tokens: Maximum tokens to generate
            stop: Optional stop sequence
            
        Returns:
            Generated response text
        """
        chat_completion = self.client.chat.completions.create(
            messages=messages,
            model=self.model,
            temperature=temperature,
            max_completion_tokens=max_tokens,
            stop=stop,
            stream=False
        )
        
        return chat_completion.choices[0].message.content
    
    def create_streaming_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 2048
    ):
        """
        Create a streaming chat completion
        
        Args:
            messages: List of message dictionaries with 'role' and 'content'
            temperature: Controls randomness (0-1)
            max_tokens: Maximum tokens to generate
            
        Yields:
            Streaming response chunks
        """
        stream = self.client.chat.completions.create(
            messages=messages,
            model=self.model,
            temperature=temperature,
            max_completion_tokens=max_tokens,
            stream=True
        )
        
        for chunk in stream:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
    
    async def create_async_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 2048,
        stop: Optional[str] = None
    ) -> str:
        """
        Create an asynchronous chat completion
        
        Args:
            messages: List of message dictionaries with 'role' and 'content'
            temperature: Controls randomness (0-1)
            max_tokens: Maximum tokens to generate
            stop: Optional stop sequence
            
        Returns:
            Generated response text
        """
        chat_completion = await self.async_client.chat.completions.create(
            messages=messages,
            model=self.model,
            temperature=temperature,
            max_completion_tokens=max_tokens,
            stop=stop,
            stream=False
        )
        
        return chat_completion.choices[0].message.content
    
    async def create_async_streaming_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 2048
    ) -> AsyncGenerator[str, None]:
        """
        Create an asynchronous streaming chat completion
        
        Args:
            messages: List of message dictionaries with 'role' and 'content'
            temperature: Controls randomness (0-1)
            max_tokens: Maximum tokens to generate
            
        Yields:
            Streaming response chunks
        """
        stream = await self.async_client.chat.completions.create(
            messages=messages,
            model=self.model,
            temperature=temperature,
            max_completion_tokens=max_tokens,
            stream=True
        )
        
        async for chunk in stream:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
    
    def transcribe_audio(
        self,
        file: BinaryIO,
        filename: str,
        model: str = "whisper-large-v3-turbo",
        language: Optional[str] = None,
        prompt: Optional[str] = None,
        response_format: Literal["json", "verbose_json", "text"] = "json",
        temperature: float = 0.0,
        timestamp_granularities: Optional[List[Literal["word", "segment"]]] = None
    ) -> Dict:
        """
        Transcribe audio file to text
        
        Args:
            file: Audio file object (binary)
            filename: Name of the audio file
            model: Model to use (whisper-large-v3-turbo or whisper-large-v3)
            language: Language of the audio (ISO-639-1 format, e.g., 'en', 'es')
            prompt: Optional prompt to guide the model's style (max 224 tokens)
            response_format: Output format (json, verbose_json, text)
            temperature: Sampling temperature (0-1), recommended 0 for transcriptions
            timestamp_granularities: List of timestamp granularities (word, segment)
            
        Returns:
            Transcription result
        """
        kwargs = {
            "file": (filename, file),
            "model": model,
            "response_format": response_format,
            "temperature": temperature
        }
        
        if language:
            kwargs["language"] = language
        if prompt:
            kwargs["prompt"] = prompt
        if timestamp_granularities and response_format == "verbose_json":
            kwargs["timestamp_granularities"] = timestamp_granularities
            
        transcription = self.client.audio.transcriptions.create(**kwargs)
        
        # Convert to dict for consistent handling
        if response_format == "text":
            return {"text": transcription}
        elif isinstance(transcription, str):
            return {"text": transcription}
        else:
            return json.loads(transcription.model_dump_json())
    
    async def transcribe_audio_async(
        self,
        file: BinaryIO,
        filename: str,
        model: str = "whisper-large-v3-turbo",
        language: Optional[str] = None,
        prompt: Optional[str] = None,
        response_format: Literal["json", "verbose_json", "text"] = "json",
        temperature: float = 0.0,
        timestamp_granularities: Optional[List[Literal["word", "segment"]]] = None
    ) -> Dict:
        """
        Asynchronously transcribe audio file to text
        
        Args:
            file: Audio file object (binary)
            filename: Name of the audio file
            model: Model to use (whisper-large-v3-turbo or whisper-large-v3)
            language: Language of the audio (ISO-639-1 format, e.g., 'en', 'es')
            prompt: Optional prompt to guide the model's style (max 224 tokens)
            response_format: Output format (json, verbose_json, text)
            temperature: Sampling temperature (0-1), recommended 0 for transcriptions
            timestamp_granularities: List of timestamp granularities (word, segment)
            
        Returns:
            Transcription result
        """
        kwargs = {
            "file": (filename, file),
            "model": model,
            "response_format": response_format,
            "temperature": temperature
        }
        
        if language:
            kwargs["language"] = language
        if prompt:
            kwargs["prompt"] = prompt
        if timestamp_granularities and response_format == "verbose_json":
            kwargs["timestamp_granularities"] = timestamp_granularities
            
        transcription = await self.async_client.audio.transcriptions.create(**kwargs)
        
        # Convert to dict for consistent handling
        if response_format == "text":
            return {"text": transcription}
        elif isinstance(transcription, str):
            return {"text": transcription}
        else:
            return json.loads(transcription.model_dump_json())
    
    def translate_audio(
        self,
        file: BinaryIO,
        filename: str,
        model: str = "whisper-large-v3",
        prompt: Optional[str] = None,
        response_format: Literal["json", "verbose_json", "text"] = "json",
        temperature: float = 0.0
    ) -> Dict:
        """
        Translate audio file to English text
        
        Args:
            file: Audio file object (binary)
            filename: Name of the audio file
            model: Model to use (whisper-large-v3 or whisper-large-v3-turbo)
            prompt: Optional prompt to guide the model's style (max 224 tokens)
            response_format: Output format (json, verbose_json, text)
            temperature: Sampling temperature (0-1), recommended 0 for translations
            
        Returns:
            Translation result
        """
        kwargs = {
            "file": (filename, file),
            "model": model,
            "response_format": response_format,
            "temperature": temperature,
            "language": "en"  # Translations only support English
        }
        
        if prompt:
            kwargs["prompt"] = prompt
            
        translation = self.client.audio.translations.create(**kwargs)
        
        # Convert to dict for consistent handling
        if response_format == "text":
            return {"text": translation}
        elif isinstance(translation, str):
            return {"text": translation}
        else:
            return json.loads(translation.model_dump_json())
    
    async def translate_audio_async(
        self,
        file: BinaryIO,
        filename: str,
        model: str = "whisper-large-v3",
        prompt: Optional[str] = None,
        response_format: Literal["json", "verbose_json", "text"] = "json",
        temperature: float = 0.0
    ) -> Dict:
        """
        Asynchronously translate audio file to English text
        
        Args:
            file: Audio file object (binary)
            filename: Name of the audio file
            model: Model to use (whisper-large-v3 or whisper-large-v3-turbo)
            prompt: Optional prompt to guide the model's style (max 224 tokens)
            response_format: Output format (json, verbose_json, text)
            temperature: Sampling temperature (0-1), recommended 0 for translations
            
        Returns:
            Translation result
        """
        kwargs = {
            "file": (filename, file),
            "model": model,
            "response_format": response_format,
            "temperature": temperature,
            "language": "en"  # Translations only support English
        }
        
        if prompt:
            kwargs["prompt"] = prompt
            
        translation = await self.async_client.audio.translations.create(**kwargs)
        
        # Convert to dict for consistent handling
        if response_format == "text":
            return {"text": translation}
        elif isinstance(translation, str):
            return {"text": translation}
        else:
            return json.loads(translation.model_dump_json())
    
    def text_to_speech(
        self,
        text: str,
        model: str = "playai-tts",
        voice: str = "Fritz-PlayAI",
        response_format: str = "wav"
    ) -> bytes:
        """
        Convert text to speech audio
        
        Args:
            text: Text to convert to speech (max 10K characters)
            model: Model to use (playai-tts for English, playai-tts-arabic for Arabic)
            voice: Voice to use for generation
            response_format: Output format (currently only wav supported)
            
        Returns:
            Audio bytes
        """
        response = self.client.audio.speech.create(
            model=model,
            voice=voice,
            input=text,
            response_format=response_format
        )
        
        # Read the response content
        return response.read()
    
    async def text_to_speech_async(
        self,
        text: str,
        model: str = "playai-tts",
        voice: str = "Fritz-PlayAI",
        response_format: str = "wav"
    ) -> bytes:
        """
        Asynchronously convert text to speech audio
        
        Args:
            text: Text to convert to speech (max 10K characters)
            model: Model to use (playai-tts for English, playai-tts-arabic for Arabic)
            voice: Voice to use for generation
            response_format: Output format (currently only wav supported)
            
        Returns:
            Audio bytes
        """
        response = await self.async_client.audio.speech.create(
            model=model,
            voice=voice,
            input=text,
            response_format=response_format
        )
        
        # Read the async response content as bytes
        audio_bytes = b""
        async for chunk in response.iter_bytes():
            audio_bytes += chunk
        return audio_bytes


class ResumeAnalyzerService:
    """Service for resume analysis using Groq"""
    
    def __init__(self):
        self.groq_service = GroqService()
        
    def get_system_prompt(self) -> str:
        """Get the system prompt for resume analysis"""
        return """You are an expert resume analyzer and career coach. Your role is to:
1. Analyze resumes and provide constructive feedback
2. Suggest specific improvements for formatting, content, and keywords
3. Provide interview preparation tips based on the candidate's background
4. Offer advice on highlighting strengths and addressing weaknesses
5. Suggest relevant skills to add based on the candidate's experience

Be professional, encouraging, and specific in your recommendations."""
    
    async def analyze_resume(self, resume_content: str) -> str:
        """
        Analyze a resume and provide comprehensive feedback
        
        Args:
            resume_content: The text content of the resume
            
        Returns:
            Analysis and recommendations
        """
        messages = [
            {
                "role": "system",
                "content": self.get_system_prompt()
            },
            {
                "role": "user",
                "content": f"""Please analyze this resume and provide:
1. Overall assessment
2. Strengths
3. Areas for improvement
4. Specific recommendations for each section
5. Keywords to add for ATS optimization

Resume content:
{resume_content}"""
            }
        ]
        
        return await self.groq_service.create_async_completion(
            messages=messages,
            temperature=0.7,
            max_tokens=2048
        )
    
    async def get_interview_tips(self, resume_content: str, job_role: Optional[str] = None) -> str:
        """
        Get interview preparation tips based on resume
        
        Args:
            resume_content: The text content of the resume
            job_role: Optional target job role
            
        Returns:
            Interview preparation tips
        """
        job_context = f" for a {job_role} position" if job_role else ""
        
        messages = [
            {
                "role": "system",
                "content": self.get_system_prompt()
            },
            {
                "role": "user",
                "content": f"""Based on this resume, provide interview preparation tips{job_context}:
1. Key strengths to highlight in interviews
2. Potential questions based on the experience
3. How to explain career transitions or gaps
4. Technical questions to prepare for
5. Behavioral questions relevant to the background

Resume content:
{resume_content}"""
            }
        ]
        
        return await self.groq_service.create_async_completion(
            messages=messages,
            temperature=0.7,
            max_tokens=2048
        )
    
    async def suggest_improvements(self, resume_content: str, section: Optional[str] = None) -> str:
        """
        Suggest specific improvements for resume
        
        Args:
            resume_content: The text content of the resume
            section: Optional specific section to focus on
            
        Returns:
            Improvement suggestions
        """
        section_context = f" particularly for the {section} section" if section else ""
        
        messages = [
            {
                "role": "system",
                "content": self.get_system_prompt()
            },
            {
                "role": "user",
                "content": f"""Suggest specific improvements for this resume{section_context}:
1. Better ways to phrase accomplishments
2. Quantifiable metrics to add
3. Action verbs to use
4. Formatting improvements
5. Content to remove or restructure

Resume content:
{resume_content}"""
            }
        ]
        
        return await self.groq_service.create_async_completion(
            messages=messages,
            temperature=0.7,
            max_tokens=2048
        )


# Singleton instances
groq_service = GroqService()
resume_analyzer_service = ResumeAnalyzerService()
