# Test layout

- `unit/`: isolated validation, formatting, and tool-policy tests.
- `contract/`: HTTP adapter behavior using `respx`; no real OpenFic process.
- `integration/`: opt-in tests against an isolated OpenFic test instance only.
- `fixtures/`: static API response fixtures that contain no user data or credentials.

Integration tests must never target a user's production OpenFic data directory.
