"""LLM Provider Factory - Supports switching between Ollama and Azure OpenAI."""
from typing import Union, Optional
from langchain_core.language_models import BaseChatModel
from langchain_ollama import ChatOllama
from langchain_openai import AzureChatOpenAI
from app.config import settings
from app.core.logger import setup_logger

logger = setup_logger(__name__)


class LLMProvider:
    """Factory for creating LLM instances based on configuration."""
    
    @staticmethod
    def create_llm(
        temperature: float = 0.1,
        max_tokens: Optional[int] = 512,
        model_kwargs: Optional[dict] = None
    ) -> BaseChatModel:
        """
        Create an LLM instance based on LLM_PROVIDER setting.
        
        Args:
            temperature: Temperature for generation
            max_tokens: Maximum tokens to generate (None for no limit)
            model_kwargs: Additional model-specific kwargs
            
        Returns:
            BaseChatModel instance (ChatOllama or AzureChatOpenAI)
        """
        provider = settings.llm_provider.lower()
        model_kwargs = model_kwargs or {}
        
        if provider == "azure":
            return LLMProvider._create_azure_llm(
                temperature=temperature,
                max_tokens=max_tokens,
                **model_kwargs
            )
        elif provider == "ollama":
            return LLMProvider._create_ollama_llm(
                temperature=temperature,
                max_tokens=max_tokens,
                **model_kwargs
            )
        else:
            logger.warning(f"⚠️ Unknown LLM provider '{provider}', falling back to Ollama")
            return LLMProvider._create_ollama_llm(
                temperature=temperature,
                max_tokens=max_tokens,
                **model_kwargs
            )
    
    @staticmethod
    def _create_azure_llm(
        temperature: float = 0.1,
        max_tokens: Optional[int] = 512,
        **kwargs
    ) -> AzureChatOpenAI:
        """Create Azure OpenAI LLM instance."""
        # Validate required Azure OpenAI settings
        if not settings.azure_openai_api_key:
            raise ValueError(
                "Azure OpenAI API key is required. Set AZURE_OPENAI_API_KEY environment variable."
            )
        if not settings.azure_openai_endpoint:
            raise ValueError(
                "Azure OpenAI endpoint is required. Set AZURE_OPENAI_ENDPOINT environment variable."
            )
        if not settings.azure_openai_deployment_name:
            raise ValueError(
                "Azure OpenAI deployment name is required. Set AZURE_OPENAI_DEPLOYMENT_NAME environment variable."
            )
        
        logger.info(f"🔷 Initializing Azure OpenAI LLM")
        logger.info(f"   Endpoint: {settings.azure_openai_endpoint}")
        logger.info(f"   Deployment: {settings.azure_openai_deployment_name}")
        logger.info(f"   API Version: {settings.azure_openai_api_version}")
        if settings.azure_openai_model_name:
            logger.info(f"   Model: {settings.azure_openai_model_name}")
        
        return AzureChatOpenAI(
            azure_endpoint=settings.azure_openai_endpoint,
            azure_deployment=settings.azure_openai_deployment_name,
            api_key=settings.azure_openai_api_key,
            api_version=settings.azure_openai_api_version,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs
        )
    
    @staticmethod
    def _create_ollama_llm(
        temperature: float = 0.1,
        max_tokens: Optional[int] = 512,
        **kwargs
    ) -> ChatOllama:
        """Create Ollama LLM instance."""
        model = getattr(settings, 'ollama_model', 'llama3.1')
        base_url = settings.ollama_base_url
        
        logger.info(f"🦙 Initializing Ollama LLM")
        logger.info(f"   Model: {model}")
        logger.info(f"   Base URL: {base_url}")
        
        # Ollama-specific parameters
        ollama_kwargs = {
            "num_predict": max_tokens if max_tokens else 512,
            "num_ctx": kwargs.pop("num_ctx", 2048),  # Context window
        }
        ollama_kwargs.update(kwargs)
        
        return ChatOllama(
            model=model,
            base_url=base_url,
            temperature=temperature,
            **ollama_kwargs
        )
    
    @staticmethod
    def get_provider_name() -> str:
        """Get the current LLM provider name."""
        return settings.llm_provider.lower()
    
    @staticmethod
    def is_azure() -> bool:
        """Check if using Azure OpenAI."""
        return settings.llm_provider.lower() == "azure"
    
    @staticmethod
    def is_ollama() -> bool:
        """Check if using Ollama."""
        return settings.llm_provider.lower() == "ollama"

