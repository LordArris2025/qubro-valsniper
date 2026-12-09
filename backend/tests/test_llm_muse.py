"""Muse client logic against a mock transport (proves retry/timeout/parsing, NOT the real API)."""

import asyncio

import httpx
import orjson
import pytest
from payloads import make_payload
from valsniper.llm.muse_spark import MuseSparkProvider, provider_from_env
from valsniper.llm.provider import ProviderError
from valsniper.llm.template import template_brief

P = make_payload()
GOOD = {"choices": [{"message": {"content": template_brief(P).model_dump_json()}}]}


def client(handler, **kw) -> MuseSparkProvider:  # type: ignore[no-untyped-def]
    return MuseSparkProvider("sk-secret-123", "https://api.example.test/v1", backoff=0.0,
                             transport=httpx.MockTransport(handler), **kw)  # fmt: skip


def test_success_parses_the_brief_and_sends_the_key_and_grounded_prompt() -> None:
    seen = {}

    def handler(req: httpx.Request) -> httpx.Response:
        seen["auth"], seen["url"] = req.headers["authorization"], str(req.url)
        seen["body"] = orjson.loads(req.content)
        return httpx.Response(200, json=GOOD)

    brief = asyncio.run(client(handler).generate(P))
    assert brief == template_brief(P)
    assert seen["auth"] == "Bearer sk-secret-123" and seen["url"].endswith("/v1/chat/completions")
    assert seen["body"]["model"] == "muse-spark-1.3"
    system, user = seen["body"]["messages"]
    assert "ONLY the JSON supplied" in system["content"] and P.player_id in user["content"]


def test_server_error_is_retried_then_succeeds() -> None:
    calls = []

    def handler(req: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(503) if len(calls) == 1 else httpx.Response(200, json=GOOD)

    assert asyncio.run(client(handler).generate(P)) == template_brief(P)
    assert len(calls) == 2


def test_client_error_is_not_retried_and_never_leaks_the_key() -> None:
    calls = []

    def handler(req: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(401, text="bad key sk-secret-123")

    with pytest.raises(ProviderError) as e:
        asyncio.run(client(handler).generate(P))
    assert len(calls) == 1 and "sk-secret-123" not in str(e.value) and "401" in str(e.value)


def test_timeout_gives_up_after_retries() -> None:
    calls = []

    def handler(req: httpx.Request) -> httpx.Response:
        calls.append(1)
        raise httpx.ReadTimeout("slow", request=req)

    with pytest.raises(ProviderError, match="gave up after 3 attempts"):
        asyncio.run(client(handler, retries=2).generate(P))
    assert len(calls) == 3


@pytest.mark.parametrize(
    "response",
    [
        httpx.Response(200, text="not json"),
        httpx.Response(200, json={"choices": []}),
        httpx.Response(200, json={"choices": [{"message": {"content": "{not json"}}]}),
        httpx.Response(
            200, json={"choices": [{"message": {"content": '{"tendency_headline": ""}'}}]}
        ),
    ],
)
def test_unreadable_answers_raise_provider_error(response: httpx.Response) -> None:
    with pytest.raises(ProviderError):
        asyncio.run(client(lambda r: response).generate(P))


def test_provider_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("MUSE_API_KEY", raising=False)
    monkeypatch.delenv("MUSE_BASE_URL", raising=False)
    assert provider_from_env() is None
    monkeypatch.setenv("MUSE_API_KEY", "k")
    assert provider_from_env() is None  # a key without a base URL is not enough
    monkeypatch.setenv("MUSE_BASE_URL", "https://x.test/v1")
    p = provider_from_env()
    assert p is not None and p.model == "muse-spark-1.3"
