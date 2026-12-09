"""The app factory, including the committed demo fixture (this is what a judge runs)."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from valsniper.api.main import build_app

FIXTURE = Path(__file__).resolve().parents[2] / "fixtures" / "llm_cache" / "demo.sqlite"


def test_committed_fixture_serves_the_demo_offline(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("VALSNIPER_MODE", "fixtures")
    monkeypatch.setenv("VALSNIPER_FIXTURES", str(FIXTURE))
    monkeypatch.setenv("VALSNIPER_DB", str(tmp_path / "absent.duckdb"))
    monkeypatch.delenv("MUSE_API_KEY", raising=False)
    client = TestClient(build_app())
    assert client.get("/api/status").json()["mode"] == "fixtures"
    players = client.get("/api/players").json()
    assert len(players) >= 3 and all(p["name"] is None for p in players)  # ids only, no nicknames
    first = players[0]["player_id"]
    m = client.get("/api/maps", params={"player": first}).json()[0]["map"]
    d = client.get("/api/dossier", params={"player_id": first, "map": m, "side": "both"}).json()
    assert d["brief"]["source"] == "cache" and d["brief"]["brief"]["tendency_headline"]
    assert len(d["profile"]["payload"]["metrics"]) == 5
    assert client.get("/api/footprint", params={"map": m}).json()["grid"] == 64


def test_every_fixture_brief_passes_the_validator() -> None:
    from valsniper.api.sources import FixtureSource
    from valsniper.llm.cache import BriefCache
    from valsniper.llm.validate import validate_brief

    src, cache = FixtureSource(FIXTURE), BriefCache(FIXTURE, readonly=True)
    assert len(src.profiles) >= 18
    for prof in src.profiles.values():
        hit = cache.get(prof.payload)
        assert hit is not None, (prof.payload.player_id, prof.payload.map_name, prof.payload.side)
        assert validate_brief(hit.brief, prof.payload).ok


def test_no_data_gives_a_clear_error(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("VALSNIPER_DB", str(tmp_path / "none.duckdb"))
    monkeypatch.setenv("VALSNIPER_FIXTURES", str(tmp_path / "none.sqlite"))
    with pytest.raises(RuntimeError, match="No data"):
        build_app()
