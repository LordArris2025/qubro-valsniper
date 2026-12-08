"""Parser and schema tests on the synthetic series (hand-counted expectations)."""

from pathlib import Path

import pytest
from valsniper.ingest.parser import ParseStats, iter_ability_casts, iter_envelopes
from valsniper.ingest.schema import extract_players
from valsniper.synthetic import (
    SERIES_ID,
    SYNTH_ABILITY_ROWS,
    SYNTH_ENVELOPES,
    SYNTH_EVENTS,
    write_series,
)


@pytest.fixture
def series(tmp_path: Path) -> tuple[Path, Path]:
    return write_series(tmp_path)


def test_counts_match_hand_count(series: tuple[Path, Path]) -> None:
    stats = ParseStats()
    envs = list(iter_envelopes(series[0], stats))
    assert len(envs) == SYNTH_ENVELOPES == 23
    assert stats.events == SYNTH_EVENTS == 26
    assert stats.bad == 0 and stats.retractions == 0
    assert [e.sequence_number for e in envs] == list(range(1, 24))
    assert {e.series_id for e in envs} == {SERIES_ID}


def test_envelope_time_is_millisecond_and_ordered(series: tuple[Path, Path]) -> None:
    envs = list(iter_envelopes(series[0]))
    assert envs[0].occurred_ms == 1_735_732_800_000  # 2025-01-01T12:00:00.000Z
    assert envs[1].occurred_ms - envs[0].occurred_ms == 1000
    assert [e.occurred_ms for e in envs] == sorted(e.occurred_ms for e in envs)


def test_kill_event_has_weapon_and_both_positions(series: tuple[Path, Path]) -> None:
    kills = [
        ev
        for env in iter_envelopes(series[0])
        for ev in env.events
        if ev.type == "player-killed-player"
    ]
    assert len(kills) == 3
    first = kills[0]
    assert first.actor and first.target
    assert list(first.actor.state_delta["round"]["weaponKills"]) == ["operator"]
    assert first.actor.state["game"]["position"] == {"x": 1000.0, "y": 2000.0}
    assert first.target.state["game"]["position"] == {"x": -1000.0, "y": -500.0}


def test_operator_holders_at_buy_end(series: tuple[Path, Path]) -> None:
    """Hand count: 101 holds an Operator in rounds 1 and 2; nobody in round 3."""
    holders = []
    for env in iter_envelopes(series[0]):
        for ev in env.events:
            if ev.type == "round-ended-freezetime":
                snaps = extract_players(ev.series_state)
                assert len(snaps) == 10
                holders.append(
                    sorted(s.player_id for s in snaps if s.inventory and "operator" in s.inventory)
                )
    assert holders == [["101"], ["101"], []]


def test_ability_supplement_rows(series: tuple[Path, Path]) -> None:
    stats = ParseStats()
    rows = list(iter_ability_casts(series[1], stats))
    assert len(rows) == SYNTH_ABILITY_ROWS == 2
    assert [r.in_grid for r in rows] == [True, False]
    assert rows[1].interpolated is None and rows[1].ability is None
    assert rows[0].interpolated is not None and rows[0].interpolated.position.x == -1000.0


def test_corrupt_lines_are_skipped_and_counted(tmp_path: Path) -> None:
    extra = [b"{not json\n", b'{"id": "x"}\n', b"\n"]  # bad JSON, missing fields, blank
    main_path, _ = write_series(tmp_path, extra_raw_lines=extra)
    stats = ParseStats()
    envs = list(iter_envelopes(main_path, stats))
    assert len(envs) == 23
    assert (stats.bad_json, stats.bad_schema, stats.blank) == (1, 1, 1)
    assert stats.lines == 26 and stats.bad == 2


def test_truncated_zstd_does_not_raise(tmp_path: Path) -> None:
    main_path, _ = write_series(tmp_path)
    data = main_path.read_bytes()
    main_path.write_bytes(data[: len(data) // 2])
    stats = ParseStats()
    list(iter_envelopes(main_path, stats))  # must not raise
    assert stats.read_errors <= 1
