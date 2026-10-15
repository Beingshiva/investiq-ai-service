"""
LLM service — talks to Ollama (local Qwen model).

Ollama exposes a REST API at http://localhost:11434 by default.
We use /api/chat for conversation-style prompts.
"""
import httpx
import json
from typing import Optional
from app.config import settings


class LLMService:
    """Wraps calls to Ollama for chat completion."""

    def __init__(self, base_url: Optional[str] = None, model: Optional[str] = None):
        self.base_url = base_url or settings.ollama_base_url
        self.model = model or settings.ollama_model
        self.timeout = 120.0  # LLM responses can take a while on CPU

    def is_available(self) -> bool:
        """Quick health check for Ollama."""
        try:
            r = httpx.get(f"{self.base_url}/api/tags", timeout=5.0)
            return r.status_code == 200
        except Exception:
            return False

    def chat(self, system_prompt: str, user_prompt: str, temperature: float = 0.2) -> str:
        """
        Send a chat request to Ollama and return the assistant's reply.
        Low temperature for factual answers.
        """
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_ctx": 8192,   # larger context window (Qwen supports this)
            },
        }

        try:
            response = httpx.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=self.timeout,
            )
            response.raise_for_status()
            data = response.json()
            return data.get("message", {}).get("content", "").strip()
        except httpx.HTTPError as e:
            raise RuntimeError(f"Ollama request failed: {e}")