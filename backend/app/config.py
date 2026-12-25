"""
Application configuration using pydantic-settings.
Loads values from environment variables / .env file.
"""

from typing import List
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Central configuration for the Voice Civic Assistant backend."""

    # ── Application ──────────────────────────────────────────────
    APP_NAME: str = "Voice Civic Assistant"
    DEBUG: bool = False
    VERSION: str = "1.0.0"
    UPLOAD_DIR: str = "uploads"

    # ── Database ─────────────────────────────────────────────────
    MONGODB_URI: str = Field(
        default="mongodb://localhost:27017/voice_civic_assistant",
        description="MongoDB connection string",
    )

    # ── AI / Speech API Keys ─────────────────────────────────────
    OPENAI_API_KEY: str = Field(default="", description="OpenAI API key")
    AZURE_SPEECH_KEY: str = Field(default="", description="Azure Cognitive Services Speech key")
    AZURE_SPEECH_REGION: str = Field(default="eastus", description="Azure Speech region")
    ELEVENLABS_API_KEY: str = Field(default="", description="ElevenLabs TTS API key")

    # ── Supported Languages ──────────────────────────────────────
    SUPPORTED_LANGUAGES: List[str] = [
        "en",   # English
        "hi",   # Hindi
        "ta",   # Tamil
        "te",   # Telugu
        "kn",   # Kannada
        "ml",   # Malayalam
        "mr",   # Marathi
        "bn",   # Bengali
    ]

    # ── Demo Mode ────────────────────────────────────────────────
    DEMO_MODE: bool = Field(
        default=True,
        description="When True, use mock AI responses instead of live API calls",
    )

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": True,
    }


# Singleton instance – import this wherever config is needed.
settings = Settings()
