"""Anchor Concentration on a hand-built scenario (map m1 is 1200 x 1200, so a 12-grid cell = 100)."""

from pathlib import Path

import pytest
from helpers import add_game, add_kill, add_round_player, finish, new_db
from valsniper.metrics.anchor import anchor_concentration


@pytest.fixture
def con(tmp_path: Path):  # type: ignore[no-untyped-def]
    c = new_db(tmp_path)
    add_game(c)
    spots = [(50.0, 50.0)] * 4 + [(650.0, 650.0)] * 3 + [(1150.0, 1150.0)] * 2 + [(350.0, 850.0)]
    for i, pos in enumerate(spots, start=1):  # rounds 1-10: p1 Operator kills
        add_round_player(c, i, "p1")
        add_kill(c, i, "p1", "e1", "operator", kpos=pos)
    # round 11: p1 holds an Operator and dies at (1150, 1150)
    add_round_player(c, 11, "p1", held=True)
    add_kill(c, 11, "e1", "p1", "vandal", ksd="defender", vsd="attacker", vpos=(1150.0, 1150.0))
    # round 12: an Operator kill at an off-map sentinel position: dropped
    add_round_player(c, 12, "p1")
    add_kill(c, 12, "p1", "e1", "operator", kpos=(60000.0, 50.0))
    # another player adds 5 Operator kills at (50, 50) to the map pool
    for i in range(1, 6):
        add_round_player(c, i, "p2", game="G9", number=9)
        add_kill(c, i, "p2", "e1", "operator", kpos=(50.0, 50.0), game="G9", number=9)
    add_game(c, "G9", 9)
    return finish(c)


def test_ac_hand_value(con) -> None:  # type: ignore[no-untyped-def]
    # 11 points: bins (0,0)=4, (6,6)=3, (11,11)=2+1 death=3, (3,8)=1 -> top 3 = (4+3+3)/11
    r = anchor_concentration(con, "p1", "m1", "attacker")
    assert r.value == pytest.approx(10 / 11) and r.n == 11 and r.confidence == "Medium"
    assert r.details["top_cells"] == [((0, 0), 4), ((6, 6), 3), ((11, 11), 3)]
    assert r.details["dropped_off_map"] == 1
    assert len(r.evidence) == 11  # rounds 1-11; the off-map round 12 is not evidence


def test_ac_baseline_is_reported_and_reproducible(con) -> None:  # type: ignore[no-untyped-def]
    a = anchor_concentration(con, "p1", "m1", "attacker")
    b = anchor_concentration(con, "p1", "m1", "attacker")
    assert a.details["pool_size"] == 16  # 11 of p1 + 5 of p2, off-map point excluded
    assert a.details["map_baseline"] == b.details["map_baseline"]
    assert 0.0 < a.details["map_baseline"] <= 1.0
    assert a.details["excess_over_baseline"] == pytest.approx(a.value - a.details["map_baseline"])


def test_ac_no_points_and_unusable_maps(con) -> None:  # type: ignore[no-untyped-def]
    assert anchor_concentration(con, "p1", "m1", "defender").value is None  # no defender points
    r = anchor_concentration(con, "p1", "nomap")
    assert r.value is None and r.details["reason"] == "map bounds unavailable"
    add_game(con, "G8", 8, map_="summit")
    assert anchor_concentration(con, "p1", "summit").value is None


class _Reordered:
    """A connection whose query results come back in another row order (as DuckDB may do)."""

    def __init__(self, con, shift: int, reverse: bool) -> None:  # type: ignore[no-untyped-def]
        self._con, self._shift, self._reverse = con, shift, reverse

    def execute(self, *args, **kwargs):  # type: ignore[no-untyped-def]
        outer, result = self, self._con.execute(*args, **kwargs)

        class _Result:
            def fetchall(self):  # type: ignore[no-untyped-def]
                rows = list(result.fetchall())
                rows = rows[outer._shift :] + rows[: outer._shift]
                return rows[::-1] if outer._reverse else rows

            def __getattr__(self, name):  # type: ignore[no-untyped-def]
                return getattr(result, name)

        return _Result()

    def __getattr__(self, name):  # type: ignore[no-untyped-def]
        return getattr(self._con, name)


def test_ac_baseline_does_not_depend_on_sql_row_order(con) -> None:  # type: ignore[no-untyped-def]
    """Found on real data: unordered SQL rows changed map_baseline and so the dataset hash."""
    base = anchor_concentration(con, "p1", "m1", "attacker")
    for shift, reverse in [(0, True), (3, False), (7, True), (11, False)]:
        r = anchor_concentration(_Reordered(con, shift, reverse), "p1", "m1", "attacker")
        assert r.details["map_baseline"] == base.details["map_baseline"]
        assert r.value == base.value and r.evidence == base.evidence
