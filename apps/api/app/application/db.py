"""Shared PostgreSQL connection helper.

Every connection gets a bounded connect timeout so a slow or unreachable
database fails fast with a clear error instead of hanging the request until the
hosting platform kills it.
"""
from __future__ import annotations

import os

import psycopg

_DEFAULT_CONNECT_TIMEOUT_SECONDS = 10


def _connect_timeout() -> int:
    raw = os.getenv("TEI_DB_CONNECT_TIMEOUT_SECONDS", "")
    try:
        value = int(raw)
    except ValueError:
        return _DEFAULT_CONNECT_TIMEOUT_SECONDS
    return value if value > 0 else _DEFAULT_CONNECT_TIMEOUT_SECONDS


def connect_database(database_url: str, **kwargs) -> psycopg.Connection:
    kwargs.setdefault("connect_timeout", _connect_timeout())
    return psycopg.connect(database_url, **kwargs)
