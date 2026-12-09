"""Dossier built from the database: hotspot cells, evidence caps and hash."""

from pathlib import Path

from helpers import add_damage, add_game, add_kill, add_round_player, finish, new_db
from valsniper.llm.dossier import build_dossier


def _sub(path: Path) -> Path:
    sub = path / "again"
    sub.mkdir()
    return sub


def scenario(tmp_path: Path):  # type: ignore[no-untyped-def]
    c = new_db(tmp_path)
    add_game(c)
    spots = [(50.0, 50.0)] * 4 + [(650.0, 650.0)] * 3 + [(1150.0, 1150.0)] * 2 + [(350.0, 850.0)]
    for i, pos in enumerate(spots, start=1):
        add_round_player(c, i, "p1", held=True, money=300, loadout=5000)
        add_kill(c, i, "p1", "e1", "operator", kpos=pos, t_live=10.0)
        add_damage(
            c, i, "p1", "e1", "operator", t_ms=(10 + i) * 1000
        )  # first Operator hit at 11..20 s
    return finish(c)


def test_dossier_hotspots_timing_and_hash(tmp_path: Path) -> None:
    d = build_dossier(scenario(tmp_path), "p1", "m1", "attacker")
    assert (d.player_id, d.map_name, d.side, d.operator_rounds, d.confidence) == (
        "p1",
        "m1",
        "attacker",
        10,
        "medium",
    )
    # hotspot cells: (0,0) x4 -> centre 0.5/12, (6,6) x3, (11,11) x2; shares over 10 points
    assert [(h.cell, h.count) for h in d.hotspots] == [((0, 0), 4), ((6, 6), 3), ((11, 11), 2)]
    assert d.hotspots[0].x == 0.5 / 12 and d.hotspots[0].share == 0.4
    assert [e.round_number for e in d.hotspots[0].evidence] == [1, 2, 3, 4]
    # first Operator hits at 11, 12, ..., 20 s: median = 15.5
    assert d.timing_window_sec == 15.5 and d.timing_n == 10
    assert d.metric("OPR").value == 1.0 and d.metric("AC").n == 10
    assert len(d.dataset_hash) == 16
    assert (
        build_dossier(scenario(_sub(tmp_path)), "p1", "m1", "attacker").dataset_hash
        == d.dataset_hash
    )
