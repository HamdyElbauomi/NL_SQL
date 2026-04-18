import sqlglot
from sqlglot import exp
from app.core.exceptions import SafetyViolationError

BLOCKED_NODE_TYPES = (
    exp.Drop,
    exp.TruncateTable,
    exp.Alter,
    exp.Command,   # Catches raw COPY, VACUUM, etc.
)

DISALLOWED_FUNCTIONS = {
    "pg_read_file", "pg_ls_dir", "pg_read_binary_file",
    "lo_import", "lo_export", "copy",
    "dblink", "dblink_exec",
}

MAX_SUBQUERY_DEPTH = 3


class SafetyValidator:

    def validate(self, sql: str) -> str:
        """
        Parses and validates SQL. Returns detected operation type (SELECT, INSERT, etc.).
        Raises SafetyViolationError for any blocked pattern.
        """
        if not sql or sql.strip().upper().startswith("CANNOT_GENERATE"):
            raise SafetyViolationError("CANNOT_GENERATE", "The AI could not generate a valid SQL query.")

        try:
            ast = sqlglot.parse_one(sql, dialect="postgres")
        except Exception as e:
            raise SafetyViolationError("PARSE_ERROR", f"Could not parse SQL: {e}")

        self._check_blocked_statements(ast)
        self._check_delete_without_where(ast)
        self._check_update_without_where(ast)
        self._check_disallowed_functions(ast)
        self._check_subquery_depth(ast)

        return self._detect_operation(ast)

    def _check_blocked_statements(self, ast):
        for node in ast.walk():
            if isinstance(node, BLOCKED_NODE_TYPES):
                raise SafetyViolationError(
                    "BLOCKED_STATEMENT",
                    f"{type(node).__name__.upper()} statements are not permitted.",
                )

    def _check_delete_without_where(self, ast):
        for node in ast.walk():
            if isinstance(node, exp.Delete):
                if not node.find(exp.Where):
                    raise SafetyViolationError(
                        "DELETE_WITHOUT_WHERE",
                        "DELETE without a WHERE clause is blocked — it would delete all rows.",
                    )

    def _check_update_without_where(self, ast):
        for node in ast.walk():
            if isinstance(node, exp.Update):
                if not node.find(exp.Where):
                    raise SafetyViolationError(
                        "UPDATE_WITHOUT_WHERE",
                        "UPDATE without a WHERE clause is blocked — it would update all rows.",
                    )

    def _check_disallowed_functions(self, ast):
        for node in ast.walk():
            if isinstance(node, (exp.Anonymous, exp.Func)):
                name = getattr(node, "name", "") or ""
                if name.lower() in DISALLOWED_FUNCTIONS:
                    raise SafetyViolationError(
                        "DISALLOWED_FUNCTION",
                        f"The function '{name}' is not permitted.",
                    )

    def _check_subquery_depth(self, ast, max_depth: int = MAX_SUBQUERY_DEPTH):
        def _depth(node, current=0):
            if isinstance(node, exp.Subquery):
                current += 1
            if current > max_depth:
                raise SafetyViolationError(
                    "SUBQUERY_TOO_DEEP",
                    f"Queries with more than {max_depth} levels of nesting are not allowed.",
                )
            for child in node.args.values():
                if isinstance(child, exp.Expression):
                    _depth(child, current)
        _depth(ast)

    def _detect_operation(self, ast) -> str:
        if isinstance(ast, exp.Select):
            return "SELECT"
        if isinstance(ast, exp.Insert):
            return "INSERT"
        if isinstance(ast, exp.Update):
            return "UPDATE"
        if isinstance(ast, exp.Delete):
            return "DELETE"
        return "UNKNOWN"
