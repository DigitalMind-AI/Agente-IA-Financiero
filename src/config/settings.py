# -*- coding: utf-8 -*-
"""
Configuration module for Financial AI Assistant.

Loads all configuration from environment variables.
Never hardcode sensitive information.
"""

import os
from typing import Optional
from dotenv import load_dotenv

# Load .env file at module import time
load_dotenv()


class Settings:
    """
    Application settings loaded from environment variables.
    
    Attributes:
        OPENAI_API_KEY: OpenAI API key for LLM operations (required)
        OPENAI_MODEL: Model name (default: gpt-4o-mini)
        HISTORICAL_DB_URI: PostgreSQL URI for historical data (optional)
        CHECKPOINT_DB_URI: PostgreSQL URI for LangGraph checkpoints (optional)
        LOG_LEVEL: Logging level (default: INFO)
        STREAMLIT_THEME: Streamlit theme (light/dark)
    """

    # === OpenAI Configuration ===
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    OPENAI_TEMPERATURE: float = float(os.getenv("OPENAI_TEMPERATURE", "0"))

    # === Database Configuration ===
    HISTORICAL_DB_URI: Optional[str] = os.getenv("HISTORICAL_DB_URI")
    CHECKPOINT_DB_URI: Optional[str] = os.getenv("CHECKPOINT_DB_URI")

    # === Logging Configuration ===
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    # === Streamlit Configuration ===
    STREAMLIT_THEME: str = os.getenv("STREAMLIT_THEME", "dark")

    @classmethod
    def validate(cls) -> bool:
        """
        Validate that all required settings are configured.
        
        Returns:
            bool: True if valid, False otherwise
            
        Raises:
            ValueError: If required settings are missing
        """
        if not cls.OPENAI_API_KEY:
            raise ValueError(
                "OPENAI_API_KEY not configured. "
                "Please set it in your .env file or environment."
            )
        return True

    @classmethod
    def is_production(cls) -> bool:
        """Check if running in production mode."""
        return os.getenv("ENVIRONMENT", "development") == "production"


# Create singleton instance
settings = Settings()
