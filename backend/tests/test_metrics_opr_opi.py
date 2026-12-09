"""OPR and OPI on a hand-built scenario (player p1, attacker, map m1)."""

from pathlib import Path

import pytest
from helpers import S, add_damage, add_game, add_kill, add_round_player, finish, new_db
from valsniper.metrics.opi import opi
from valsniper.metrics.opr import opr


@pytest.fixture
def con(tmp_path: Path):  # type: ignore[no-untyped-def]
    c = new_db(tmp_path)
    add_game(c)
    # R1 holds Operator, wins the opening duel at 10 s
    add_round_player(c, 1, "p1", held=True, money=300, loadout=5000)
    add_kill(c, 1, "p1", "e1", "operator", t_live=10.0)
    # R2 holds Operator, dies first at 12 s to a vandal
    add_round_player(c, 2, "p1", held=True, money=300, loadout=5000)
    add_kill(c, 2, "e1", "p1", "vandal", t_live=12.0, ksd="defender", vsd="attacker")
    # R3 holds Operator, first kill (by others) at 30 s: outside the 25 s window
    add_round_player(c, 3, "p1", held=True, money=300, loadout=5000)
    add_kill(c, 3, "p2", "e1", "vandal", t_live=30.0)
    # R4 no Operator but 1,000 + 4,000 = 5,000 >= 4,700: eligible, not an operator round
    add_round_player(c, 4, "p1", money=1000, loadout=4000)
    # R5 no Operator and 2,000 in total: not eligible
    add_round_player(c, 5, "p1", money=1000, loadout=1000)
    # R6 no Operator at buy end but picks one up: Operator damage + Operator first kill at 20 s
    add_round_player(c, 6, "p1", money=0, loadout=0)
    add_damage(c, 6, "p1", "e1", "operator", t_ms=20000)
    add_kill(c, 6, "p1", "e1", "operator", t_live=20.0)
    # defender side, same map: R1 holds Operator, no kills
    add_round_player(c, 1, "p1", side="defender", held=True, game="G2", number=2)
    add_game(c, "G2", 2)
    # invalid game and other map: must be ignored
    add_game(c, "G3", 3, valid=False)
    add_round_player(c, 1, "p1", held=True, game="G3", number=3)
    add_game(c, "G4", 4, map_="m2")
    add_round_player(c, 1, "p1", held=True, game="G4", number=4)
    return finish(c)


def test_opr_hand_value(con) -> None:  # type: ignore[no-untyped-def]
    # attacker, m1: operator rounds R1,R2,R3,R6 = 4; eligible = those + R4 = 5 -> 0.8
    r = opr(con, "p1", "m1", "attacker")
    assert (r.value, r.n, r.confidence) == (pytest.approx(0.8), 4, "Low")
    assert r.details["eligible_rounds"] == 5
    assert [(e.series_id, e.game_number, e.round_number) for e in r.evidence] == [
        (S, 1, 1), (S, 1, 2), (S, 1, 3), (S, 1, 6),
    ]  # fmt: skip


def test_opr_side_split_and_both_sides(con) -> None:  # type: ignore[no-untyped-def]
    d = opr(con, "p1", "m1", "defender")
    assert (d.value, d.n) == (1.0, 1)  # 1 operator round / 1 eligible
    both = opr(con, "p1", "m1")
    assert (both.value, both.n) == (pytest.approx(5 / 6), 5)  # 5 operator / 6 eligible


def test_opr_zero_eligible_rounds(con) -> None:  # type: ignore[no-untyped-def]
    r = opr(con, "nobody", "m1")
    assert (r.value, r.n, r.confidence, r.evidence) == (None, 0, "Low", [])


def test_opi_hand_value(con) -> None:  # type: ignore[no-untyped-def]
    # operator rounds R1,R2,R3,R6 (n=4). Opening duels: R1 kill, R2 death, R6 kill (R3 > 25 s).
    # OPI = (2 - 1) / 3 = 0.3333; opening duel rate = 3 / 4 = 0.75
    r = opi(con, "p1", "m1", "attacker")
    assert r.value == pytest.approx(1 / 3) and r.n == 4 and r.confidence == "Low"
    assert (r.details["op_first_kills"], r.details["op_first_deaths"]) == (2, 1)
    assert r.details["opening_duel_rounds"] == 3
    assert r.details["opening_duel_rate"] == pytest.approx(0.75)
    assert [e.round_number for e in r.evidence] == [1, 2, 6]


def test_opi_no_opening_duels_and_no_data(con) -> None:  # type: ignore[no-untyped-def]
    d = opi(con, "p1", "m1", "defender")  # one operator round, no kills at all
    assert d.value is None and d.n == 1 and d.details["opening_duel_rate"] == 0.0
    assert opi(con, "nobody", "m1").value is None


def test_opi_range_is_minus_one_to_plus_one(tmp_path: Path) -> None:
    c = new_db(tmp_path)
    add_game(c)
    for rnd in (1, 2):
        add_round_player(c, rnd, "p1", held=True)
        add_kill(c, rnd, "e1", "p1", "vandal", t_live=5.0, ksd="defender", vsd="attacker")
    finish(c)
    assert opi(c, "p1", "m1").value == -1.0  # 0 kills, 2 deaths over 2 duels
