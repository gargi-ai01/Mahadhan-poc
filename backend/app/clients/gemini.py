"""
Module: app.clients.gemini
Purpose: Gemini generateContent client with timeout, retry, and metadata logging.
"""
from __future__ import annotations

import logging
import random
import time
from dataclasses import dataclass
from typing import Any
from urllib.parse import quote

import httpx

from app.core.config import Settings
from app.core.errors import UpstreamError

logger = logging.getLogger(__name__)

_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"
_RETRYABLE_STATUS = {408, 429, 500, 502, 503, 504}
_BACKOFF_MIN_SECONDS = 2.0
_BACKOFF_MAX_SECONDS = 10.0


@dataclass(frozen=True)
class GeminiReply:
    text: str
    model: str
    latency_ms: int


class GeminiClient:
    """Calls one Gemini model. Synchronous: request handlers run in FastAPI's
    threadpool, so blocking here does not stall the event loop."""

    def __init__(self, settings: Settings) -> None:
        self._api_key = settings.gemini_api_key
        self._model = settings.gemini_model
        self._timeout = settings.gemini_timeout_seconds
        self._max_attempts = max(1, settings.gemini_max_attempts)

    def generate_json(
        self, *, system_instruction: str, contents: list[dict[str, Any]]
    ) -> GeminiReply:
        url = f"{_BASE_URL}/{quote(self._model, safe='')}:generateContent"
        body = {
            "systemInstruction": {"parts": [{"text": system_instruction}]},
            "contents": contents,
            "generationConfig": {"temperature": 0, "responseMimeType": "application/json"},
        }
        # Key goes in a header, not the URL, so it never lands in access logs.
        headers = {"x-goog-api-key": self._api_key}
        for attempt in range(1, self._max_attempts + 1):
            started = time.monotonic()
            try:
                response = httpx.post(url, json=body, headers=headers, timeout=self._timeout)
            except httpx.TransportError as error:
                self._log(attempt, started, outcome=f"transport:{type(error).__name__}")
                if attempt == self._max_attempts:
                    raise UpstreamError(detail=f"Gemini unreachable: {error!r}") from error
                self._backoff(attempt)
                continue

            if response.status_code in _RETRYABLE_STATUS and attempt < self._max_attempts:
                self._log(attempt, started, outcome=f"http:{response.status_code}")
                self._backoff(attempt)
                continue
            if response.status_code >= 400:
                self._log(attempt, started, outcome=f"http:{response.status_code}")
                raise UpstreamError(
                    detail=f"Gemini returned {response.status_code}: {response.text[:300]}"
                )
            return self._parse(response, attempt, started)
        raise UpstreamError(detail="Gemini retries exhausted")  # unreachable; keeps types honest

    def _parse(self, response: httpx.Response, attempt: int, started: float) -> GeminiReply:
        try:
            payload = response.json()
        except ValueError as error:
            raise UpstreamError(detail="Gemini returned a non-JSON body") from error
        usage = payload.get("usageMetadata") or {}
        latency_ms = self._log(
            attempt,
            started,
            outcome="ok",
            prompt_tokens=usage.get("promptTokenCount"),
            output_tokens=usage.get("candidatesTokenCount"),
        )
        candidates = payload.get("candidates") or [{}]
        parts = (candidates[0].get("content") or {}).get("parts") or []
        text = "\n".join(part.get("text") or "" for part in parts).strip()
        if not text:
            raise UpstreamError(detail="Gemini returned an empty response")
        return GeminiReply(text=text, model=self._model, latency_ms=latency_ms)

    def _log(
        self,
        attempt: int,
        started: float,
        *,
        outcome: str,
        prompt_tokens: int | None = None,
        output_tokens: int | None = None,
    ) -> int:
        latency_ms = int((time.monotonic() - started) * 1000)
        logger.info(
            "gemini call model=%s attempt=%d outcome=%s latency_ms=%d prompt_tokens=%s output_tokens=%s",
            self._model,
            attempt,
            outcome,
            latency_ms,
            prompt_tokens,
            output_tokens,
        )
        return latency_ms

    @staticmethod
    def _backoff(attempt: int) -> None:
        delay = min(_BACKOFF_MAX_SECONDS, _BACKOFF_MIN_SECONDS * 2 ** (attempt - 1))
        time.sleep(delay + random.uniform(0, 0.5))
