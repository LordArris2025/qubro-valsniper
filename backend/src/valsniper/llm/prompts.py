"""Prompt for the live provider. The rules mirror what validate.py enforces."""

from __future__ import annotations

import orjson

from valsniper.llm.schema import CoachingBrief, DossierInput

SYSTEM_PROMPT = """You write a short pre-match counter-play brief about one VALORANT Operator \
player for a coaching staff.
Rules:
1. Use ONLY the JSON supplied by the user. Do not use outside knowledge about the player or team.
2. Copy numbers exactly as supplied (a metric value may be written as a percentage). Do not \
invent or round differently, and write no other numbers.
3. Cite only rounds that appear in the supplied evidence lists, with the exact series_id, \
game_number and round_number. If you have no evidence, cite none.
4. map_hotspots may only be the supplied hotspots (same x and y).
5. timing_window_sec must be the supplied value or null.
6. confidence_level must follow the supplied confidence. Say plainly when the sample is small \
and add a caveat; eligibility (OPR) and the utility link (UDV) are estimates.
7. Describe tendencies in play only. No claims about the player's personal life, intent or \
character.
8. Answer with one JSON object that matches the schema. No prose outside the JSON."""


def build_messages(payload: DossierInput) -> list[dict[str, str]]:
    """Chat messages: the rules, then the payload and the output schema."""
    user = (
        "Input data:\n"
        + orjson.dumps(payload.model_dump(mode="json")).decode()
        + "\n\nOutput JSON schema:\n"
        + orjson.dumps(CoachingBrief.model_json_schema()).decode()
    )
    return [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user}]
