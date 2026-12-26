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

# Monitoring Settings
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

if __name__ == "__main__":
    print("========== SYSTEM PATHS ==========")

    for name, path in list(globals().items()):
        if isinstance(path, Path):
            print(f"{name:<25} {str(path):<30} {path.exists()}")
