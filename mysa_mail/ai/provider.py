"""AI provider abstraction — routes to Ollama (local) or cloud APIs.

The provider is chosen by the ``ai_provider`` setting:
- ``local`` → Ollama at ``http://localhost:11434`` (default)
- ``anthropic`` → Anthropic Messages API (requires key + consent)
- ``openai`` → OpenAI Chat Completions API (requires key + consent)
- ``disabled`` → returns fallback responses, no network calls

All cloud providers require ``ai_allow_cloud_inference=True`` and
a valid API key. If consent is missing, the request falls back to
local or returns a basic response.

Usage::

    from mysa_mail.ai.provider import get_ai_provider

    provider = get_ai_provider()
    result = await provider.complete(
        messages=[{"role": "user", "content": "..."}],
        max_tokens=512,
    )
    text = result["text"]  # str
"""

from __future__ import annotations

import hashlib
import json
import os
from abc import ABC, abstractmethod
from typing import Any

import httpx

from mysa_mail.config import get_settings
from mysa_mail.security.audit import AuditEventType, get_audit_logger
from mysa_mail.utils.logging import get_logger

logger = get_logger(__name__)

OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_DEFAULT_MODEL = os.environ.get("OLLAMA_MODEL", "llama3.2")


class AIResponse(dict):
    """Thin wrapper around the provider response dict.

    Always contains ``text`` (str) and ``model`` (str).
    """

    @property
    def text(self) -> str:
        return self["text"]

    @property
    def model(self) -> str:
        return self["model"]


class AIProvider(ABC):
    """Abstract base for AI providers."""

    @abstractmethod
    async def complete(
        self,
        messages: list[dict[str, str]],
        *,
        max_tokens: int = 512,
        temperature: float = 0.3,
        response_format: str | None = None,
    ) -> AIResponse:
        """Send a chat-completion request and return the response."""
        ...


class OllamaProvider(AIProvider):
    """Local Ollama provider — zero data egress.

    Talks to the Ollama HTTP API at ``localhost:11434/api/chat``.
    Requires Ollama to be running (``ollama serve``).
    """

    def __init__(self, base_url: str = OLLAMA_BASE_URL, model: str = OLLAMA_DEFAULT_MODEL) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(timeout=120.0)  # Ollama can be slow on CPU
        return self._client

    async def complete(
        self,
        messages: list[dict[str, str]],
        *,
        max_tokens: int = 512,
        temperature: float = 0.3,
        response_format: str | None = None,
    ) -> AIResponse:
        client = await self._get_client()
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "num_predict": max_tokens,
                "temperature": temperature,
            },
        }
        if response_format == "json":
            payload["format"] = "json"

        try:
            resp = await client.post(
                f"{self.base_url}/api/chat",
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()
            text = data.get("message", {}).get("content", "")
            return AIResponse(text=text, model=data.get("model", self.model))
        except httpx.ConnectError:
            logger.warning("Ollama not reachable — is `ollama serve` running?")
            return AIResponse(text="", model="ollama-unreachable")
        except Exception as e:
            logger.error("Ollama request failed", error=str(e))
            return AIResponse(text="", model="ollama-error")

    async def close(self) -> None:
        if self._client and not self._client.is_closed:
            await self._client.aclose()


class AnthropicProvider(AIProvider):
    """Anthropic Claude cloud provider."""

    def __init__(self, api_key: str, model: str = "claude-sonnet-4-20250514") -> None:
        self.api_key = api_key
        self.model = model
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(timeout=60.0)
        return self._client

    async def complete(
        self,
        messages: list[dict[str, str]],
        *,
        max_tokens: int = 512,
        temperature: float = 0.3,
        response_format: str | None = None,
    ) -> AIResponse:
        client = await self._get_client()

        # Prepend JSON instruction if response_format requested
        system_msg = ""
        if response_format == "json" and messages:
            system_msg = "Respond ONLY with valid JSON. No markdown, no commentary."

        try:
            resp = await client.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": self.api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json={
                    "model": self.model,
                    "max_tokens": max_tokens,
                    "system": system_msg or None,
                    "messages": messages,
                },
            )
            resp.raise_for_status()
            data = resp.json()
            text = data.get("content", [{}])[0].get("text", "")
            return AIResponse(text=text, model=data.get("model", self.model))
        except Exception as e:
            logger.error("Anthropic request failed", error=str(e))
            return AIResponse(text="", model="anthropic-error")

    async def close(self) -> None:
        if self._client and not self._client.is_closed:
            await self._client.aclose()


class OpenAIProvider(AIProvider):
    """OpenAI cloud provider."""

    def __init__(self, api_key: str, model: str = "gpt-4o-mini") -> None:
        self.api_key = api_key
        self.model = model
        self._client: httpx.AsyncClient | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(timeout=60.0)
        return self._client

    async def complete(
        self,
        messages: list[dict[str, str]],
        *,
        max_tokens: int = 512,
        temperature: float = 0.3,
        response_format: str | None = None,
    ) -> AIResponse:
        client = await self._get_client()

        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        if response_format == "json":
            payload["response_format"] = {"type": "json_object"}

        try:
            resp = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
            )
            resp.raise_for_status()
            data = resp.json()
            text = data["choices"][0]["message"]["content"]
            return AIResponse(text=text, model=data.get("model", self.model))
        except Exception as e:
            logger.error("OpenAI request failed", error=str(e))
            return AIResponse(text="", model="openai-error")

    async def close(self) -> None:
        if self._client and not self._client.is_closed:
            await self._client.aclose()


class DisabledProvider(AIProvider):
    """No-op provider — always returns empty text."""

    async def complete(
        self,
        messages: list[dict[str, str]],
        *,
        max_tokens: int = 512,
        temperature: float = 0.3,
        response_format: str | None = None,
    ) -> AIResponse:
        return AIResponse(text="", model="disabled")


# ── Audit wrapper ───────────────────────────────────────────────────────


class AuditedAIProvider(AIProvider):
    """Decorator that emits an ``AI_INFERENCE`` audit event per ``complete()`` call.

    Per ``HONKER_ARCHITECTURE_ADR.md`` §7.1, every AI inference (local OR cloud)
    must leave a tamper-evident audit row. We never log prompt or response
    content — only metadata (provider, cloud-flag, model, prompt hash,
    message count, token limits, response length, success).

    Audit emission is best-effort: if the audit subsystem is unavailable,
    we log a warning and return the result anyway. Refusing AI on audit
    failure would be a bigger UX regression than the rare missed row
    (and the in-memory log/structured-log line is a secondary trail).
    """

    def __init__(
        self,
        inner: AIProvider,
        *,
        provider_name: str,
        is_cloud: bool,
    ) -> None:
        self._inner = inner
        self._provider_name = provider_name
        self._is_cloud = is_cloud

    @property
    def inner(self) -> AIProvider:
        """The wrapped provider — escape hatch for tests and introspection."""
        return self._inner

    @property
    def provider_name(self) -> str:
        return self._provider_name

    @property
    def is_cloud(self) -> bool:
        return self._is_cloud

    @staticmethod
    def _hash_prompt(messages: list[dict[str, str]]) -> str:
        """SHA-256 hash of the prompt content, truncated to 16 hex chars.

        The hash lets investigators correlate repeated prompts without
        ever storing the prompt itself.
        """
        blob = json.dumps(
            [m.get("content", "") for m in messages],
            sort_keys=True,
        )
        return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]

    async def complete(
        self,
        messages: list[dict[str, str]],
        *,
        max_tokens: int = 512,
        temperature: float = 0.3,
        response_format: str | None = None,
    ) -> AIResponse:
        prompt_hash = self._hash_prompt(messages)

        result = await self._inner.complete(
            messages,
            max_tokens=max_tokens,
            temperature=temperature,
            response_format=response_format,
        )

        # Best-effort audit emission. Errors must NOT block AI calls.
        try:
            audit = get_audit_logger()
            await audit.log_event(
                event_type=AuditEventType.AI_INFERENCE,
                action=f"ai.complete via {self._provider_name}",
                resource_type="ai_completion",
                details={
                    "provider": self._provider_name,
                    "is_cloud": self._is_cloud,
                    "model": result.model,
                    "prompt_hash": prompt_hash,
                    "prompt_message_count": len(messages),
                    "max_tokens": max_tokens,
                    "temperature": temperature,
                    "response_format": response_format,
                    "response_length": len(result.text),
                },
                # "success" = we got non-empty output, OR the provider is
                # deliberately a no-op (DisabledProvider). Empty text from
                # a real provider indicates an error (handled inside the
                # provider; we surface it here for audit visibility).
                success=bool(result.text)
                or self._provider_name == "disabled",
            )
        except Exception as exc:  # noqa: BLE001 — audit must never crash AI
            logger.warning(
                "AI_INFERENCE audit emission failed",
                error=str(exc),
                provider=self._provider_name,
            )

        return result


async def emit_ai_inference_denied(
    *,
    requested_provider: str,
    reason: str,
) -> None:
    """Emit an ``AI_INFERENCE_DENIED`` event.

    Called from ``get_ai_provider()`` when a cloud provider was requested
    but consent is off (or key missing). Best-effort.
    """
    try:
        audit = get_audit_logger()
        await audit.log_event(
            event_type=AuditEventType.AI_INFERENCE_DENIED,
            action=f"cloud denial: {requested_provider}",
            resource_type="ai_provider_selection",
            details={
                "requested_provider": requested_provider,
                "reason": reason,
            },
            success=False,
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning(
            "AI_INFERENCE_DENIED audit emission failed",
            error=str(exc),
            requested=requested_provider,
        )


# ── Factory ─────────────────────────────────────────────────────────────

_provider: AIProvider | None = None


def get_ai_provider() -> AIProvider:
    """Get the configured AI provider singleton.

    Routes to the correct implementation based on ``settings.ai_provider``.
    Cloud providers require ``ai_allow_cloud_inference=True`` and a key.
    If consent is missing, falls back to local (Ollama).
    """
    global _provider
    if _provider is not None:
        return _provider

    settings = get_settings()
    requested = settings.ai_provider

    if requested == "disabled":
        logger.info("AI provider: disabled")
        _provider = AuditedAIProvider(
            DisabledProvider(),
            provider_name="disabled",
            is_cloud=False,
        )
        return _provider

    if requested == "local":
        logger.info("AI provider: Ollama (local)", model=OLLAMA_DEFAULT_MODEL)
        _provider = AuditedAIProvider(
            OllamaProvider(),
            provider_name="ollama",
            is_cloud=False,
        )
        return _provider

    # Cloud providers — consent gate.
    # Refusals emit AI_INFERENCE_DENIED; fall back to audited Ollama.
    if not settings.ai_allow_cloud_inference:
        logger.warning(
            f"AI provider set to {requested!r} but ai_allow_cloud_inference=False. "
            "Falling back to local (Ollama). Set AI_ALLOW_CLOUD_INFERENCE=true to opt in."
        )
        _schedule_denial_audit(
            requested_provider=requested,
            reason="ai_allow_cloud_inference is False",
        )
        _provider = AuditedAIProvider(
            OllamaProvider(),
            provider_name="ollama",
            is_cloud=False,
        )
        return _provider

    if requested == "anthropic":
        key = os.environ.get("ANTHROPIC_API_KEY", "")
        if not key:
            logger.warning("ANTHROPIC_API_KEY not set — falling back to local")
            _schedule_denial_audit(
                requested_provider="anthropic",
                reason="ANTHROPIC_API_KEY not set",
            )
            _provider = AuditedAIProvider(
                OllamaProvider(),
                provider_name="ollama",
                is_cloud=False,
            )
            return _provider
        logger.info("AI provider: Anthropic (cloud)")
        _provider = AuditedAIProvider(
            AnthropicProvider(api_key=key),
            provider_name="anthropic",
            is_cloud=True,
        )
        return _provider

    if requested == "openai":
        key = os.environ.get("OPENAI_API_KEY", "")
        if not key:
            logger.warning("OPENAI_API_KEY not set — falling back to local")
            _schedule_denial_audit(
                requested_provider="openai",
                reason="OPENAI_API_KEY not set",
            )
            _provider = AuditedAIProvider(
                OllamaProvider(),
                provider_name="ollama",
                is_cloud=False,
            )
            return _provider
        logger.info("AI provider: OpenAI (cloud)")
        _provider = AuditedAIProvider(
            OpenAIProvider(api_key=key),
            provider_name="openai",
            is_cloud=True,
        )
        return _provider

    # Unknown — fall back to local
    logger.warning(f"Unknown AI provider {requested!r} — falling back to local")
    _schedule_denial_audit(
        requested_provider=requested,
        reason="unknown provider",
    )
    _provider = AuditedAIProvider(
        OllamaProvider(),
        provider_name="ollama",
        is_cloud=False,
    )
    return _provider


def _schedule_denial_audit(*, requested_provider: str, reason: str) -> None:
    """Fire-and-forget an ``AI_INFERENCE_DENIED`` event.

    ``get_ai_provider`` is synchronous (called from anywhere), so we can't
    ``await``. If there's a running event loop, schedule the coroutine; if
    not (sync import-time call), drop it — the structured-log warning above
    is the secondary trail and these denials are also rare.
    """
    import asyncio

    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return  # no loop — synchronous context, skip audit emission
    loop.create_task(
        emit_ai_inference_denied(
            requested_provider=requested_provider,
            reason=reason,
        )
    )


def reset_ai_provider() -> None:
    """Reset the singleton (for tests)."""
    global _provider
    _provider = None
