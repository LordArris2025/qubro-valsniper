"""Response models of the API. Numbers come from the metrics layer, never from the model."""

from __future__ import annotations

from pydantic import BaseModel, Field

from valsniper.llm.schema import CoachingBrief, DossierInput, EvidenceRef


class TeamOut(BaseModel):
    """A team that has players with Operator rounds."""

    team_id: str
    name: str | None = None
    players: int


class PlayerOut(BaseModel):
    """A player in the selector. ``name`` is only known in live mode (local database)."""

    player_id: str
    name: str | None = None
    team_id: str | None = None
    team_name: str | None = None
    operator_rounds: int


class MapOut(BaseModel):
    """A map a player has Operator rounds on, split by side."""

    map: str
    attacker: int
    defender: int


class Cell(BaseModel):
    """A 32 x 32 display cell with a count (heat) or an intensity (footprint)."""

    i: int
    j: int
    v: float


class RoundCard(BaseModel):
    """One Operator round for the drill-down; positions are coarse display cells."""

    series_id: str
    game_number: int
    round_number: int
    side: str | None = None
    origin: str | None = None
    held_at_buy_end: bool | None = None
    op_kills: int = 0
    op_damage_events: int = 0
    first_contact_s: float | None = None
    duel: str | None = None
    won: bool | None = None
    planted: bool = False
    points: list[Cell] = Field(default_factory=list)
    kinds: list[str] = Field(default_factory=list)

    @property
    def ref(self) -> EvidenceRef:
        """The evidence reference of this round."""
        return EvidenceRef(
            series_id=self.series_id, game_number=self.game_number, round_number=self.round_number
        )


class Profile(BaseModel):
    """Everything about one player, map and side except the AI text."""

    player: PlayerOut
    payload: DossierInput
    heat: list[Cell] = Field(default_factory=list)
    rounds: list[RoundCard] = Field(default_factory=list)


class Footprint(BaseModel):
    """Where fighting happens on a map: a coarse density used to draw an original outline."""

    map: str
    grid: int
    aspect: float
    cells: list[Cell]


class BriefOut(BaseModel):
    """The brief with where it came from."""

    brief: CoachingBrief
    source: str
    model: str | None = None
    origin: str | None = None
    warnings: list[str] = Field(default_factory=list)


class DossierOut(BaseModel):
    """Profile plus the written brief."""

    profile: Profile
    brief: BriefOut


class StatusOut(BaseModel):
    """What the app is running on, for the offline-demo badge."""

    mode: str
    llm: str
    players: int
    note: str
