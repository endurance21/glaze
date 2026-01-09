"""Configuration management using Pydantic settings."""
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from typing import Optional


class Settings(BaseSettings):
    """Application settings."""
    
    # App
    app_name: str = "Glaze AI Backend"
    app_version: str = "0.1.0"
    port: int = Field(default=8000, env="PORT")  # Azure Container Apps sets PORT automatically
    host: str = "0.0.0.0"
    
    # Pinecone
    pinecone_api_key: str
    pinecone_index_name: str = "rag-oss"
    pinecone_namespace: Optional[str] = None
    pinecone_host: Optional[str] = None  # For serverless indexes
    
    # API Base URL (for frontend)
    api_base_url: str = Field(default="", env="API_BASE_URL")  # If empty, will be auto-detected
    
    # Google Analytics (optional - for frontend config)
    ga_measurement_id: Optional[str] = Field(default=None, env="GA_MEASUREMENT_ID")
    
    # LLM Provider Selection
    llm_provider: str = Field(default="ollama", env="LLM_PROVIDER")  # "ollama" or "azure"
    
    # Embeddings (Ollama)
    ollama_base_url: str = "http://localhost:11434"
    ollama_embedding_model: str = Field(default="nomic-embed-text", env="OLLAMA_EMBEDDING_MODEL")
    ollama_model: str = Field(default="qwen2.5:0.5b", env="OLLAMA_MODEL")  # Ultra-lightweight and fast model (~0.3GB)
    
    # Azure OpenAI (when LLM_PROVIDER=azure)
    # Example: endpoint = "https://glaze.cognitiveservices.azure.com/"
    azure_openai_api_key: Optional[str] = Field(default=None, env="AZURE_OPENAI_API_KEY")
    azure_openai_endpoint: Optional[str] = Field(default=None, env="AZURE_OPENAI_ENDPOINT")
    azure_openai_deployment_name: Optional[str] = Field(default=None, env="AZURE_OPENAI_DEPLOYMENT_NAME")
    azure_openai_api_version: str = Field(default="2024-12-01-preview", env="AZURE_OPENAI_API_VERSION")
    azure_openai_model_name: Optional[str] = Field(default=None, env="AZURE_OPENAI_MODEL_NAME")
    
    # Web Search (Tavily)
    tavily_api_key: Optional[str] = None
    
    # Supabase PostgreSQL
    supabase_url: Optional[str] = Field(default=None, env="SUPABASE_URL")
    supabase_key: Optional[str] = Field(default=None, env="SUPABASE_KEY")
    supabase_service_role_key: Optional[str] = Field(default=None, env="SUPABASE_SERVICE_ROLE_KEY")
    auth_redirect_url: str = Field(default="http://localhost:5000/auth/callback", env="AUTH_REDIRECT_URL")
    
    # Document Processing
    chunk_size: int = 1000
    chunk_overlap: int = 200
    
    # CORS - stored as string, converted to list
    cors_origins_str: Optional[str] = None
    
    # Environment
    environment: str = Field(default="development", env="ENVIRONMENT")
    
    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.environment.lower() == "production"
    
    @property
    def cors_origins(self) -> list[str]:
        """Parse CORS origins from string or return defaults."""
        default = ["http://localhost:3000", "http://localhost:5000", "http://localhost:5173"]
        
        if not self.cors_origins_str:
            return default
        
        v = self.cors_origins_str.strip()
        if not v:
            return default
        
        # Try JSON first
        if v.startswith('['):
            import json
            try:
                return json.loads(v)
            except json.JSONDecodeError:
                pass
        
        # Fall back to comma-separated
        return [origin.strip() for origin in v.split(",") if origin.strip()]
    
    model_config = SettingsConfigDict(
        # .env file is optional - if it doesn't exist, use environment variables instead
        # Priority: 1) Environment variables, 2) .env file (if exists), 3) Defaults
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )


settings = Settings()

