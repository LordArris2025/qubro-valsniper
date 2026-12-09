"""UDV and Re-Peek on hand-built scenarios."""

from pathlib import Path

import pytest
from helpers import (
    add_cast,
    add_damage,
    add_game,
    add_kill,
    add_player,
    add_round_player,
    finish,
    new_db,
)
from valsniper.metrics.repeek import repeek
from valsniper.metrics.udv import udv

V = (0.0, 0.0)  # victim position


def _death(c, rnd: int, held: bool = True) -> int:  # type: ignore[no-untyped-def]
    t = rnd * 100_000
    add_round_player(c, rnd, "p1", held=held, team="T1")
    add_kill(c, rnd, "e1", "p1", "vandal", t_ms=t, ksd="defender", vsd="attacker", vpos=V)
    return t


@pytest.fixture
def udv_con(tmp_path: Path):  # type: ignore[no-untyped-def]
    c = new_db(tmp_path)
    add_game(c)
    for pid, team in (("p1", "T1"), ("m1", "T1"), ("e1", "T2")):
        add_player(c, pid, team)
    t = {r: _death(c, r) for r in range(1, 9)}
    t9 = _death(c, 9, held=False)  # dies without an Operator: not in the denominator
    A, TOWARD = (1000.0, 0.0), (-1.0, 0.0)
    add_cast(c, 1, "e1", "flashpoint", t[1] - 2000, A, TOWARD)  # counts: flash
    add_cast(c, 2, "e1", "dark-cover", t[2] - 2500, (0.0, 1000.0), (0.0, -1.0))  # counts: smoke
    add_cast(c, 3, "e1", "flashpoint", t[3] - 6000, A, TOWARD)  # too early (6 s)
    add_cast(c, 4, "e1", "flashpoint", t[4] - 1000, A, (1.0, 0.0))  # aimed away (180 deg)
    add_cast(c, 5, "m1", "flashpoint", t[5] - 1000, A, TOWARD)  # own team's flash
    add_cast(
        c, 6, "e1", "flashpoint", t[6] - 1000, A, (-0.7071067811865476, 0.7071067811865476)
    )  # 45 deg
    add_cast(
        c, 7, "e1", "flashpoint", t[7] - 1000, A, TOWARD, quality="gap_exceeded"
    )  # bad quality
    add_cast(
        c, 8, "e1", "flashpoint", t[8] - 1000, A, (-0.9396926207859084, 0.3420201433256687)
    )  # 20 deg
    add_cast(c, 9, "e1", "flashpoint", t9 - 1000, A, TOWARD)  # death 9 is not counted at all
    return finish(c)


def test_udv_hand_value(udv_con) -> None:  # type: ignore[no-untyped-def]
    # 8 Operator deaths. Flash within 3 s and aimed within 30 deg: rounds 1 and 8 (2).
    # Smoke: round 2 (1). Either: 3. Flash 2/8, smoke 1/8, overall 3/8.
    r = udv(udv_con, "p1", "m1")
    assert r.n == 8 and r.confidence == "Medium"
    assert r.value == pytest.approx(3 / 8)
    assert r.details["flash"] == pytest.approx(0.25) and r.details["smoke"] == pytest.approx(0.125)
    assert [e.round_number for e in r.evidence] == [1, 2, 8]
    assert r.details["estimate"] is True


def test_udv_no_deaths(udv_con) -> None:  # type: ignore[no-untyped-def]
    r = udv(udv_con, "nobody", "m1")
    assert (r.value, r.n, r.evidence) == (None, 0, [])


def test_repeek_hand_value(tmp_path: Path) -> None:
    c = new_db(tmp_path)
    add_game(c)
    add_game(c, "G2", 2)
    add_game(c, "G3", 3, valid=False)
    for rnd, first in zip(range(1, 7), (10000, 20000, 30000, 40000, 50000, 60000), strict=True):
        add_round_player(c, rnd, "p1")
        add_damage(c, rnd, "p1", "e1", "operator", first)
    add_damage(c, 1, "p1", "e1", "vandal", 12000)  # 2 s later: re-peek
    add_damage(c, 2, "p1", "e1", "vandal", 24000)  # exactly 4.0 s later: counts
    add_damage(c, 3, "p1", "e1", "vandal", 34001)  # 4.001 s later: too late
    add_damage(c, 4, "e1", "p1", "vandal", 41000, side="defender")  # damage TAKEN counts
    add_damage(c, 5, "p1", "e1", "vandal", 50000)  # same millisecond: not a second engagement
    add_damage(c, 6, "p1", "e1", "vandal", 55000)  # earlier than the Operator hit: ignored
    # defender side: one duel with a re-peek; invalid game: ignored
    add_round_player(c, 1, "p1", side="defender", game="G2", number=2)
    add_damage(c, 1, "p1", "e1", "operator", 80000, side="defender", game="G2", number=2)
    add_damage(c, 1, "p1", "e1", "vandal", 81000, side="defender", game="G2", number=2)
    add_damage(c, 1, "p1", "e1", "operator", 90000, game="G3", number=3)
    finish(c)
    r = repeek(c, "p1", "m1", "attacker")
    assert (r.value, r.n, r.confidence) == (0.5, 6, "Low")  # rounds 1, 2, 4 of 6
    assert [e.round_number for e in r.evidence] == [1, 2, 4]
    assert repeek(c, "p1", "m1", "defender").value == 1.0
    assert repeek(c, "p1", "m1").value == pytest.approx(4 / 7)
    assert repeek(c, "nobody", "m1").value is None
