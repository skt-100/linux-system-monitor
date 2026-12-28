from collections.abc import Iterable
from math import isfinite
from statistics import fmean


def calculate_delta(previous: int | None, current: int | None) -> int | None:
    if previous is None or current is None:
        return None

    if current < previous:
        return None

    return current - previous


def calculate_elapsed_time(
    previous: float | None, current: float | None
) -> float | None:
    if previous is None or current is None:
        return None

    if not isfinite(previous) or not isfinite(current):
        return None

    if current < previous:
        return None

    return current - previous


def calculate_rate(
    previous: int | None, current: int | None, elapsed: float | None
) -> float | None:
    if elapsed is None or not isfinite(elapsed) or elapsed <= 0:
        return None

    delta = calculate_delta(previous, current)

    if delta is None:
        return None

    return delta / elapsed


def calculate_percentage(part: float | None, total: float | None) -> float | None:
    if part is None or total is None:
        return None

    if not isfinite(part) or not isfinite(total):
        return None

    if part < 0 or total <= 0:
        return None

    return (part / total) * 100


def calculate_average(values: Iterable[float | None]) -> float | None:
    valid_values = [value for value in values if value is not None and isfinite(value)]

    if not valid_values:
        return None

    return fmean(valid_values)


def calculate_min_max(values: Iterable[float | None]) -> tuple[float, float] | None:
    valid_values = [value for value in values if value is not None and isfinite(value)]

    if not valid_values:
        return None

    return min(valid_values), max(valid_values)


def normalize_value(
    value: float | None, minimum: float | None, maximum: float | None
) -> float | None:
    if value is None or minimum is None or maximum is None:
        return None

    if not isfinite(value) or not isfinite(minimum) or not isfinite(maximum):
        return None

    if maximum <= minimum:
        return None

    return (value - minimum) / (maximum - minimum)


def clamp(
    value: float | None, minimum: float = 0.0, maximum: float = 1.0
) -> float | None:
    if value is None:
        return None

    if not isfinite(value) or not isfinite(minimum) or not isfinite(maximum):
        return None

    if minimum > maximum:
        return None

    return max(minimum, min(value, maximum))
