import os


class Settings:
    app_name: str = os.getenv("APP_NAME", "Finance Copilot API")
    env: str = os.getenv("ENV", "dev")
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./finance_copilot.db")
    embedding_dim: int = int(os.getenv("EMBEDDING_DIM", "64"))
    enable_llm_tool_calling: bool = os.getenv("ENABLE_LLM_TOOL_CALLING", "false").lower() == "true"
    llm_provider: str = os.getenv("LLM_PROVIDER", "openai")
    llm_model: str = os.getenv("LLM_MODEL", "gpt-4.1-mini")
    llm_api_key: str = os.getenv("LLM_API_KEY", "")
    llm_base_url: str = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")
    llm_timeout_seconds: int = int(os.getenv("LLM_TIMEOUT_SECONDS", "30"))


settings = Settings()
