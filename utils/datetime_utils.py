from datetime import UTC, datetime


def utc_now():
    """Retorna la fecha/hora actual en UTC sin tzinfo para compatibilidad con db.DateTime."""
    return datetime.now(UTC).replace(tzinfo=None)
