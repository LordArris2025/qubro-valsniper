"""API tests on a hand-built database and on the fixture file made from it."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from helpers import add_damage, add_game, add_kill, add_round_player, finish, new_db
from valsniper.api.app import create_app
from valsniper.api.sources import FixtureSource, FixtureStore, LiveSource
from valsniper.ingest.loader import _insert
from valsniper.llm.cache import BriefCache
from valsniper.llm.provider import BriefService
from valsniper.llm.template import template_brief


def build_db(tmp_path: Path, name: str = "Alpha"):  # type: ignore[no-untyped-def]
    c = new_db(tmp_path)
    add_game(c)
    _insert(c, "players", [{"series_id": "S1", "game_id": "G1", "session": 1, "player_id": "p1",
                            "name": name, "team_id": "T1", "team_name": "Team One"}])  # fmt: skip
    spots = [(50.0, 50.0)] * 4 + [(650.0, 650.0)] * 3 + [(1150.0, 1150.0)] * 2 + [(350.0, 850.0)]
    for i, pos in enumerate(spots, start=1):
        add_round_player(c, i, "p1", held=True, money=300, loadout=5000)
        add_kill(c, i, "p1", "e1", "operator", kpos=pos, t_live=10.0)
        add_damage(c, i, "p1", "e1", "operator", t_ms=(10 + i) * 1000)
        _insert(c, "rounds", [{"series_id": "S1", "game_id": "G1", "session": 1, "game_number": 1,
                               "round_number": i, "winner_team_id": "T1" if i % 2 else "T2"}])  # fmt: skip
    return finish(c)


@pytest.fixture
def live(tmp_path: Path):  # type: ignore[no-untyped-def]
    src = LiveSource(build_db(tmp_path))
    return TestClient(create_app(src, BriefService())), src


def test_selector_endpoints(live) -> None:  # type: ignore[no-untyped-def]
    client, _ = live
    assert client.get("/api/teams").json() == [{"team_id": "T1", "name": "Team One", "players": 1}]
    p = client.get("/api/players").json()
    assert p == [{"player_id": "p1", "name": "Alpha", "team_id": "T1", "team_name": "Team One",
                  "operator_rounds": 10}]  # fmt: skip
    assert client.get("/api/players", params={"team": "nope"}).json() == []
    assert client.get("/api/maps", params={"player": "p1"}).json() == [
        {"map": "m1", "attacker": 10, "defender": 0}
    ]
    st = client.get("/api/status").json()
    assert (st["mode"], st["players"]) == ("live", 1) and "offline" in st["llm"]


def test_profile_heat_and_round_cards_hand_values(live) -> None:  # type: ignore[no-untyped-def]
    client, _ = live
    r = client.get(
        "/api/profile", params={"player_id": "p1", "map": "m1", "side": "attacker"}
    ).json()
    # map is 1200 wide: x = 50 -> cell int(50/1200*32) = 1; 650 -> 17; 1150 -> 30; (350, 850) -> (9, 22)
    heat = {(c["i"], c["j"]): c["v"] for c in r["heat"]}
    assert heat == {(1, 1): 4, (9, 22): 1, (17, 17): 3, (30, 30): 2}
    assert r["payload"]["operator_rounds"] == 10 and len(r["rounds"]) == 10
    c1 = r["rounds"][0]
    assert (c1["round_number"], c1["side"], c1["origin"], c1["held_at_buy_end"]) == (
        1,
        "attacker",
        "acquired_in_buy_phase",
        True,
    )
    assert (c1["op_kills"], c1["op_damage_events"], c1["first_contact_s"]) == (1, 1, 11.0)
    assert (c1["duel"], c1["won"], c1["planted"]) == ("opening kill", True, False)
    assert (c1["points"][0]["i"], c1["points"][0]["j"], c1["kinds"]) == (1, 1, ["kill"])
    assert [x["won"] for x in r["rounds"][:3]] == [True, False, True]  # winner T1 on odd rounds
    assert client.get("/api/rounds", params={"player_id": "p1", "map": "m1"}).json() == r["rounds"]


def test_footprint_hand_values(live) -> None:  # type: ignore[no-untyped-def]
    client, _ = live
    fp = client.get("/api/footprint", params={"map": "m1"}).json()
    assert (fp["grid"], fp["aspect"]) == (64, 1.0)
    got = {(c["i"], c["j"]): c["v"] for c in fp["cells"]}
    # 64-grid cells: (50,50) -> (2,2) x4; (650,650) -> (34,34) x3; (1150,1150) -> (61,61) x2; (350,850) -> (18,45) x1
    # v = ln(1 + count) / ln(1 + 4)
    assert got == {(2, 2): 1.0, (34, 34): 0.861, (61, 61): 0.683, (18, 45): 0.431}
    assert client.get("/api/footprint", params={"map": "nomap"}).status_code == 404


def test_dossier_without_key_uses_the_template(live) -> None:  # type: ignore[no-untyped-def]
    client, _ = live
    d = client.get(
        "/api/dossier", params={"player_id": "p1", "map": "m1", "side": "attacker"}
    ).json()
    assert (
        d["brief"]["source"] == "template" and d["brief"]["brief"]["confidence_level"] == "medium"
    )
    assert d["profile"]["payload"]["metrics"][0]["name"] == "OPR"
    cited = {
        (c["series_id"], c["game_number"], c["round_number"])
        for c in d["brief"]["brief"]["cited_rounds"]
    }
    known = {("S1", 1, r["round_number"]) for r in d["profile"]["rounds"]}
    assert cited and cited <= known


def test_errors(live) -> None:  # type: ignore[no-untyped-def]
    client, _ = live
    assert client.get("/api/profile", params={"player_id": "zz", "map": "m1"}).status_code == 404
    assert (
        client.get(
            "/api/profile", params={"player_id": "p1", "map": "m1", "side": "left"}
        ).status_code
        == 422
    )
    assert client.get("/api/maps").status_code == 422


def test_briefing_page_is_escaped_and_printable(tmp_path: Path) -> None:
    src = LiveSource(build_db(tmp_path, name="<script>alert(1)</script>"))
    client = TestClient(create_app(src, BriefService()))
    html = client.get(
        "/api/briefing", params={"player_id": "p1", "map": "m1", "side": "attacker"}
    ).text
    assert "<script>alert(1)" not in html and "&lt;script&gt;" in html
    assert "window.print()" in html and "Source: Template" in html and "Operator rounds" in html


def test_fixture_round_trip_has_no_names_and_works_offline(tmp_path: Path) -> None:
    (tmp_path / "live").mkdir()
    src = LiveSource(build_db(tmp_path / "live", name="Alpha"))
    fx = tmp_path / "fx" / "demo.sqlite"
    store = FixtureStore(fx)
    for side in ("attacker", "defender", "both"):
        prof = src.profile("p1", "m1", side)
        if prof:
            store.put_profile(side, prof)
    fp = src.footprint("m1")
    assert fp is not None
    store.put_footprint(fp)
    cache = BriefCache(fx)
    both = src.profile("p1", "m1", "both")
    assert both is not None
    cache.put(both.payload, template_brief(both.payload), "template")
    assert b"Alpha" not in fx.read_bytes()  # ids only in committed fixtures

    offline = FixtureSource(fx)
    client = TestClient(create_app(offline, BriefService(BriefCache(fx, readonly=True))))
    st = client.get("/api/status").json()
    assert st["mode"] == "fixtures" and "Offline demo" in st["note"]
    assert client.get("/api/players").json() == [{"player_id": "p1", "name": None, "team_id": "T1",
                                                  "team_name": "Team One", "operator_rounds": 10}]  # fmt: skip
    d = client.get("/api/dossier", params={"player_id": "p1", "map": "m1", "side": "both"}).json()
    assert d["brief"]["source"] == "cache" and d["brief"]["origin"] == "template"
    assert d["profile"]["player"]["name"] is None
    assert client.get("/api/maps", params={"player": "p1"}).json()[0]["attacker"] == 10
    assert client.get("/api/footprint", params={"map": "m1"}).json()["grid"] == 64
