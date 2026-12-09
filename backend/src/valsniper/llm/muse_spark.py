"""Async client for the live Muse Spark model.

UNVERIFIED API SHAPE: the endpoint path, request body and response layout below follow the common
chat-completions convention and are an ASSUMPTION. Nothing in this repository documents the real
Muse Spark API. They are configurable (MUSE_CHAT_PATH) and only a real call, made once from the
PyCharm HTTP Client (http/muse-live-check.http), can confirm or correct them. Until that call is
logged in docs/evidence/EVIDENCE_LOG.md the live path must not be called VERIFIED. The tests use a
mock transport and prove only the retry, timeout and parsing logic.
The key comes from the environment and is never logged or put in an error message.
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


class MuseSparkProvider:
    """Calls the model with the grounded prompt and parses the JSON answer."""

    def __init__(
        self,
        api_key: str,
        base_url: str,
        model: str = DEFAULT_MODEL,
        timeout: float = 20.0,
        retries: int = 2,
        backoff: float = 0.5,
        chat_path: str = "/chat/completions",
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout, self.retries, self.backoff = timeout, retries, backoff
        self.chat_path = chat_path if chat_path.startswith("/") else "/" + chat_path
        self._transport = transport

    def _body(self, payload: DossierInput) -> dict[str, Any]:
        return {
            "model": self.model,
            "messages": build_messages(payload),
            "temperature": 0,
            "response_format": {"type": "json_object"},
        }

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
            content = data["choices"][0]["message"]["content"]  # assumed layout, see module doc
            return CoachingBrief.model_validate(orjson.loads(content))
        except (KeyError, IndexError, TypeError, orjson.JSONDecodeError, ValidationError) as exc:
            raise ProviderError(f"could not read the model answer ({type(exc).__name__})") from exc


def provider_from_env() -> MuseSparkProvider | None:
    """Build the client from MUSE_API_KEY and MUSE_BASE_URL, or None when no key is set."""
    key, base = (
        os.environ.get("MUSE_API_KEY", "").strip(),
        os.environ.get("MUSE_BASE_URL", "").strip(),
    )
    if not key or not base:
        return None
    return MuseSparkProvider(
        key,
        base,
        model=os.environ.get("MUSE_MODEL", DEFAULT_MODEL),
        timeout=float(os.environ.get("MUSE_TIMEOUT_S", "20")),
        chat_path=os.environ.get("MUSE_CHAT_PATH", "/chat/completions"),
    )
