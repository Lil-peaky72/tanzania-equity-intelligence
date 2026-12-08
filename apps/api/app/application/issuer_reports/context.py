"""Authenticated actor context and stable workflow errors.

Identity is supplied by trusted server-side authentication, never by request
JSON. Role names are provisional until the identity/role security review
recorded in the Phase 3 plan is complete.
"""
from dataclasses import dataclass
from enum import StrEnum


class Role(StrEnum):
    ANALYST = "analyst"
    VALIDATOR = "validator"
    REVIEWER = "reviewer"
    DATA_ADMIN = "data_admin"
    READER = "reader"


@dataclass(frozen=True)
class ActorContext:
    actor_id: str
    roles: frozenset[Role]
    correlation_id: str

    def __post_init__(self) -> None:
        if not self.actor_id or not self.actor_id.strip():
            raise ValueError("actor_id is required")
        if not self.correlation_id or not self.correlation_id.strip():
            raise ValueError("correlation_id is required")


class WorkflowError(Exception):
    """Base class; ``code`` is a stable machine-readable identifier."""

    code = "workflow_error"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class AuthorizationError(WorkflowError):
    code = "forbidden"


class NotFoundError(WorkflowError):
    code = "not_found"


class ConflictError(WorkflowError):
    code = "conflict"


class InvalidInputError(WorkflowError):
    code = "invalid_input"
