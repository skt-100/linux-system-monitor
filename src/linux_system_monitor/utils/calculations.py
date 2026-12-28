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


if __name__ == "__main__":
    # Normal counters
    assert calculate_delta(100, 500) == 400
    assert calculate_delta(500, 500) == 0

    # Counter resets
    assert calculate_delta(500, 100) is None
    assert calculate_delta(1000, 0) is None

    # Counter wraparound
    assert calculate_delta(4294967295, 10) is None

    # Rate after reset
    assert calculate_rate(500, 100, 1.0) is None
    assert calculate_rate(1000, 0, 2.0) is None

    # Recovery after reset
    assert calculate_delta(0, 250) == 250
    assert calculate_rate(100, 400, 1.0) == 300.0

    print("All counter reset tests passed!")
