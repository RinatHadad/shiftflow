from typing import Any


class Problem(Exception):
    def __init__(self, status: int, message: str = "", code: str = "", **extra: Any):
        self.status = status
        name = {
            401: "UNAUTHENTICATED",
            403: "FORBIDDEN",
            404: "NOT_FOUND",
            405: "METHOD_NOT_ALLOWED",
            409: "CONFLICT",
            422: "VALIDATION_ERROR",
            500: "INTERNAL_ERROR",
        }[status]
        self.detail = {
            "code": code or name,
            "message": message or name.replace("_", " ").capitalize(),
            **extra,
        }
