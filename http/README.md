# HTTP Client checks (PyCharm)
The request shape comes from the official docs (https://dev.meta.ai/docs). It is confirmed only
when a real call succeeds.
1. Create `http/http-client.private.env.json` (git-ignored): `{"dev": {"MUSE_API_KEY": "..."}}`.
2. Run `muse-live-check.http`; the expected answer is `choices[0].message.content` = `{"ok": true}`.
3. Screenshot request and response (hide the key) and log the session in `docs/evidence/EVIDENCE_LOG.md`.
4. For the full grounded call use `python scripts/check_muse_live.py` (key from your shell, never printed).
