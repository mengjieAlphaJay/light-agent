"""Shared OpenAI-compatible LLM configuration helpers.

This module keeps environment loading and client construction outside concrete
agent classes so CLI adapters, parsers, and agents can use the same settings.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import httpx
from dotenv import load_dotenv
from openai import AsyncOpenAI

from light_agent.models.openai import OpenAIModel


@dataclass(frozen=True)
class LLMConfig:
    """OpenAI-compatible LLM settings."""

    model_id: str
    api_key: str
    base_url: str

    @classmethod
    def from_env(
        cls,
        *,
        default_model: str,
        model_id: str | None = None,
        api_key: str | None = None,
        base_url: str | None = None,
        env_files: Iterable[str | Path] | None = None,
        model_env_vars: tuple[str, ...] = ("OPENALEX_AGENT_MODEL", "OPENAI_MODEL"),
    ) -> "LLMConfig":
        """Load config from explicit overrides, env files, and environment."""
        if env_files is None:
            load_dotenv(override=False)
        else:
            for env_file in env_files:
                env_path = Path(env_file)
                if env_path.exists():
                    load_dotenv(env_path, override=False)

        resolved_api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not resolved_api_key:
            raise ValueError("OPENAI_API_KEY is not configured")

        resolved_base_url = (
            base_url
            or os.getenv("OPENAI_API_BASE_URL")
            or os.getenv("OPENAI_BASE_URL")
            or "https://api.openai.com/v1"
        )

        resolved_model_id = model_id
        if resolved_model_id is None:
            for env_var in model_env_vars:
                env_value = os.getenv(env_var)
                if env_value:
                    resolved_model_id = env_value
                    break

        return cls(
            model_id=resolved_model_id or default_model,
            api_key=resolved_api_key,
            base_url=resolved_base_url,
        )

    def to_public_dict(self) -> dict:
        """Return non-secret config fields for logging or CLI output."""
        return {
            "model_id": self.model_id,
            "base_url": self.base_url,
            "api_key": "set" if self.api_key else "missing",
        }


def create_openai_client(config: LLMConfig, *, trust_env: bool = True) -> AsyncOpenAI:
    """Create an AsyncOpenAI client from shared config."""
    http_client = httpx.AsyncClient(trust_env=trust_env)
    return AsyncOpenAI(
        api_key=config.api_key,
        base_url=config.base_url,
        http_client=http_client,
    )


def create_openai_model(
    config: LLMConfig,
    *,
    temperature: float = 0.7,
    max_tokens: int | None = None,
    trust_env: bool = True,
) -> OpenAIModel:
    """Create the Light Agent OpenAIModel from shared config."""
    http_client = httpx.AsyncClient(trust_env=trust_env)
    return OpenAIModel(
        model_id=config.model_id,
        api_key=config.api_key,
        base_url=config.base_url,
        temperature=temperature,
        max_tokens=max_tokens,
        http_client=http_client,
    )
