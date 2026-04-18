import pytest
from app.services.nl_to_sql import NLToSQLService
from app.core.exceptions import LLMError

service = NLToSQLService()


def test_parse_valid_response():
    raw = (
        "SQL: SELECT id, email FROM users LIMIT 50\n"
        "EXPLANATION: This query returns all users.\n"
        "READONLY: true"
    )
    result = service._parse_response(raw)
    assert "SELECT" in result.sql
    assert result.is_readonly is True
    assert "users" in result.explanation.lower()


def test_parse_write_query():
    raw = (
        "SQL: UPDATE users SET role = 'editor' WHERE id = '123'\n"
        "EXPLANATION: Updates a user's role.\n"
        "READONLY: false"
    )
    result = service._parse_response(raw)
    assert result.is_readonly is False


def test_parse_missing_sql_raises():
    with pytest.raises(LLMError):
        service._parse_response("This is not the right format at all.")


def test_parse_defaults_to_readonly_when_missing():
    raw = "SQL: SELECT 1\nEXPLANATION: Simple query."
    result = service._parse_response(raw)
    assert result.is_readonly is True
