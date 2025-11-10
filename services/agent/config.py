
from pydantic_settings import BaseSettings
import os


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "postgresql://postgres:postgres@postgres:5432/webide"
    
    # Redis
    REDIS_URL: str = "redis://redis:6379/0"
    
    # OpenAI
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    
    # vLLM
    VLLM_API_BASE: str = "http://vllm:8000/v1"
    VLLM_MODEL: str = "deepseek-coder-6.7b-instruct"
    
    # Model routing
    MODEL_ROUTING_POLICY: str = "LOCAL_FIRST"  # LOCAL_FIRST, CLOUD_ONLY, LOCAL_ONLY
    
    # Sandbox
    SANDBOX_CONTAINER: str = "sandbox"
    SANDBOX_WORKSPACE: str = "/workspace"
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
