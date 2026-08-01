"""Utilidades de fecha y hora.

Este módulo pertenece a utilidades transversales. Centraliza la obtención de la
hora actual para mantener consistencia en auditoría y modelos.
"""

from datetime import UTC, datetime


def utc_now():
    """Retorna fecha/hora UTC sin tzinfo compatible con db.DateTime."""

    return datetime.now(UTC).replace(tzinfo=None)
