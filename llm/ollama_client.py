"""Async Ollama LLM client with retry logic and health checks"""

import asyncio
import json
import logging
from typing import Optional, Dict, Any, Callable
from dataclasses import dataclass

try:
    import httpx
    HAS_HTTPX = True
except ImportError:
    HAS_HTTPX = False

from config.llm_config import get_config, OllamaConfig

logger = logging.getLogger(__name__)


@dataclass
class LLMResponse:
    """Response from LLM"""
    text: str
    model: str
    done: bool
    context: Optional[list] = None

    def try_parse_json(self) -> Optional[Dict[str, Any]]:
        """Try to parse response as JSON"""
        try:
            return json.loads(self.text)
        except json.JSONDecodeError:
            return None


class OllamaClient:
    """Async client for Ollama LLM"""

    def __init__(self, config: Optional[OllamaConfig] = None):
        """Initialize Ollama client

        Args:
            config: OllamaConfig instance. If None, uses global config.
        """
        self.config = config or get_config()
        self.health_cache: Optional[bool] = None
        self.health_check_callback: Optional[Callable[[bool], None]] = None

        if not HAS_HTTPX:
            logger.warning("httpx not installed. LLM features disabled. Install with: pip install httpx")

    async def health_check(self, force: bool = False) -> bool:
        """Check if Ollama service is healthy and accessible

        Args:
            force: Force health check even if cached

        Returns:
            True if Ollama is accessible and ready
        """
        if self.health_cache is not None and not force:
            return self.health_cache

        if not HAS_HTTPX:
            logger.warning("httpx not available - assuming Ollama unavailable")
            self.health_cache = False
            return False

        try:
            async with httpx.AsyncClient(timeout=self.config.timeout) as client:
                response = await client.get(
                    self.config.health_endpoint,
                    timeout=self.config.timeout
                )
                self.health_cache = response.status_code == 200
                logger.debug(f"Ollama health check: {self.health_cache}")

                if self.health_check_callback:
                    self.health_check_callback(self.health_cache)

                return self.health_cache
        except Exception as e:
            logger.warning(f"Ollama health check failed: {e}")
            self.health_cache = False

            if self.health_check_callback:
                self.health_check_callback(False)

            return False

    async def generate(
        self,
        prompt: str,
        max_tokens: int = 500,
        temperature: float = 0.7,
        retry_count: int = 0
    ) -> Optional[LLMResponse]:
        """Generate text using Ollama

        Args:
            prompt: Input prompt
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            retry_count: Current retry count (internal)

        Returns:
            LLMResponse if successful, None on failure
        """
        if not HAS_HTTPX:
            logger.warning("httpx not available - LLM generation skipped")
            return None

        # Health check first
        is_healthy = await self.health_check()
        if not is_healthy:
            logger.warning("Ollama service not available")
            return None

        try:
            async with httpx.AsyncClient(timeout=self.config.timeout) as client:
                payload = {
                    "model": self.config.model,
                    "prompt": prompt,
                    "stream": False,
                    "temperature": temperature,
                }

                response = await client.post(
                    self.config.generate_endpoint,
                    json=payload,
                    timeout=self.config.timeout
                )

                if response.status_code != 200:
                    logger.error(f"Ollama API error: {response.status_code}")
                    return None

                data = response.json()

                return LLMResponse(
                    text=data.get("response", ""),
                    model=data.get("model", self.config.model),
                    done=data.get("done", True),
                    context=data.get("context")
                )

        except asyncio.TimeoutError:
            logger.warning(f"Ollama request timeout (attempt {retry_count + 1}/{self.config.max_retries})")

            if retry_count < self.config.max_retries - 1:
                await asyncio.sleep(self.config.retry_delay)
                return await self.generate(
                    prompt,
                    max_tokens=max_tokens,
                    temperature=temperature,
                    retry_count=retry_count + 1
                )
            return None

        except Exception as e:
            logger.error(f"Ollama generation error: {e}")

            if retry_count < self.config.max_retries - 1:
                await asyncio.sleep(self.config.retry_delay)
                return await self.generate(
                    prompt,
                    max_tokens=max_tokens,
                    temperature=temperature,
                    retry_count=retry_count + 1
                )
            return None

    def set_health_check_callback(self, callback: Callable[[bool], None]) -> None:
        """Set callback to be called when health status changes

        Args:
            callback: Function(is_healthy: bool) to call
        """
        self.health_check_callback = callback

    def invalidate_health_cache(self) -> None:
        """Invalidate cached health status to force next check"""
        self.health_cache = None


# Singleton instance
_client: Optional[OllamaClient] = None


def get_ollama_client(config: Optional[OllamaConfig] = None) -> OllamaClient:
    """Get or create the global Ollama client

    Args:
        config: Optional OllamaConfig to use

    Returns:
        OllamaClient instance
    """
    global _client
    if _client is None:
        _client = OllamaClient(config)
    return _client


def reset_client() -> None:
    """Reset client instance (for testing)"""
    global _client
    _client = None

