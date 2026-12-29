"""Postgres backend that waits for a sleeping database to wake up.

Railway puts the idle database to sleep to save cost. The first request after
that wakes it, and for a few seconds connections are refused. Instead of
failing that request, retry the connection for up to DB_WAKE_SECONDS.
"""
import os
import time

from django.db import OperationalError
from django.db.backends.postgresql import base

WAKE_SECONDS = float(os.getenv("DB_WAKE_SECONDS", "40"))


class DatabaseWrapper(base.DatabaseWrapper):
    def get_new_connection(self, conn_params):
        deadline = time.monotonic() + WAKE_SECONDS
        delay = 0.5
        while True:
            try:
                return super().get_new_connection(conn_params)
            except Exception as exc:  # psycopg raises its own OperationalError
                if time.monotonic() + delay > deadline or not _is_connect_error(exc):
                    raise
                time.sleep(delay)
                delay = min(delay * 1.5, 3.0)


def _is_connect_error(exc):
    if isinstance(exc, OperationalError):
        return True
    return type(exc).__name__ == "OperationalError"
