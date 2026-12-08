"""Authenticated actor context and stable workflow errors.

Global grants apply across issuers; issuer grants are restricted to their
explicit issuer code. Request payloads and JWT user metadata never supply roles.
"""
from collections.abc import Iterable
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
    issuer_roles: tuple[tuple[str, Role], ...] = ()

    def __post_init__(self) -> None:
        if not self.actor_id or not self.actor_id.strip():
            raise ValueError("actor_id is required")
        if not self.correlation_id or not self.correlation_id.strip():
            raise ValueError("correlation_id is required")
        for issuer_code, role in self.issuer_roles:
            if not issuer_code or issuer_code.strip() != issuer_code:
                raise ValueError("issuer-scoped role requires a normalized issuer_code")
            if not isinstance(role, Role):
                raise ValueError("issuer-scoped role must be a Role")

    def has_any_role_for_issuer(self, allowed: Iterable[Role], issuer_code: str) -> bool:
        allowed_set = frozenset(allowed)
        return bool(self.roles & allowed_set) or any(
            code == issuer_code and role in allowed_set
            for code, role in self.issuer_roles
        )

    @property
    def role_labels(self) -> tuple[str, ...]:
        labels = {role.value for role in self.roles}
        labels.update(f"{role.value}@{issuer}" for issuer, role in self.issuer_roles)
        return tuple(sorted(labels))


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
