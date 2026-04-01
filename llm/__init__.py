"""LLM integration module for cyber defense agents"""

from llm.ollama_client import OllamaClient, get_ollama_client, reset_client, LLMResponse
from llm.adapters import (
    RedTeamAnalysisAdapter,
    BlueTeamAnalysisAdapter,
    JudgeAnalysisAdapter,
    DefenseEngineAnalysisAdapter
)

__all__ = [
    "OllamaClient",
    "get_ollama_client",
    "reset_client",
    "LLMResponse",
    "RedTeamAnalysisAdapter",
    "BlueTeamAnalysisAdapter",
    "JudgeAnalysisAdapter",
    "DefenseEngineAnalysisAdapter",
]

