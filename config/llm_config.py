"""Configuration for Ollama LLM integration"""

import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class OllamaConfig:
    """Configuration for Ollama LLM connection"""

    host: str = "localhost"
    port: int = 11434
    model: str = "llama3"
    timeout: int = 30  # seconds
    max_retries: int = 3
    retry_delay: int = 1  # seconds
    enable_fallback: bool = True

    @property
    def base_url(self) -> str:
        """Get the full base URL for Ollama API"""
        return f"http://{self.host}:{self.port}"

    @property
    def generate_endpoint(self) -> str:
        """Get the generate endpoint URL"""
        return f"{self.base_url}/api/generate"

    @property
    def health_endpoint(self) -> str:
        """Get the health check endpoint URL"""
        return f"{self.base_url}/api/tags"

    @classmethod
    def from_env(cls) -> "OllamaConfig":
        """Load configuration from environment variables"""
        return cls(
            host=os.getenv("OLLAMA_HOST", "localhost"),
            port=int(os.getenv("OLLAMA_PORT", 11434)),
            model=os.getenv("OLLAMA_MODEL", "mistral"),
            timeout=int(os.getenv("OLLAMA_TIMEOUT", 30)),
            max_retries=int(os.getenv("OLLAMA_MAX_RETRIES", 3)),
            retry_delay=int(os.getenv("OLLAMA_RETRY_DELAY", 1)),
            enable_fallback=os.getenv("OLLAMA_ENABLE_FALLBACK", "true").lower() == "true",
        )

    def validate(self) -> bool:
        """Validate configuration"""
        if self.port <= 0 or self.port > 65535:
            raise ValueError(f"Invalid port: {self.port}")
        if self.timeout <= 0:
            raise ValueError(f"Invalid timeout: {self.timeout}")
        if not self.model:
            raise ValueError("Model name cannot be empty")
        return True


# Global configuration instance
_config: Optional[OllamaConfig] = None


def get_config() -> OllamaConfig:
    """Get or initialize the global Ollama configuration"""
    global _config
    if _config is None:
        _config = OllamaConfig.from_env()
        _config.validate()
    return _config


def set_config(config: OllamaConfig) -> None:
    """Set the global Ollama configuration"""
    global _config
    config.validate()
    _config = config


def reset_config() -> None:
    """Reset configuration to None (for testing)"""
    global _config
    _config = None

