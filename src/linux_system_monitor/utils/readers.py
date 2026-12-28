import errno
from math import isfinite
from pathlib import Path
from typing import TextIO

# Unavailable System Resource Errors
RESOURCE_UNAVAILABLE_ERRORS = frozenset({errno.ENOENT, errno.ESRCH, errno.ENODEV, errno.ENXIO})

def _normalize_path(path: str | Path) -> Path:
    return Path(path)

def _open_file(path: str | Path) -> TextIO:
    path = _normalize_path(path)
    return path.open("r", encoding="utf-8")

def read_file(path: str | Path) -> str | None:
    try:
        with _open_file(path) as file:
            return file.read()
    except (PermissionError, UnicodeDecodeError):
        return None
    except OSError as error:
        if error.errno in RESOURCE_UNAVAILABLE_ERRORS:
            return None
        raise

def read_lines(path: str | Path) -> list[str] | None:
    content = read_file(path)

    if content is None:
        return None

    return content.splitlines()


def read_number(path: str | Path) -> int | float | None:
    content = read_file(path)

    if content is None:
        return None

    content = content.strip()

    if not content:
        return None

    try:
        return int(content)
    except ValueError:
        pass

    try:
        value = float(content)
    except ValueError:
        return None

    return value if isfinite(value) else None

def read_key_values(path: str | Path, separator: str = ":") -> dict[str, str] | None:
    if not separator:
        raise ValueError("Separator must not be empty.")

    lines = read_lines(path)

    if lines is None:
        return None

    data = {}

    for line in lines:
        if separator not in line:
            continue

        key, value = line.split(separator, 1)
        key = key.strip()
        value = value.strip()

        if not key:
            continue

        data[key] = value

    return data

def list_directory(path: str | Path) -> list[Path] | None:
    path = _normalize_path(path)

    try:
        return list(path.iterdir())
    except PermissionError:
        return None
    except OSError as error:
        if error.errno in RESOURCE_UNAVAILABLE_ERRORS:
            return None
        raise

if __name__ == "__main__":
    print("========== VALID RESOURCES ==========")

    print(read_file("/proc/uptime"))
    print((read_lines("/proc/meminfo") or [])[:3])
    print(read_number("/sys/class/net/lo/mtu"))
    print(read_key_values("/proc/meminfo"))
    print(list_directory("/sys/class/net"))

    print("========== INVALID RESOURCES ==========")

    print(read_file("/proc/not_found"))
    print(read_lines("/proc/not_found"))
    print(read_number("/proc/not_found"))
    print(read_key_values("/proc/not_found"))
    print(list_directory("/sys/not_found"))