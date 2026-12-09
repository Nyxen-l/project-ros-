"""Dependency-free helpers for desktop chat transcript rendering."""
from datetime import datetime
from html import escape


_MESSAGE_STYLES = {
    "user": ("#9bdbea", "#13283a"),
    "rose": ("#f08aa2", "#2a1728"),
    "error": ("#ff9a86", "#351d25"),
}


def format_message_timestamp(moment: datetime | None = None) -> str:
    """Return a compact local-time label for a transcript message."""
    if moment is None:
        moment = datetime.now().astimezone()
    if not isinstance(moment, datetime):
        raise TypeError("moment must be a datetime or None.")
    return moment.strftime("%H:%M")


def render_message_html(
    speaker: str,
    content: str,
    css_class: str = "rose",
    moment: datetime | None = None,
) -> str:
    """Render an escaped, color-coded transcript bubble as safe HTML."""
    if not isinstance(speaker, str) or not isinstance(content, str):
        raise TypeError("speaker and content must be strings.")
    color, background = _MESSAGE_STYLES.get(css_class, ("#dbe4f2", "#172033"))
    safe_speaker = escape(speaker)
    safe_content = escape(content).replace("\n", "<br>")
    timestamp = format_message_timestamp(moment)
    return (
        f'<div style="margin:8px 0;padding:10px 12px;'
        f'background:{background};border-left:3px solid {color};border-radius:8px">'
        f'<b style="color:{color}">{safe_speaker}</b> '
        f'<span style="color:#8291a9;font-size:10px">{timestamp}</span><br>'
        f'<span style="color:#e7edf7">{safe_content}</span></div>'
    )
