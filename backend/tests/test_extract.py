"""Extraction tests on the synthetic series. Expected values are hand-computed (synthetic.py)."""

from pathlib import Path

import pytest
from valsniper.ingest.extract import SeriesRows, extract_series
from valsniper.synthetic import SERIES_ID, write_series


@pytest.fixture
def rows(tmp_path: Path) -> SeriesRows:
    main, supp = write_series(tmp_path)
    return extract_series(main, supp)


def test_series_game_round_counts(rows: SeriesRows) -> None:
    assert rows.series_id == SERIES_ID
    assert rows.tournament == "Synthetic Cup" and rows.format == "best-of-1"
    assert len(rows.games) == 1 and len(rows.rounds) == 3
    g = next(iter(rows.games.values()))
    assert (g["map"], g["min_x"], g["max_y"]) == ("synthmap", -5000.0, 5000.0)
    assert len(rows.players) == 10 and g["game_number"] == 1
    assert not rows.skipped


def test_round_times_and_winners(rows: SeriesRows) -> None:
    r = {k[2]: v for k, v in rows.rounds.items()}
    # round 1: freeze starts +10 s, ends +40 s, kill +50 s, round ends +70 s
    assert (r[1]["live_start_ms"] - r[1]["freeze_start_ms"]) == 30_000
    assert r[1]["end_ms"] - r[1]["live_start_ms"] == 30_000
    assert [r[n]["winner_team_id"] for n in (1, 2, 3)] == ["1001", "1002", "1001"]
    assert all(v["plant_ms"] is None for v in r.values())


def test_kills_hand_values(rows: SeriesRows) -> None:
    assert [(k["round_number"], k["t_live_s"], k["weapon"]) for k in rows.kills] == [
        (1, 10.0, "operator"),
        (2, 12.0, "vandal"),
        (3, 40.0, "vandal"),
    ]
    k1 = rows.kills[0]
    assert (k1["killer_id"], k1["victim_id"], k1["killer_side"]) == ("101", "201", "attacker")
    assert (k1["killer_x"], k1["killer_y"], k1["victim_x"], k1["victim_y"]) == (
        1000.0, 2000.0, -1000.0, -500.0,
    )  # fmt: skip
    assert all(k["first_in_round"] for k in rows.kills)


def test_damage_hand_values(rows: SeriesRows) -> None:
    assert [(d["weapon"], d["amount"], d["t_live_s"]) for d in rows.damage] == [
        ("operator", 150, 10.0),
        ("vandal", 160, 12.0),
        ("vandal", 160, 40.0),
    ]


def test_operator_holding_buy_end_and_round_end(rows: SeriesRows) -> None:
    def held(pid: str) -> list[tuple[bool, bool | None]]:
        return [
            (v["held_at_buy_end"], v["held_at_round_end"])
            for k, v in sorted(rows.round_players.items(), key=lambda kv: kv[0][2])
            if k[3] == pid
        ]

    assert len(rows.round_players) == 30
    assert held("101") == [(True, True), (True, False), (False, False)]
    assert held("201") == [(False, False)] * 3
    p101 = rows.round_players[(next(iter(rows.games))[0], 1, 1, "101")]
    assert (p101["side"], p101["team_id"], p101["money"], p101["loadout_value"]) == (
        "attacker", "1001", 300, 5000,
    )  # fmt: skip


def test_ability_events_and_casts(rows: SeriesRows) -> None:
    assert len(rows.ability_events) == 1
    a = rows.ability_events[0]
    assert (a["round_number"], a["player_id"], a["ability"], a["t_live_s"], a["x"]) == (
        1, "201", "dark-cover", 9.0, -1000.0,
    )  # fmt: skip
    assert len(rows.casts) == 2
    assert all(c["round_number"] == 1 for c in rows.casts)
    assert [c["in_grid"] for c in rows.casts] == [True, False]
    assert rows.casts[1]["x"] is None  # missing_both: no interpolated position
