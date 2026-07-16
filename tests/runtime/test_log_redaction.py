import json

from runtime.logging_config import redact_sensitive


def test_log_redaction_never_exposes_secret():
    value = {"api_key": "sk-secret", "nested": {"password": "correct123"}}
    rendered = json.dumps(redact_sensitive(value))
    assert "sk-secret" not in rendered
    assert "correct123" not in rendered


def test_authorization_header_is_redacted_case_insensitively():
    rendered = redact_sensitive({"Authorization": "Bearer abcdef"})
    assert rendered["Authorization"] == "***REDACTED***"
