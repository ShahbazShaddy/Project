from pydantic_settings import BaseSettings, SettingsConfigDict
import os
from pathlib import Path


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # Supabase Configuration
    supabase_url: str
    supabase_key: str
    database_url: str
    
    # Groq API Configuration
    groq_api_key: str
    
    # Application Configuration
    app_name: str = "Resume Analyzer Chatbot"
    app_version: str = "1.0.0"
    debug: bool = True
    
    # Security
    secret_key: str
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding='utf-8',
        case_sensitive=False,
        extra='ignore'
    )


def get_settings() -> Settings:
    """Get settings instance - always loads fresh from .env file, ignoring system environment variables"""
    # Read .env file directly to bypass system environment variables
    env_path = Path(__file__).parent.parent / '.env'
    
    env_dict = {}
    if env_path.exists():
        with open(env_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                # Skip comments and empty lines
                if line and not line.startswith('#'):
                    # Handle lines with = 
                    if '=' in line:
                        key, value = line.split('=', 1)
                        key = key.strip()
                        value = value.strip()
                        # Remove quotes if present
                        if value.startswith('"') and value.endswith('"'):
                            value = value[1:-1]
                        elif value.startswith("'") and value.endswith("'"):
                            value = value[1:-1]
                        env_dict[key.lower()] = value
    
    # Create settings with explicit values from .env file only
    return Settings(**env_dict)
