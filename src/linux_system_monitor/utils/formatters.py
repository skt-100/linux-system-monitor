from math import isfinite

# Formatting Constants
BYTE_UNITS = ("B", "KiB", "MiB", "GiB", "TiB")
BIT_RATE_UNITS = ("bps", "Kbps", "Mbps", "Gbps", "Tbps")
NUMBER_UNITS = ("K", "M", "B", "T")
PROCESS_STATES = {
    "R": "Running",
    "S": "Sleeping",
    "D": "Disk Sleep",
    "Z": "Zombie",
    "T": "Stopped",
    "t": "Tracing Stop",
    "X": "Dead",
    "I": "Idle",
}
UNAVAILABLE = "N/A"
ELLIPSIS = "…"


def _is_unavailable(value: object) -> bool:
    if value is None:
        return True

    return isinstance(value, float) and not isfinite(value)


def format_bytes(value: float | None, precision: int = 2) -> str:
    if _is_unavailable(value):
        return UNAVAILABLE

    for unit in BYTE_UNITS:
        if abs(value) < 1024 or unit == BYTE_UNITS[-1]:
            break

        value /= 1024

    return f"{value:.{precision}f} {unit}"


def format_bytes_per_second(value: float | None, precision: int = 2) -> str:
    if _is_unavailable(value):
        return UNAVAILABLE

    return f"{format_bytes(value, precision)}/s"


def format_bits_per_second(value: float | None, precision: int = 2) -> str:
    if _is_unavailable(value):
        return UNAVAILABLE

    for unit in BIT_RATE_UNITS:
        if abs(value) < 1000 or unit == BIT_RATE_UNITS[-1]:
            break

        value /= 1000

    return f"{value:.{precision}f} {unit}"


def format_duration(value: float | None) -> str:
    if _is_unavailable(value) or value < 0:
        return UNAVAILABLE

    seconds = int(value)

    days, seconds = divmod(seconds, 86400)
    hours, seconds = divmod(seconds, 3600)
    minutes, seconds = divmod(seconds, 60)

    time_str = f"{hours:02d}:{minutes:02d}:{seconds:02d}"

    if days > 0:
        return f"{days}d {time_str}"

    return time_str


def format_frequency(value: float | None, precision: int = 2) -> str:
    if _is_unavailable(value) or value < 0:
        return UNAVAILABLE

    if value >= 1_000_000:
        return f"{value / 1_000_000:.{precision}f} GHz"

    return f"{value / 1_000:.{precision}f} MHz"


def format_percentage(value: float | None, precision: int = 2) -> str:
    if _is_unavailable(value):
        return UNAVAILABLE

    return f"{value:.{precision}f}%"


def format_temperature(value: float | None, precision: int = 1) -> str:
    if _is_unavailable(value):
        return UNAVAILABLE

    return f"{value:.{precision}f}°C"


def format_latency(value: float | None, precision: int = 2) -> str:
    if _is_unavailable(value) or value < 0:
        return UNAVAILABLE

    if 0 < value < 1:
        return f"{value * 1000:.{precision}f} µs"

    if value >= 1000:
        return f"{value / 1000:.{precision}f} s"

    return f"{value:.{precision}f} ms"


def format_number(value: float | None, precision: int = 2) -> str:
    if _is_unavailable(value):
        return UNAVAILABLE

    if abs(value) < 1000:
        return str(value)

    for unit in NUMBER_UNITS:
        value /= 1000

        if abs(value) < 1000 or unit == NUMBER_UNITS[-1]:
            break

    return f"{value:.{precision}f}{unit}"


def format_process_state(state: str | None) -> str:
    if state is None:
        return UNAVAILABLE

    return PROCESS_STATES.get(state.strip(), "Unknown")


def truncate_text(text: str | None, width: int) -> str:
    if width <= 0:
        return ""

    if text is None:
        text = UNAVAILABLE

    if len(text) <= width:
        return text

    return text[: width - 1] + ELLIPSIS


if __name__ == "__main__":
    # Storage
    assert format_bytes(1024) == "1.00 KiB"
    assert format_bytes(1048576) == "1.00 MiB"

    # Transfer Rates
    assert format_bytes_per_second(1024) == "1.00 KiB/s"
    assert format_bits_per_second(1000000) == "1.00 Mbps"

    # Duration
    assert format_duration(3661) == "01:01:01"
    assert format_duration(90061) == "1d 01:01:01"

    # Frequency
    assert format_frequency(800000) == "800.00 MHz"
    assert format_frequency(2400000) == "2.40 GHz"

    # Percentage and Temperature
    assert format_percentage(75) == "75.00%"
    assert format_temperature(45.67) == "45.7°C"

    # Latency
    assert format_latency(0.5) == "500.00 µs"
    assert format_latency(25) == "25.00 ms"
    assert format_latency(2000) == "2.00 s"

    # Large Numbers
    assert format_number(1500) == "1.50K"
    assert format_number(2500000) == "2.50M"

    # Process States
    assert format_process_state("R") == "Running"
    assert format_process_state("Z") == "Zombie"
    assert format_process_state("?") == "Unknown"

    # Unavailable Values
    assert format_bytes(None) == "N/A"
    assert format_duration(float("nan")) == "N/A"
    assert format_frequency(float("inf")) == "N/A"
    assert format_percentage(0) == "0.00%"

    # Text Truncation
    assert truncate_text("Python", 3) == "Py…"
    assert truncate_text("Python", 10) == "Python"
    assert truncate_text("Python", 0) == ""

    print("All formatter tests passed!")
