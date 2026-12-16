\"\"\"Starter contract-test checklist; expand into executable adapter tests.

Keep these tests offline with a fake urlopen transport. Real Supabase tests
belong in a separate opt-in integration suite using a dedicated test project.
\"\"\"

def test_contract_cases_to_implement():
    cases = [
        "valid request builds /rest/v1 URL and required server-side headers",
        "secret key never appears in exception text or logs",
        "HTTP 401 and 403 fail permanently without retry loops",
        "HTTP 408, 429 and 5xx use bounded retry with jitter",
        "timeouts and connection resets are classified as transient",
        "malformed JSON and unexpected response shape fail closed",
        "missing exact Content-Range count fails closed",
        "job submission is idempotent under retry using a stable job ID",
        "completion update persists status/result/timestamps atomically",
        "stale worker cannot overwrite a newer attempt",
        "concurrent claim attempts do not claim one job twice",
    ]
    assert len(cases) == 11
