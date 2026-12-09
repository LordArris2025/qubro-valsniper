"""Async client for the live Muse Spark model (Chat Completions, structured output).

Request shape taken from the official docs, read on 2026-12-09 (read through a summarising tool, so
treat as unconfirmed until a real call succeeds): POST {base}/chat/completions with
``Authorization: Bearer <key>``, body ``model``, ``messages``, ``response_format`` of type
``json_schema``, ``max_completion_tokens``, ``reasoning_effort``; the text is in
``choices[0].message.content``. Docs: https://dev.meta.ai/docs/protocols/chat-completions and
https://dev.meta.ai/docs/structured-output. The default base URL is https://api.meta.ai/v1.
``temperature`` is left unset because the docs advise it; the model always reasons, so the timeout
is generous and 5xx (including 504) is retried.

NOT VERIFIED by a real call yet: run ``scripts/check_muse_live.py`` with your key, then log it in
docs/evidence/EVIDENCE_LOG.md. The tests below use a mock transport and prove only the retry,
timeout and parsing logic. The key comes from the environment and is never logged or put in an
error message.
"""

from __future__ import annotations

import asyncio
import logging
import os
from typing import Any

import httpx
import orjson
from pydantic import ValidationError

from valsniper.llm.prompts import build_messages
from valsniper.llm.provider import ProviderError
from valsniper.llm.schema import CoachingBrief, DossierInput

log = logging.getLogger(__name__)
DEFAULT_MODEL = "muse-spark-1.3"
DEFAULT_BASE_URL = "https://api.meta.ai/v1"
MAX_COMPLETION_TOKENS = 8000  # reasoning tokens share this cap; 4000 cut a real answer off


class MuseSparkProvider:
    """Calls the model with the grounded prompt and parses the JSON answer."""

    def __init__(
        self,
        api_key: str,
        base_url: str,
        model: str = DEFAULT_MODEL,
        timeout: float = 60.0,
        retries: int = 2,
        backoff: float = 0.5,
        chat_path: str = "/chat/completions",
        reasoning_effort: str | None = "low",
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout, self.retries, self.backoff = timeout, retries, backoff
        self.reasoning_effort = reasoning_effort
        self.chat_path = chat_path if chat_path.startswith("/") else "/" + chat_path
        self._transport = transport

    def _body(self, payload: DossierInput) -> dict[str, Any]:
        body: dict[str, Any] = {
            "model": self.model,
            "messages": build_messages(payload),
            "max_completion_tokens": MAX_COMPLETION_TOKENS,
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": "CoachingBrief",
                    "schema": CoachingBrief.model_json_schema(),
                },
            },
        }
        if self.reasoning_effort:
            body["reasoning_effort"] = self.reasoning_effort
        return body

    async def _post(self, body: dict[str, Any]) -> dict[str, Any]:
        last = "no attempt"
        async with httpx.AsyncClient(timeout=self.timeout, transport=self._transport) as client:
            for attempt in range(self.retries + 1):
                if attempt:
                    await asyncio.sleep(self.backoff * attempt)
                try:
                    r = await client.post(
                        self.base_url + self.chat_path,
                        json=body,
                        headers={"Authorization": f"Bearer {self._key}"},
                    )
                except (httpx.TimeoutException, httpx.TransportError) as exc:
                    last = f"{type(exc).__name__}"
                    continue
                if r.status_code in (429,) or r.status_code >= 500:
                    last = f"HTTP {r.status_code}"
                    continue
                if r.status_code >= 400:
                    raise ProviderError(f"HTTP {r.status_code}")  # not retried: bad key or request
                try:
                    return r.json()  # type: ignore[no-any-return]
                except ValueError as exc:
                    raise ProviderError("response was not JSON") from exc
        raise ProviderError(f"gave up after {self.retries + 1} attempts ({last})")

    async def generate(self, payload: DossierInput) -> CoachingBrief:
        """Ask the model for a brief; raise ProviderError on any failure."""
        data = await self._post(self._body(payload))
        try:
            choice = data["choices"][0]
            if choice.get("finish_reason") == "length":
                raise ProviderError("answer cut off (finish_reason=length): raise the token cap")
            content = choice["message"]["content"]
            return CoachingBrief.model_validate(orjson.loads(content))
        except (KeyError, IndexError, TypeError, orjson.JSONDecodeError, ValidationError) as exc:
            raise ProviderError(f"could not read the model answer ({type(exc).__name__})") from exc


def provider_from_env() -> MuseSparkProvider | None:
    """Build the client from MUSE_API_KEY (MUSE_BASE_URL optional), or None when no key is set."""
    key = os.environ.get("MUSE_API_KEY", "").strip()
    if not key:
        return None
    return MuseSparkProvider(
        key,
        os.environ.get("MUSE_BASE_URL", "").strip() or DEFAULT_BASE_URL,
        model=os.environ.get("MUSE_MODEL", DEFAULT_MODEL),
        timeout=float(os.environ.get("MUSE_TIMEOUT_S", "60")),
        chat_path=os.environ.get("MUSE_CHAT_PATH", "/chat/completions"),
        reasoning_effort=os.environ.get("MUSE_REASONING_EFFORT", "low") or None,
    )
