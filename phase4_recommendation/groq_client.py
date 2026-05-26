"""Groq API client wrapper (mockable for tests)."""

from __future__ import annotations

import os
from typing import Optional, Protocol

from phase4_recommendation.config import GroqConfig


class ChatClient(Protocol):
    def complete(self, messages: list[dict[str, str]], config: GroqConfig) -> str:
        """Return raw assistant message content."""


class GroqChatClient:
    """Production client using the official Groq SDK."""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("GROQ_API_KEY")
        if not self.api_key:
            raise ValueError(
                "GROQ_API_KEY is not set. Add it to your environment or .env file."
            )
        from groq import Groq

        self._client = Groq(api_key=self.api_key)

    def complete(self, messages: list[dict[str, str]], config: GroqConfig) -> str:
        response = self._client.chat.completions.create(
            model=config.groq_model,
            messages=messages,
            temperature=config.temperature,
            max_tokens=config.max_tokens,
        )
        return response.choices[0].message.content or ""


class MockChatClient:
    """Test double returning a fixed JSON string."""

    def __init__(self, response_text: str):
        self.response_text = response_text
        self.calls: list[list[dict[str, str]]] = []

    def complete(self, messages: list[dict[str, str]], config: GroqConfig) -> str:
        self.calls.append(messages)
        return self.response_text


def get_api_key() -> Optional[str]:
    """Read API key from environment (optionally via dotenv)."""
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except ImportError:
        pass
    return os.getenv("GROQ_API_KEY")
