"""LLM service with retry logic and error handling."""
from typing import AsyncGenerator, Optional
from langchain_community.llms import Ollama
from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.outputs import LLMResult

from core.logging import get_logger
from core.exceptions import LLMError
from config import settings

logger = get_logger(__name__)


class StreamingCallbackHandler(BaseCallbackHandler):
    """Callback handler for streaming LLM responses."""
    
    def __init__(self):
        self.tokens = []
    
    def on_llm_new_token(self, token: str, **kwargs) -> None:
        """Called when a new token is generated."""
        self.tokens.append(token)
    
    def on_llm_end(self, response: LLMResult, **kwargs) -> None:
        """Called when LLM finishes."""
        pass


class LLMService:
    """Service for LLM operations with retry and error handling."""
    
    def __init__(self):
        self._llm: Optional[Ollama] = None
    
    @property
    def llm(self) -> Ollama:
        """Get LLM instance."""
        if not self._llm:
            self._llm = Ollama(
                model=settings.ollama_model,
                base_url=settings.ollama_base_url,
                temperature=settings.ollama_temperature,
                num_ctx=4096,  # Context window
            )
        return self._llm
    
    def stream(
        self,
        prompt: str,
        max_retries: int = 3,
        retry_delay: float = 1.0
    ) -> AsyncGenerator[str, None]:
        """Stream LLM response with retry logic."""
        for attempt in range(max_retries):
            try:
                callback = StreamingCallbackHandler()
                for chunk in self.llm.stream(prompt, callbacks=[callback]):
                    yield chunk
                return
            except Exception as e:
                logger.warning(
                    f"LLM stream attempt {attempt + 1} failed: {e}",
                    extra={"attempt": attempt + 1, "max_retries": max_retries}
                )
                if attempt == max_retries - 1:
                    raise LLMError(f"Failed to stream LLM response after {max_retries} attempts: {str(e)}")
                import time
                time.sleep(retry_delay * (attempt + 1))
    
    def invoke(
        self,
        prompt: str,
        max_retries: int = 3,
        retry_delay: float = 1.0
    ) -> str:
        """Invoke LLM with retry logic."""
        for attempt in range(max_retries):
            try:
                return self.llm.invoke(prompt)
            except Exception as e:
                logger.warning(
                    f"LLM invoke attempt {attempt + 1} failed: {e}",
                    extra={"attempt": attempt + 1, "max_retries": max_retries}
                )
                if attempt == max_retries - 1:
                    raise LLMError(f"Failed to invoke LLM after {max_retries} attempts: {str(e)}")
                import time
                time.sleep(retry_delay * (attempt + 1))
        raise LLMError("Failed to invoke LLM")


# Global instance
llm_service = LLMService()

