"""Prevent accidental reuse of a private store across firms on a trusted filesystem."""
import json
import os
from pathlib import Path


def validate_firm(firm: str) -> None:
    if (not firm.strip() or firm.strip() in {".", ".."} or "/" in firm or "\\" in firm
            or not firm.isprintable()):
        raise ValueError("firm name must be a single printable path component")


def check_firm(store: Path, firm: str, *, bind: bool = True) -> None:
    validate_firm(firm)
    marker = store / ".firm.json"
    if store.is_symlink():
        raise ValueError("firm store must not be a link")

    def verify(path: Path) -> None:
        if path.is_symlink():
            raise ValueError("firm identity must not be a link")
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            raise ValueError("cannot verify firm identity") from None
        if not isinstance(record, dict) or not isinstance(record.get("firm"), str):
            raise ValueError("invalid firm identity")
        if record["firm"] != firm:
            raise ValueError("store belongs to a different firm")

    summary = store / "summary.json"
    if summary.exists() or summary.is_symlink():
        verify(summary)
    if marker.exists() or marker.is_symlink():
        verify(marker)
    elif bind:
        store.mkdir(mode=0o700, parents=True, exist_ok=True)
        try:
            fd = os.open(marker, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            verify(marker)
        else:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump({"firm": firm}, f)


def permission_counts(store: Path, firm: str) -> dict[str, int]:
    """Read identity metadata and POSIX modes only. Never follow directory links."""
    import stat

    if not store.is_dir() or store.is_symlink():
        raise ValueError("expected an existing direct store directory")
    check_firm(store, firm, bind=False)
    if not any((store / name).is_file() for name in (".firm.json", "summary.json")):
        raise ValueError("cannot confirm store identity")
    if os.name != "posix":
        raise ValueError("store permission checks require POSIX modes")
    counts = dict(shared_modes=0, other_owners=0, links=0, special_files=0)
    pending = [store]
    while pending:
        path = pending.pop()
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode):
            counts["links"] += 1
            continue
        if stat.S_ISDIR(info.st_mode):
            pending.extend(path.iterdir())
        elif not stat.S_ISREG(info.st_mode):
            counts["special_files"] += 1
        counts["shared_modes"] += bool(info.st_mode & 0o077)
        counts["other_owners"] += info.st_uid != os.geteuid()
    return counts
