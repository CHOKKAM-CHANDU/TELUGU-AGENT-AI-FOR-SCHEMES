"""
TeluGuard Configuration Settings
"""

from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Application
    APP_NAME: str = "TeluGuard"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    
    # Paths
    BASE_DIR: Path = Path(__file__).parent.parent
    DATA_DIR: Path = BASE_DIR / "data"
    RAW_DATA_DIR: Path = DATA_DIR / "raw"
    PROCESSED_DATA_DIR: Path = DATA_DIR / "processed"
    CHROMA_DB_DIR: Path = DATA_DIR / "chroma_db"
    
    # Groq API Settings (Free Cloud LLM)
    GROQ_API_KEY: str = ""  # Set in .env file
    LLM_MODEL: str = "llama-3.1-8b-instant"  # Fast Groq model
    LLM_TEMPERATURE: float = 0.3
    LLM_MAX_TOKENS: int = 512
    
    # Embedding Model
    EMBEDDING_MODEL: str = "paraphrase-multilingual-MiniLM-L12-v2"
    
    # Verifier Model
    VERIFIER_MODEL: str = "cross-encoder/nli-deberta-v3-small"
    
    # RAG Settings
    RAG_TOP_K: int = 3
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 50
    
    # Verification Thresholds
    VERIFICATION_THRESHOLD: float = 0.7
    CONFIDENCE_THRESHOLD: float = 0.5
    
    class Config:
        env_file = ".env"
        extra = "ignore"


# Global settings instance
settings = Settings()

# Ensure directories exist
settings.DATA_DIR.mkdir(parents=True, exist_ok=True)
settings.RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)
settings.PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
settings.CHROMA_DB_DIR.mkdir(parents=True, exist_ok=True)
