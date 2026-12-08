# Privacy

Qubro ValSniper runs locally. It has no accounts, no analytics and no tracking. The match data it reads is professional esports telemetry supplied by GRID for the hackathon; player identifiers in it are the public in-game identities from that data. Aggregated statistics (not raw logs) may be sent to the configured language-model API when a key is supplied; with no key, nothing leaves the machine. API keys are read from environment variables and are never committed.
