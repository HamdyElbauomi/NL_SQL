import pytest
from app.services.sql_safety import SafetyValidator
from app.core.exceptions import SafetyViolationError

validator = SafetyValidator()


def test_valid_select():
    op = validator.validate("SELECT id, email FROM users LIMIT 10")
    assert op == "SELECT"


def test_blocks_drop():
    with pytest.raises(SafetyViolationError) as exc:
        validator.validate("DROP TABLE users")
    assert exc.value.detail["code"] == "BLOCKED_STATEMENT"


def test_blocks_truncate():
    with pytest.raises(SafetyViolationError):
        validator.validate("TRUNCATE TABLE users")


def test_blocks_delete_without_where():
    with pytest.raises(SafetyViolationError) as exc:
        validator.validate("DELETE FROM users")
    assert exc.value.detail["code"] == "DELETE_WITHOUT_WHERE"


def test_allows_delete_with_where():
    op = validator.validate("DELETE FROM users WHERE id = '123'")
    assert op == "DELETE"


def test_blocks_update_without_where():
    with pytest.raises(SafetyViolationError) as exc:
        validator.validate("UPDATE users SET role = 'admin'")
    assert exc.value.detail["code"] == "UPDATE_WITHOUT_WHERE"


def test_allows_update_with_where():
    op = validator.validate("UPDATE users SET role = 'editor' WHERE id = '123'")
    assert op == "UPDATE"


def test_blocks_disallowed_function():
    with pytest.raises(SafetyViolationError) as exc:
        validator.validate("SELECT pg_read_file('/etc/passwd')")
    assert exc.value.detail["code"] == "DISALLOWED_FUNCTION"


def test_blocks_cannot_generate():
    with pytest.raises(SafetyViolationError) as exc:
        validator.validate("CANNOT_GENERATE")
    assert exc.value.detail["code"] == "CANNOT_GENERATE"


def test_valid_insert():
    op = validator.validate("INSERT INTO users (email, hashed_password, role) VALUES ('a@b.com', 'hash', 'viewer')")
    assert op == "INSERT"


def test_select_with_join():
    op = validator.validate("""
        SELECT u.email, q.nl_input
        FROM users u
        JOIN query_logs q ON q.user_id = u.id
        LIMIT 20
    """)
    assert op == "SELECT"
