from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # LLM
    LLM_BASE_URL: str = "https://router.huggingface.co/v1"
    LLM_MODEL: str = "meta-llama/Llama-3.3-70B-Instruct"
    LLM_API_KEY: str = ""

    # Embeddings
    EMBEDDING_BASE_URL: str = "https://router.huggingface.co/hf-inference"
    EMBEDDING_MODEL: str = "BAAI/bge-small-en-v1.5"
    EMBEDDING_API_KEY: str = ""
    EMBEDDING_DIMENSIONS: int = 384

    # Search
    TAVILY_API_KEY: str = ""

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://researchos:researchos@localhost:5432/researchos"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # App
    APP_ENV: str = "development"
    CORS_ORIGINS: str = "http://localhost:3001"
    MAX_CONCURRENT_RESEARCHERS: int = 5
    MAX_SOURCES_PER_TASK: int = 8

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",")]


settings = Settings()
