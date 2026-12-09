# HTTP Client checks (PyCharm)
1. Create `http/http-client.private.env.json` (git-ignored) with `{"dev": {"MUSE_API_KEY": "..."}}`.
2. Set the real base URL in `http-client.env.json`.
3. Run `muse-live-check.http`, screenshot request and response, and log the session in
   `docs/evidence/EVIDENCE_LOG.md`.
4. If the real shape differs from the assumed chat-completions one, fix `llm/muse_spark.py`.
