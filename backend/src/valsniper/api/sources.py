"""Data sources for the API: the local database (live) or a committed fixture file (offline)."""

from __future__ import annotations

import math
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from valsniper.api.models import Cell, Footprint, MapOut, PlayerOut, Profile, RoundCard, TeamOut
from valsniper.llm.dossier import build_dossier
from valsniper.spatial.clustering import DISPLAY_GRID
from valsniper.spatial.transform import MapBounds, load_bounds

FOOT_GRID = 64
MIN_LISTED = 5  # Operator rounds needed to list a player
SIDES = ("attacker", "defender", "both")

PLAYERS_SQL = """
WITH n AS (
  SELECT o.player_id, count(*) AS n FROM operator_rounds o
  JOIN games g USING (series_id, game_id, session) WHERE g.valid
  GROUP BY 1 HAVING count(*) >= ?),
t AS (
  SELECT player_id, arg_max(team_id, series_id) AS team_id,
         arg_max(team_name, series_id) AS team_name, arg_max(name, series_id) AS name
  FROM players GROUP BY 1)
SELECT n.player_id, t.name, t.team_id, t.team_name, n.n
FROM n LEFT JOIN t USING (player_id) ORDER BY n.n DESC, n.player_id
"""

CARDS_SQL = """
WITH o AS (
  SELECT o.* FROM operator_rounds o JOIN games g USING (series_id, game_id, session)
  WHERE g.valid AND g.map = ? AND o.player_id = ?{side}),
fo AS (
  SELECT series_id, game_id, session, round_number, min(t_live_s) AS t
  FROM damage WHERE weapon = 'operator' AND attacker_id = ? GROUP BY ALL),
fk AS (
  SELECT series_id, game_id, session, round_number, killer_id, victim_id, weapon
  FROM kills WHERE first_in_round AND t_live_s <= 25.0)
SELECT o.series_id, o.game_number, o.round_number, o.side, o.origin, o.held_at_buy_end,
  o.op_kills, o.op_damage_events, fo.t,
  CASE WHEN fk.killer_id = o.player_id AND fk.weapon = 'operator' THEN 'opening kill'
       WHEN fk.victim_id = o.player_id AND o.held_at_buy_end THEN 'opening death' END,
  (r.winner_team_id = o.team_id), (r.plant_ms IS NOT NULL)
FROM o
JOIN rounds r ON r.series_id = o.series_id AND r.game_id = o.game_id
  AND r.session = o.session AND r.round_number = o.round_number
LEFT JOIN fo ON fo.series_id = o.series_id AND fo.game_id = o.game_id
  AND fo.session = o.session AND fo.round_number = o.round_number
LEFT JOIN fk ON fk.series_id = o.series_id AND fk.game_id = o.game_id
  AND fk.session = o.session AND fk.round_number = o.round_number
ORDER BY o.series_id, o.game_number, o.round_number
"""

POINTS_SQL = """
SELECT series_id, game_number, round_number, x, y, kind, side FROM (
  SELECT k.series_id, k.game_number, k.round_number, k.killer_x AS x, k.killer_y AS y,
         'kill' AS kind, k.killer_side AS side
  FROM kills k JOIN games g USING (series_id, game_id, session)
  WHERE g.valid AND g.map = ? AND k.weapon = 'operator' AND k.killer_id = ?
  UNION ALL
  SELECT k.series_id, k.game_number, k.round_number, k.victim_x, k.victim_y, 'death',
         k.victim_side
  FROM kills k JOIN games g USING (series_id, game_id, session)
  JOIN operator_rounds o ON o.series_id = k.series_id AND o.game_id = k.game_id
    AND o.session = k.session AND o.round_number = k.round_number
    AND o.player_id = k.victim_id AND o.held_at_buy_end
  WHERE g.valid AND g.map = ? AND k.victim_id = ?
) WHERE x IS NOT NULL AND y IS NOT NULL{side}
"""

FOOT_SQL = """
WITH pts AS (
  SELECT k.killer_x AS x, k.killer_y AS y, g.min_x, g.min_y, g.max_x, g.max_y
  FROM kills k JOIN games g USING (series_id, game_id, session)
  WHERE g.valid AND g.map = ? AND k.killer_x IS NOT NULL
  UNION ALL
  SELECT d.attacker_x, d.attacker_y, g.min_x, g.min_y, g.max_x, g.max_y
  FROM damage d JOIN games g USING (series_id, game_id, session)
  WHERE g.valid AND g.map = ? AND d.attacker_x IS NOT NULL)
SELECT least({n} - 1, greatest(0, CAST(floor((x - min_x) / (max_x - min_x) * {n}) AS INTEGER))) AS i,
       least({n} - 1, greatest(0, CAST(floor((y - min_y) / (max_y - min_y) * {n}) AS INTEGER))) AS j,
       count(*) AS c
FROM pts WHERE x BETWEEN min_x - 0.1 * (max_x - min_x) AND max_x + 0.1 * (max_x - min_x)
  AND y BETWEEN min_y - 0.1 * (max_y - min_y) AND max_y + 0.1 * (max_y - min_y)
GROUP BY 1, 2
"""


def _cell(bounds: MapBounds, x: float, y: float) -> tuple[int, int] | None:
    p = bounds.to_unit(x, y)
    if p is None:
        return None
    return min(int(p[0] * DISPLAY_GRID), DISPLAY_GRID - 1), min(
        int(p[1] * DISPLAY_GRID), DISPLAY_GRID - 1
    )


class LiveSource:
    """Reads the local DuckDB database built by ``python -m valsniper.ingest``."""

    mode = "live"

    def __init__(self, con: Any) -> None:
        self.con = con
        self.bounds = load_bounds(con)
        self._foot: dict[str, Footprint | None] = {}

    def _players(self) -> list[PlayerOut]:
        return [
            PlayerOut(player_id=r[0], name=r[1], team_id=r[2], team_name=r[3], operator_rounds=r[4])
            for r in self.con.execute(PLAYERS_SQL, [MIN_LISTED]).fetchall()
        ]

    def players(self, team: str | None = None) -> list[PlayerOut]:
        """Players with enough Operator rounds, optionally of one team."""
        return [p for p in self._players() if team is None or p.team_id == team]

    def teams(self) -> list[TeamOut]:
        """Teams of the listed players."""
        counts: Counter[tuple[str, str | None]] = Counter()
        for p in self._players():
            if p.team_id:
                counts[(p.team_id, p.team_name)] += 1
        return [
            TeamOut(team_id=t, name=n, players=c)
            for (t, n), c in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0][0]))
        ]

    def maps(self, player_id: str) -> list[MapOut]:
        """Maps the player has Operator rounds on, with the count per side."""
        rows = self.con.execute(
            "SELECT g.map, o.side, count(*) FROM operator_rounds o JOIN games g USING "
            "(series_id, game_id, session) WHERE g.valid AND o.player_id = ? AND g.map IS NOT NULL "
            "GROUP BY 1, 2",
            [player_id],
        ).fetchall()
        acc: dict[str, dict[str, int]] = defaultdict(lambda: {"attacker": 0, "defender": 0})
        for m, side, n in rows:
            if side in ("attacker", "defender"):
                acc[m][side] += n
        return sorted(
            (MapOut(map=m, **v) for m, v in acc.items()), key=lambda x: -(x.attacker + x.defender)
        )

    def profile(self, player_id: str, map_name: str, side: str) -> Profile | None:
        """Metrics, heat, hotspots and round cards for one player, map and side."""
        s = None if side == "both" else side
        bounds = self.bounds.get(map_name)
        payload = build_dossier(self.con, player_id, map_name, s)
        if payload.operator_rounds == 0 or bounds is None:
            return None
        frag = " AND side = ?" if s else ""
        params: list[Any] = [map_name, player_id, map_name, player_id] + ([s] if s else [])
        pts = self.con.execute(POINTS_SQL.format(side=frag), params).fetchall()
        heat: Counter[tuple[int, int]] = Counter()
        by_round: dict[tuple[str, int, int], list[tuple[int, int, str]]] = defaultdict(list)
        for series, gno, rno, x, y, kind, _ in pts:
            c = _cell(bounds, x, y)
            if c:
                heat[c] += 1
                by_round[(series, gno, rno)].append((*c, kind))
        cards_sql = CARDS_SQL.format(side=" AND o.side = ?" if s else "")
        cparams: list[Any] = [map_name, player_id] + ([s] if s else []) + [player_id]
        cards = []
        for r in self.con.execute(cards_sql, cparams).fetchall():
            pts_r = by_round.get((r[0], r[1], r[2]), [])
            cards.append(
                RoundCard(
                    series_id=r[0], game_number=r[1], round_number=r[2], side=r[3], origin=r[4],
                    held_at_buy_end=r[5], op_kills=r[6], op_damage_events=r[7],
                    first_contact_s=None if r[8] is None else round(r[8], 1), duel=r[9],
                    won=r[10], planted=bool(r[11]),
                    points=[Cell(i=i, j=j, v=1) for i, j, _ in pts_r], kinds=[k for *_, k in pts_r],
                )
            )  # fmt: skip
        who = next((p for p in self._players() if p.player_id == player_id), None)
        player = who or PlayerOut(player_id=player_id, operator_rounds=payload.operator_rounds)
        return Profile(
            player=player,
            payload=payload,
            heat=[Cell(i=i, j=j, v=n) for (i, j), n in sorted(heat.items())],
            rounds=cards,
        )

    def footprint(self, map_name: str) -> Footprint | None:
        """Coarse density of where fights happen on a map (drawn as an original outline)."""
        if map_name in self._foot:
            return self._foot[map_name]
        b = self.bounds.get(map_name)
        result = None
        if b is not None and b.reliable:
            rows = self.con.execute(FOOT_SQL.format(n=FOOT_GRID), [map_name, map_name]).fetchall()
            top = math.log1p(max((r[2] for r in rows), default=1))
            result = Footprint(
                map=map_name, grid=FOOT_GRID, aspect=round(b.aspect, 4),
                cells=[Cell(i=i, j=j, v=round(math.log1p(c) / top, 3)) for i, j, c in sorted(rows)],
            )  # fmt: skip
        self._foot[map_name] = result
        return result


FIXTURE_DDL = """
CREATE TABLE IF NOT EXISTS profiles (
  player_id TEXT, map TEXT, side TEXT, json TEXT, PRIMARY KEY (player_id, map, side));
CREATE TABLE IF NOT EXISTS footprints (map TEXT PRIMARY KEY, json TEXT)
"""


class FixtureStore:
    """Writes the committed demo file: aggregate profiles and coarse footprints, no raw events."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.path) as con:
            con.executescript(FIXTURE_DDL)

    def put_profile(self, side: str, profile: Profile) -> None:
        """Store a profile with the player name removed (ids only in committed fixtures)."""
        anon = profile.model_copy(
            update={"player": profile.player.model_copy(update={"name": None})}
        )
        with sqlite3.connect(self.path) as con:
            con.execute(
                "INSERT OR REPLACE INTO profiles VALUES (?,?,?,?)",
                (profile.player.player_id, profile.payload.map_name, side, anon.model_dump_json()),
            )

    def put_footprint(self, fp: Footprint) -> None:
        """Store a map footprint."""
        with sqlite3.connect(self.path) as con:
            con.execute(
                "INSERT OR REPLACE INTO footprints VALUES (?,?)", (fp.map, fp.model_dump_json())
            )


class FixtureSource:
    """Serves the committed demo file: works with no database, no GRID data, no network."""

    mode = "fixtures"

    def __init__(self, path: str | Path) -> None:
        self.profiles: dict[tuple[str, str, str], Profile] = {}
        self.footprints: dict[str, Footprint] = {}
        with sqlite3.connect(f"file:{path}?mode=ro", uri=True) as con:
            for pid, m, side, js in con.execute("SELECT player_id, map, side, json FROM profiles"):
                self.profiles[(pid, m, side)] = Profile.model_validate_json(js)
            for m, js in con.execute("SELECT map, json FROM footprints"):
                self.footprints[m] = Footprint.model_validate_json(js)

    def _players(self) -> list[PlayerOut]:
        totals: dict[str, PlayerOut] = {}
        for (pid, _m, side), prof in self.profiles.items():
            if side != "both":
                continue
            cur = totals.get(pid)
            n = prof.payload.operator_rounds + (cur.operator_rounds if cur else 0)
            totals[pid] = prof.player.model_copy(update={"operator_rounds": n})
        return sorted(totals.values(), key=lambda p: (-p.operator_rounds, p.player_id))

    def players(self, team: str | None = None) -> list[PlayerOut]:
        """Players in the fixture file."""
        return [p for p in self._players() if team is None or p.team_id == team]

    def teams(self) -> list[TeamOut]:
        """Teams in the fixture file."""
        counts: Counter[tuple[str, str | None]] = Counter()
        for p in self._players():
            if p.team_id:
                counts[(p.team_id, p.team_name)] += 1
        return [TeamOut(team_id=t, name=n, players=c) for (t, n), c in sorted(counts.items())]

    def maps(self, player_id: str) -> list[MapOut]:
        """Maps with a stored profile for the player."""
        acc: dict[str, dict[str, int]] = defaultdict(lambda: {"attacker": 0, "defender": 0})
        for (pid, m, side), prof in self.profiles.items():
            if pid == player_id and side in ("attacker", "defender"):
                acc[m][side] = prof.payload.operator_rounds
        return sorted(
            (MapOut(map=m, **v) for m, v in acc.items()), key=lambda x: -(x.attacker + x.defender)
        )

    def profile(self, player_id: str, map_name: str, side: str) -> Profile | None:
        """The stored profile or None."""
        return self.profiles.get((player_id, map_name, side))

    def footprint(self, map_name: str) -> Footprint | None:
        """The stored footprint or None."""
        return self.footprints.get(map_name)
