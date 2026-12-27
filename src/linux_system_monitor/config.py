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

if __name__ == "__main__":
    print("========== SYSTEM PATHS ==========")

    for name, path in list(globals().items()):
        if isinstance(path, Path):
            print(f"{name:<25} {str(path):<30} {path.exists()}")
