from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List
from pathlib import Path
import tempfile

# Resolve .env from the project root (two levels up from app/config/)
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
_ENV_FILE = _PROJECT_ROOT / ".env"


class Settings(BaseSettings):
    # Security
    ignored_directories: List[str] = [
        ".git", "node_modules", "dist", "build", "coverage", 
        "venv", ".venv", "__pycache__", ".cache", ".next", ".idea", ".vscode"
    ]
    max_repo_size_mb: int = 500
    max_file_size_mb: int = 10
    binary_extensions: List[str] = [
        ".exe", ".dll", ".so", ".dylib", ".bin", ".dat", ".db", ".sqlite",
        ".jpg", ".jpeg", ".png", ".gif", ".ico", ".webp", ".pdf", ".mp4", ".zip", ".tar", ".gz"
    ]

    # Paths
    temp_directory: str = tempfile.gettempdir()

    # Logging
    log_level: str = "INFO"

    # --- Phase 2 Additions ---
    # LLM Provider
    llm_provider: str = "ollama"
    ollama_model: str = "qwen2.5-coder:7b"
    ollama_base_url: str = "http://127.0.0.1:11434"
    temperature: float = 0.0
    max_tokens: int = 1536

    # Agent Settings
    agent_max_iterations: int = 5
    agent_timeout_seconds: int = 120
    parallel_execution: bool = True
    max_parallel_agents: int = 2

    # --- Phase 3 Additions ---
    # Reviewer
    max_reviewer_iterations: int = 1
    min_confidence_threshold: float = 0.0
    evidence_required: bool = False

    # Synthesizer
    enable_mermaid_diagrams: bool = True
    default_onboarding_role: str = "Full Stack Developer"

    # --- Phase 5: Chat ---
    chat_cache_dir: str = ".repolens_cache/chat_sessions"
    chat_memory_window_size: int = 20
    chat_session_max_age_hours: int = 48
    max_knowledge_fragments: int = 5
    enable_reinvestigation: bool = True

    model_config = SettingsConfigDict(env_file=str(_ENV_FILE), env_prefix="REPOLENS_")

settings = Settings()

