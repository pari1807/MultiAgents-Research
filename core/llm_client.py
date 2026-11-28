"""Single Microsoft Agent Framework client factory for xAI's OpenAI-compatible API."""

from __future__ import annotations

import json
import logging
from typing import TypeVar

from agent_framework import Agent
from agent_framework.openai import OpenAIChatClient
from openai import AsyncOpenAI
from pydantic import BaseModel, ValidationError

from config import Settings, get_settings
from core.exceptions import AgentOutputError, ConfigurationError

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)


class LLMClient:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()
        provider = self.settings.llm_provider.lower()
        config = {
            "xai": (self.settings.xai_api_key, self.settings.xai_base_url, self.settings.xai_model),
            "openai": (self.settings.openai_api_key, self.settings.openai_base_url or None,
                       self.settings.openai_model),
            "openai-compatible": (self.settings.compatible_api_key, self.settings.compatible_base_url,
                                  self.settings.compatible_model),
            "ollama": (self.settings.ollama_api_key or "ollama", self.settings.ollama_base_url,
                       self.settings.ollama_model),
        }.get(provider)
        if config is None:
            raise ConfigurationError("LLM_PROVIDER must be xai, openai, openai-compatible, or ollama")
        api_key, base_url, model = config
        if not api_key:
            raise ConfigurationError(f"API key is not configured for provider {provider}")
        if not model:
            raise ConfigurationError(f"Model is not configured for provider {provider}")
        if provider == "openai-compatible" and not base_url:
            raise ConfigurationError("COMPATIBLE_BASE_URL is required for openai-compatible")
        self.model = model
        self.provider = provider
        async_client = AsyncOpenAI(api_key=api_key, base_url=base_url,
            timeout=self.settings.llm_timeout_seconds, max_retries=self.settings.llm_retries)
        self.chat_client = OpenAIChatClient(
            model=model, api_key=api_key, base_url=base_url, async_client=async_client,
        )

    def create_agent(self, name: str, instructions: str) -> Agent:
        """Build a real, isolated Agent Framework agent with no tools by default."""
        return Agent(client=self.chat_client, name=name, instructions=instructions,
                     default_options={"temperature": self.settings.llm_temperature,
                                      "max_tokens": self.settings.llm_max_output_tokens})

    async def run_structured(self, agent: Agent, payload: dict | BaseModel,
                             output_model: type[T]) -> T:
        """Send JSON input through an agent and validate its entire JSON response."""
        data = payload.model_dump(mode="json") if isinstance(payload, BaseModel) else payload
        response = await agent.run(json.dumps(data, ensure_ascii=False))
        text = getattr(response, "text", None)
        if not text:
            raise AgentOutputError(f"{agent.name} returned an empty response")

        clean_text = text.strip()
        if clean_text.startswith("```"):
            lines = clean_text.splitlines()
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            clean_text = "\n".join(lines).strip()

        try:
            return output_model.model_validate_json(clean_text)
        except (ValidationError, ValueError) as exc:
            logger.warning("Agent returned invalid structured output", extra={"agent_name": agent.name})
            raise AgentOutputError(f"{agent.name} returned output that did not match {output_model.__name__}") from exc

