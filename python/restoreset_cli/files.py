"""Size-limited local file reads shared by collectors and recovery plans."""
import hashlib
import os
from pathlib import Path, PurePosixPath
import stat
MAX_FILE = 64 * 1024 * 1024

def regular_hashes(path: Path) -> tuple[str, str, int]:
    """Bound the read, reject special files, and notice mutations of the open file."""
    if not hasattr(os, "O_NOFOLLOW"):
        raise ValueError("this scanner requires O_NOFOLLOW on Linux or macOS")
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(descriptor, "rb") as handle:
        before = os.fstat(handle.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_size > MAX_FILE:
            raise ValueError("input must be a regular file of at most 64 MiB")
        md5, sha = hashlib.md5(), hashlib.sha256()
        size = 0
        while block := handle.read(1024 * 1024):
            size += len(block)
            if size > MAX_FILE:
                raise ValueError("file grew beyond the 64 MiB input budget")
            md5.update(block)
            sha.update(block)
        after = os.fstat(handle.fileno())
        if (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (after.st_size, after.st_mtime_ns, after.st_ctime_ns):
            raise ValueError("input changed while hashing; supply a frozen copy")
    return md5.hexdigest(), sha.hexdigest(), size


def checked_path(root: Path, relative: str) -> Path:
    if not isinstance(relative, str) or not relative or "\\" in relative or "\x00" in relative:
        raise ValueError("a relative POSIX document filename is required")
    parts = PurePosixPath(relative).parts
    if relative.startswith("/") or any(p in (".", "..") for p in relative.split("/")):
        raise ValueError("absolute paths and traversal are unsupported")
    if len(relative) > 1024 or len(parts) > 16:
        raise ValueError("document path exceeds the scanner budget")
    current = root
    for part in parts:
        current = current / part
        if current.is_symlink():
            raise ValueError("symlink document paths are unsupported")
    return current

