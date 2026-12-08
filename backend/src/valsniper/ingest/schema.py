"""Pydantic models for the REAL GRID VALORANT feed (see docs/DATA_REPORT.md).

Only fields confirmed in the real files are declared. Unknown extra fields are tolerated and
ignored. Large nested state (``seriesState``) is kept as a raw dict and read through the typed
helpers below, which keeps parsing fast over 857 series.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class _Base(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)


class Node(_Base):
    """An event ``actor`` or ``target`` (DATA_REPORT section 3: ``actor.type``, ``actor.id``)."""

    type: str
    id: str
    state: dict[str, Any] | None = None
    state_delta: dict[str, Any] | None = Field(default=None, alias="stateDelta")


class Event(_Base):
    """One entry of ``events[]`` (DATA_REPORT section 1)."""

    id: str
    type: str
    action: str | None = None
    includes_full_state: bool = Field(default=False, alias="includesFullState")
    actor: Node | None = None
    target: Node | None = None
    series_state: dict[str, Any] | None = Field(default=None, alias="seriesState")

    @property
    def is_retraction(self) -> bool:
        """True for the negated variants such as ``game-!set-gameClock`` (DATA_REPORT row 1)."""
        return "!" in self.type


class Envelope(_Base):
    """One line of a ``.jsonl.zst`` series file; the only place a timestamp lives."""

    id: str
    series_id: str = Field(alias="seriesId")
    sequence_number: int = Field(alias="sequenceNumber")
    occurred_at: datetime = Field(alias="occurredAt")
    events: list[Event]

    @property
    def occurred_ms(self) -> int:
        """Envelope time in epoch milliseconds (DATA_REPORT section 7: ms precision)."""
        return round(self.occurred_at.timestamp() * 1000)


class Position(_Base):
    """A map position. The main feed has x and y only; the supplements also have z."""

    x: float
    y: float
    z: float | None = None


class PlayerSnapshot(_Base):
    """Per-player facts found anywhere inside an event (money, loadout, inventory, position)."""

    player_id: str
    name: str | None = None
    money: int | None = None
    loadout_value: int | None = None
    net_worth: int | None = None
    position: Position | None = None
    inventory: list[str] | None = None
    character: str | None = None


def _inventory_ids(raw: Any) -> list[str] | None:
    if not isinstance(raw, dict):
        return None
    return [str(i["id"]) for i in raw.get("items", []) if isinstance(i, dict) and "id" in i]


def extract_players(node: Any) -> list[PlayerSnapshot]:
    """Find player-state dicts (an ``id`` plus money, loadoutValue, inventory or position).

    Team dicts (they have ``players``) are skipped. This is how the end-of-buy-phase inventory
    is read: it lives in ``seriesState.games[].teams[].players[]`` of ``round-ended-freezetime``
    (DATA_REPORT section 6).
    """
    out: list[PlayerSnapshot] = []
    stack = [node]
    while stack:
        n = stack.pop()
        if isinstance(n, dict):
            if (
                "id" in n
                and "players" not in n
                and any(k in n for k in ("money", "loadoutValue", "inventory", "position"))
            ):
                pos = n.get("position")
                char = n.get("character")
                out.append(
                    PlayerSnapshot(
                        player_id=str(n["id"]),
                        name=n.get("name"),
                        money=n.get("money"),
                        loadout_value=n.get("loadoutValue"),
                        net_worth=n.get("netWorth"),
                        position=(
                            Position(**{k: pos[k] for k in ("x", "y", "z") if k in pos})
                            if isinstance(pos, dict) and "x" in pos and "y" in pos
                            else None
                        ),
                        inventory=_inventory_ids(n.get("inventory")),
                        character=char.get("name") if isinstance(char, dict) else None,
                    )
                )
            stack.extend(n.values())
        elif isinstance(n, list):
            stack.extend(n)
    return out


# ------------------------------------------------------------------ ability supplements
class Vec3(_Base):
    """x/y/z triple used by supplement frames."""

    x: float
    y: float
    z: float


class Frame(_Base):
    """A movement sample next to an ability cast (supplement README)."""

    offset_ms: int
    position: Vec3
    view: Vec3
    velocity: Vec3


class Interpolated(_Base):
    """The caster state interpolated to the cast moment; ``weight`` is null when extrapolated."""

    weight: float | None = None
    position: Vec3
    view: Vec3
    velocity: Vec3


class AbilityCast(_Base):
    """One line of ``val-ability-supplements/{seriesId}.jsonl.zst``."""

    series_id: str
    game_id: str
    grid_event_id: str | None = None
    in_grid: bool
    occurred_at: datetime
    player_id: str
    ability: str | None = None
    slot: str
    charges_consumed: int
    frame_before: Frame | None = None
    frame_after: Frame | None = None
    interpolated: Interpolated | None = None
    quality: str
