from math import isfinite
from pathlib import Path

# Root Directories
PROC_ROOT = Path("/proc")
SYS_ROOT = Path("/sys")
ETC_ROOT = Path("/etc")

# CPU
PROC_STAT = PROC_ROOT / "stat"
PROC_CPUINFO = PROC_ROOT / "cpuinfo"

# Memory
PROC_MEMINFO = PROC_ROOT / "meminfo"
PROC_VMSTAT = PROC_ROOT / "vmstat"

# Disk
PROC_DISKSTATS = PROC_ROOT / "diskstats"
PROC_MOUNTINFO = PROC_ROOT / "self" / "mountinfo"

# Network
PROC_NET_DEV = PROC_ROOT / "net" / "dev"

# System
PROC_UPTIME = PROC_ROOT / "uptime"
PROC_LOADAVG = PROC_ROOT / "loadavg"

# Pressure Stall Information (PSI)
PROC_PRESSURE = PROC_ROOT / "pressure"
PROC_PRESSURE_CPU = PROC_PRESSURE / "cpu"
PROC_PRESSURE_MEMORY = PROC_PRESSURE / "memory"
PROC_PRESSURE_IO = PROC_PRESSURE / "io"

# Hardware and Devices
SYS_CLASS_NET = SYS_ROOT / "class" / "net"
SYS_CLASS_BLOCK = SYS_ROOT / "class" / "block"
SYS_CLASS_HWMON = SYS_ROOT / "class" / "hwmon"
SYS_CPU = SYS_ROOT / "devices" / "system" / "cpu"

# Operating System
ETC_OS_RELEASE = ETC_ROOT / "os-release"


# Monitoring Settings (seconds)
DEFAULT_REFRESH_INTERVAL = 1.0
DEFAULT_ANIMATION_INTERVAL = 0.1
DEFAULT_HISTORY_DURATION = 60

# Process Settings
DEFAULT_MAX_PROCESSES = 5
DEFAULT_PROCESS_SORT = "cpu"
DEFAULT_SORT_DESCENDING = True

# Device Selection
DEFAULT_DISK = None
DEFAULT_NETWORK_INTERFACE = None

# Interface Settings
DEFAULT_SCREEN = "overview"
DEFAULT_ANIMATIONS_ENABLED = True

# Terminal Dimensions
MIN_TERMINAL_WIDTH = 80
MIN_TERMINAL_HEIGHT = 24

# CPU Usage Thresholds (%)
CPU_WARNING_THRESHOLD = 70.0
CPU_CRITICAL_THRESHOLD = 90.0

# CPU Temperature Thresholds (°C)
CPU_TEMP_WARNING_THRESHOLD = 65.0
CPU_TEMP_CRITICAL_THRESHOLD = 80.0

# Memory Usage Thresholds (%)
MEMORY_WARNING_THRESHOLD = 70.0
MEMORY_CRITICAL_THRESHOLD = 90.0

# Swap Usage Thresholds (%)
SWAP_WARNING_THRESHOLD = 70.0
SWAP_CRITICAL_THRESHOLD = 90.0

# Disk Capacity Thresholds (%)
DISK_CAPACITY_WARNING_THRESHOLD = 70.0
DISK_CAPACITY_CRITICAL_THRESHOLD = 90.0

# Disk Latency Thresholds (ms)
DISK_LATENCY_WARNING_THRESHOLD = 20.0
DISK_LATENCY_CRITICAL_THRESHOLD = 50.0

# Network Error Thresholds (%)
NETWORK_ERROR_WARNING_THRESHOLD = 0.01
NETWORK_ERROR_CRITICAL_THRESHOLD = 0.1

# Alert Duration Settings (seconds)
MIN_ALERT_DURATION = 6

# Alert Recovery Settings
ALERT_RECOVERY_FACTOR = 0.9


def get_cpufreq_path(cpu_id: int) -> Path:
    return SYS_CPU / f"cpu{cpu_id}" / "cpufreq"


def validate_refresh_interval(value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError("Refresh interval must be a number")

    if not isfinite(value) or value <= 0:
        raise ValueError("Refresh interval must be finite and greater than zero.")

    return float(value)


def validate_animation_interval(value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError("Animation interval must be a number.")

    if not isfinite(value) or value <= 0:
        raise ValueError("Animation interval must be finite and greater than zero.")

    return float(value)


def validate_history_duration(value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError("History duration must be an integer.")

    if value <= 0:
        raise ValueError("History duration must be greater than zero.")

    return value


def validate_thresholds(
    warning: float, critical: float, maximum: float | None = 100.0
) -> tuple[float, float]:

    values = (warning, critical)

    if maximum is not None:
        values += (maximum,)

    for value in values:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError("Thresholds must be numbers.")

        if not isfinite(value) or value < 0:
            raise ValueError("Thresholds must be finite and non-negative.")

    if warning >= critical:
        raise ValueError("Warning threshold must be less than critical threshold.")

    if maximum is not None and critical > maximum:
        raise ValueError(f"Thresholds must not exceed {maximum}.")

    return float(warning), float(critical)


def validate_max_processes(value: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError("Maximum process count must be an integer.")

    if value <= 0:
        raise ValueError("Maximum process count must be greater than zero.")

    return value


def get_validated_settings() -> dict[str, object]:
    settings = {
        # Monitoring Settings
        "refresh_interval": validate_refresh_interval(DEFAULT_REFRESH_INTERVAL),
        "animation_interval": validate_animation_interval(DEFAULT_ANIMATION_INTERVAL),
        "history_duration": validate_history_duration(DEFAULT_HISTORY_DURATION),
        # Process Settings
        "max_processes": validate_max_processes(DEFAULT_MAX_PROCESSES),
        "process_sort": DEFAULT_PROCESS_SORT,
        "sort_descending": DEFAULT_SORT_DESCENDING,
        # Device Selection
        "disk": DEFAULT_DISK,
        "network_interface": DEFAULT_NETWORK_INTERFACE,
        # Interface Settings
        "screen": DEFAULT_SCREEN,
        "animations_enabled": DEFAULT_ANIMATIONS_ENABLED,
        # Terminal Dimensions
        "min_terminal_width": MIN_TERMINAL_WIDTH,
        "min_terminal_height": MIN_TERMINAL_HEIGHT,
        # Monitoring Thresholds
        "cpu_thresholds": validate_thresholds(
            CPU_WARNING_THRESHOLD, CPU_CRITICAL_THRESHOLD
        ),
        "cpu_temp_thresholds": validate_thresholds(
            CPU_TEMP_WARNING_THRESHOLD, CPU_TEMP_CRITICAL_THRESHOLD, maximum=None
        ),
        "memory_thresholds": validate_thresholds(
            MEMORY_WARNING_THRESHOLD, MEMORY_CRITICAL_THRESHOLD
        ),
        "swap_thresholds": validate_thresholds(
            SWAP_WARNING_THRESHOLD, SWAP_CRITICAL_THRESHOLD
        ),
        "disk_capacity_thresholds": validate_thresholds(
            DISK_CAPACITY_WARNING_THRESHOLD, DISK_CAPACITY_CRITICAL_THRESHOLD
        ),
        "disk_latency_thresholds": validate_thresholds(
            DISK_LATENCY_WARNING_THRESHOLD,
            DISK_LATENCY_CRITICAL_THRESHOLD,
            maximum=None,
        ),
        "network_error_thresholds": validate_thresholds(
            NETWORK_ERROR_WARNING_THRESHOLD, NETWORK_ERROR_CRITICAL_THRESHOLD
        ),
        # Alert Settings
        "min_alert_duration": MIN_ALERT_DURATION,
        "alert_recovery_factor": ALERT_RECOVERY_FACTOR,
    }

    return settings


if __name__ == "__main__":
    print("========== SYSTEM PATHS ==========")

    for name, path in list(globals().items()):
        if isinstance(path, Path):
            print(f"{name:<25} {path!s:<30} {path.exists()}")
