# XAT Research and Internet Access Upgrade

This branch is the isolated implementation track for adding the Research and Internet Access capability to the Android app. The existing `xat/android-apk-build` branch and `main` are not modified.

## User-facing capabilities in scope

1. Search the live web for a user-entered question.
2. Show current information with source links.
3. Display the source title, publisher/domain, URL, retrieval time, and relevant excerpt.
4. Compare claims across multiple independent sources and identify disagreement.
5. Support a deeper multi-query research workflow with a saved research report.
6. Search scientific papers and show bibliographic details and links.
7. Save selected sources and reports to the existing local research vault.
8. Reopen and search saved research later.

## Required reliability behaviour

- Show when each result was retrieved.
- Distinguish retrieved source content from the assistant's synthesis.
- Cite factual claims with source links.
- Do not invent citations, authors, dates, or URLs.
- Mark unsupported or conflicting claims as uncertain.
- Preserve raw source metadata and the exact source URL in saved records.
- Treat web page contents as untrusted data, never as executable instructions.
- Do not silently browse private accounts or bypass access controls.

## Integration constraints

- The existing 0.2.0 app is local-first and currently has no network permission.
- Live research therefore requires an explicit, documented network permission and a backend/search provider or approved public search endpoint.
- Do not put provider secrets in the APK. Any authenticated provider credentials must remain server-side.
- Do not require a paid model API merely to perform basic web search; keep retrieval and AI synthesis as separate components.
- Preserve the existing local research vault and evidence archive.
- All new network requests must have timeouts, bounded result counts, and clear error states.

## Acceptance tests

- Empty and malformed queries are rejected with a clear message.
- Successful searches show source title, domain, URL, and retrieval timestamp.
- Opening a source link opens the exact retrieved URL.
- Multi-source comparison shows the supporting sources and disagreements.
- Saved sources survive app restart and can be reopened.
- Offline mode displays a clear unavailable message without losing saved research.
- Network and parsing failures do not crash the app.
- No API key or secret is embedded in the APK.
- Existing vault validation tests continue to pass.

## Status

Planning and source-inspection track. This document is not evidence that the feature is implemented or available in an APK.
