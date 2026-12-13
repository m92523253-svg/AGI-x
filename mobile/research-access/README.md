# XAT public research feature

The guarded build overlay adds a Research screen to XAT 0.3.0.

- Public web search: DuckDuckGo HTML results.
- Scientific paper discovery: OpenAlex works API.
- Displays source title, publisher/domain, excerpts, source URL and retrieval timestamp.
- Opens exact source URLs in the user's browser.
- Saves source records in the existing local SQLite entries table.
- Uses only the Android Internet permission; no API key or credential is embedded in the APK.
- Search requests are made only after the user explicitly submits a query.

Current limitations: no connected language model, no AI-written deep-research synthesis, no automated truth adjudication for conflicting claims, and no promise that third-party public search endpoints are always available. Search results are leads; verify claims at their original sources.

The reviewed 0.2 source archive remains unchanged. The build workflow applies guarded changes to the extracted working tree and builds version 0.3.0 on this branch.
