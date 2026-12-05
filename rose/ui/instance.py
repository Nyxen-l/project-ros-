"""Single-instance lock for the ROSE desktop HUD."""

from pathlib import Path
from typing import Callable


def acquire_instance_lock(
    data_directory: str | Path,
    *,
    lock_factory: Callable[[str], object] | None = None,
):
    """Acquire the lock in the per-user app-data directory.

    Returns the locked QLockFile-like object, or None if another HUD owns it.
    Qt is imported lazily so the core package remains usable without PyQt6.
    """
    directory = Path(data_directory)
    directory.mkdir(parents=True, exist_ok=True)
    if lock_factory is None:
        try:
            from PyQt6.QtCore import QLockFile
        except ImportError as error:
            raise RuntimeError(
                "The ROSE single-instance guard requires the desktop extra."
            ) from error
        lock_factory = QLockFile

    lock = lock_factory(str(directory / "rose-desktop.lock"))
    if not lock.tryLock(0):
        return None
    return lock
