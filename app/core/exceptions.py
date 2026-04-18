from fastapi import HTTPException


class SafetyViolationError(HTTPException):
    def __init__(self, code: str, message: str):
        super().__init__(
            status_code=422,
            detail={"code": code, "message": message},
        )


class PendingQueryNotFound(HTTPException):
    def __init__(self):
        super().__init__(status_code=404, detail="Pending query not found or expired (5 min timeout).")


class PermissionDenied(HTTPException):
    def __init__(self, detail: str = "Permission denied"):
        super().__init__(status_code=403, detail=detail)


class LLMError(HTTPException):
    def __init__(self, detail: str = "Failed to generate SQL from the LLM"):
        super().__init__(status_code=502, detail=detail)
