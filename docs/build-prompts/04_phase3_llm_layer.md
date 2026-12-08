# Phase 3: LLM layer, cache, offline fixtures

Part A (architect-level): prompt and schema design. Part B (builder): client, cache, fallback.

```
Part A. Design backend/src/valsniper/llm/schema.py and prompts.py.
Input payload: player, map, side, the five metrics with n and confidence, top cluster centres, and a list of evidence round IDs (series_id, game_number, round_number).
Output schema (Pydantic): tendency_headline, map_hotspots[] (normalised x,y, label, evidence IDs), timing_window_sec, counter_utility_plan[], confidence_level, cited_rounds[].
Validator: reject any cited round not in the input; force confidence_level to follow n (>=15 high, 8 to 14 medium, <8 low); reject numbers that contradict the input metrics.
Prompt rules: "use only the supplied data", "say when the sample is small", "no claims about players' personal life or intent".

Part B. Implement llm/provider.py (interface), muse_spark.py (async httpx client, timeout, retries, key from MUSE_API_KEY, base URL from env), cache.py (SQLite keyed by player_id, map_name, dataset_hash), template.py (deterministic text built from the metrics, no network), and the provider chain: cache, then live if key present, then template.
Create .env.example (no real values). Add a script scripts/build_fixture_cache.py that fills fixtures/llm_cache/ for the demo players.

Tests: validator rejects a made-up round ID; provider chain falls back correctly when there is no key and no cache; cache hit avoids a network call (mock httpx).

Acceptance: with no key and no network, the dossier endpoint's logic returns a valid, schema-passing result from the template provider; with the fixture cache present it returns the cached model output. Commit with a tool tag.
```

PyCharm part for evidence: use the HTTP Client to call the live provider once (keep the key in `http-client.private.env.json`, which is git-ignored) and screenshot the request/response; save the response into the fixture cache.
