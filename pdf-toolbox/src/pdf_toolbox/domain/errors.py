"""Stable error codes and user-safe error representation."""
from __future__ import annotations

from dataclasses import dataclass


class ErrorCode:
    INPUT_NOT_FOUND = "INPUT_NOT_FOUND"
    INPUT_CHANGED_DURING_TASK = "INPUT_CHANGED_DURING_TASK"
    PDF_ENCRYPTED_PASSWORD_REQUIRED = "PDF_ENCRYPTED_PASSWORD_REQUIRED"
    PDF_UNSUPPORTED_FEATURE = "PDF_UNSUPPORTED_FEATURE"
    PDF_PARSE_FAILED = "PDF_PARSE_FAILED"
    OUTPUT_CONFLICT = "OUTPUT_CONFLICT"
    OUTPUT_VALIDATION_FAILED = "OUTPUT_VALIDATION_FAILED"
    ENGINE_UNAVAILABLE = "ENGINE_UNAVAILABLE"
    ENGINE_CRASHED = "ENGINE_CRASHED"
    CANCELLED_BEFORE_COMMIT = "CANCELLED_BEFORE_COMMIT"
    TRANSACTION_RECOVERY_REQUIRED = "TRANSACTION_RECOVERY_REQUIRED"
    POLICY_DENIED = "POLICY_DENIED"
    INVALID_PARAMS = "INVALID_PARAMS"


@dataclass
class ToolError(Exception):
    code: str
    safe_message: str
    retryable: bool = False
    details_ref: str | None = None

    def __str__(self) -> str:
        return f"[{self.code}] {self.safe_message}"
