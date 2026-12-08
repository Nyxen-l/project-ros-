"""Small, dependency-free helpers for rendering chat transcript metadata."""
from datetime import datetime


def format_message_timestamp(moment: datetime | None = None) -> str:
    """Return a compact local-time label for a transcript message."""
    if moment is None:
        moment = datetime.now().astimezone()
    if not isinstance(moment, datetime):
        raise TypeError("moment must be a datetime or None.")
    return moment.strftime("%H:%M")
