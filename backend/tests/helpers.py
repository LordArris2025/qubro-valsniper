"""Tiny hand-built databases for the metric tests (no GRID content)."""

from pathlib import Path
from typing import Any

import duckdb
from valsniper.ingest.loader import _insert, build_operator_rounds, connect

S, G = "S1", "G1"


def new_db(tmp_path: Path) -> duckdb.DuckDBPyConnection:
    return connect(tmp_path / "m.duckdb")


def add_game(con: Any, game: str = G, number: int = 1, map_: str = "m1", valid: bool = True,
             bounds: tuple[float, float, float, float] = (0.0, 0.0, 1200.0, 1200.0)) -> None:  # fmt: skip
    _insert(con, "games", [{
        "series_id": S, "game_id": game, "session": 1, "game_number": number, "map": map_,
        "min_x": bounds[0], "min_y": bounds[1], "max_x": bounds[2], "max_y": bounds[3],
        "valid": valid}])  # fmt: skip


def add_player(con: Any, pid: str, team: str, game: str = G) -> None:
    _insert(con, "players", [{"series_id": S, "game_id": game, "session": 1, "player_id": pid,
                              "team_id": team}])  # fmt: skip


def add_round_player(con: Any, rnd: int, pid: str, side: str = "attacker", team: str = "T1",
                     held: bool = False, money: int = 0, loadout: int = 0, game: str = G,
                     number: int = 1, held_end: bool | None = None) -> None:  # fmt: skip
    _insert(con, "round_players", [{
        "series_id": S, "game_id": game, "session": 1, "game_number": number,
        "round_number": rnd, "player_id": pid, "team_id": team, "side": side, "money": money,
        "loadout_value": loadout, "held_at_buy_end": held, "inventory_known_at_buy_end": True,
        "held_at_round_end": held_end}])  # fmt: skip


def add_kill(con: Any, rnd: int, killer: str, victim: str, weapon: str, t_live: float | None = 10.0,
             t_ms: int | None = None, first: bool = True, ksd: str = "attacker", vsd: str = "defender",
             kpos: tuple[float, float] = (100.0, 100.0), vpos: tuple[float, float] = (900.0, 900.0),
             game: str = G, number: int = 1) -> None:  # fmt: skip
    _insert(con, "kills", [{
        "series_id": S, "game_id": game, "session": 1, "game_number": number, "round_number": rnd,
        "t_ms": t_ms if t_ms is not None else int((t_live or 0) * 1000), "t_live_s": t_live,
        "killer_id": killer, "victim_id": victim, "weapon": weapon, "killer_side": ksd,
        "victim_side": vsd, "killer_x": kpos[0], "killer_y": kpos[1], "victim_x": vpos[0],
        "victim_y": vpos[1], "first_in_round": first}])  # fmt: skip


def add_damage(con: Any, rnd: int, attacker: str, victim: str, weapon: str, t_ms: int,
               side: str = "attacker", game: str = G, number: int = 1) -> None:  # fmt: skip
    _insert(con, "damage", [{
        "series_id": S, "game_id": game, "session": 1, "game_number": number, "round_number": rnd,
        "t_ms": t_ms, "t_live_s": t_ms / 1000, "attacker_id": attacker, "victim_id": victim, "weapon": weapon, "amount": 50,
        "attacker_side": side}])  # fmt: skip


def add_cast(con: Any, rnd: int, caster: str, ability: str, t_ms: int, pos: tuple[float, float],
             view: tuple[float, float], quality: str = "ok", game: str = G) -> None:  # fmt: skip
    _insert(con, "casts", [{
        "series_id": S, "game_id": game, "session": 1, "round_number": rnd, "in_grid": True,
        "t_ms": t_ms, "player_id": caster, "ability": ability, "slot": "ABILITY_1",
        "quality": quality, "x": pos[0], "y": pos[1], "z": 0.0, "view_x": view[0],
        "view_y": view[1], "view_z": 0.0}])  # fmt: skip


def finish(con: Any) -> Any:
    build_operator_rounds(con)
    return con
