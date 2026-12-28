from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class CPUTimeCounters:
    user: int
    nice: int
    system: int
    idle: int
    iowait: int
    irq: int
    softirq: int
    steal: int
    guest: int
    guest_nice: int


@dataclass(frozen=True, slots=True)
class RawCPUStats:
    timestamp: float
    total: CPUTimeCounters
    cores: tuple[tuple[int, CPUTimeCounters], ...]
    context_switches: int | None
    interrupts: int | None
    running_tasks: int | None
    blocked_tasks: int | None


@dataclass(frozen=True, slots=True)
class CPUUtilization:
    total: float
    user: float
    nice: float
    system: float
    idle: float
    iowait: float
    irq: float
    softirq: float
    steal: float
    guest: float
    guest_nice: float


@dataclass(frozen=True, slots=True)
class CPUCoreStats:
    cpu_id: int
    utilization: CPUUtilization | None
    frequency_mhz: float | None
    online: bool | None


@dataclass(frozen=True, slots=True)
class CPUFrequency:
    current_mhz: float | None
    minimum_mhz: float | None
    maximum_mhz: float | None
    base_mhz: float | None
    governor: str | None


@dataclass(frozen=True, slots=True)
class CPUTemperature:
    package_celsius: float | None
    cores_celsius: tuple[tuple[int, float], ...]
    critical_celsius: float | None


@dataclass(frozen=True, slots=True)
class CPUHardwareInfo:
    model: str | None
    architecture: str | None
    physical_cores: int | None
    logical_cpus: int | None
    sockets: int | None
    l1_cache_bytes: int | None
    l2_cache_bytes: int | None
    l3_cache_bytes: int | None
    online_cpus: tuple[int, ...] | None


@dataclass(frozen=True, slots=True)
class CPUSchedulerStats:
    runnable_tasks: int | None
    blocked_tasks: int | None
    waiting_tasks: int | None
    context_switches_per_sec: float | None
    interrupts_per_sec: float | None
    total_threads: int | None
    load_1m: float | None
    load_5m: float | None
    load_15m: float | None


@dataclass(frozen=True, slots=True)
class CPUSnapshot:
    timestamp: float
    counters: CPUTimeCounters
    utilization: CPUUtilization | None
    cores: tuple[CPUCoreStats, ...]
    frequency: CPUFrequency
    temperature: CPUTemperature
    hardware: CPUHardwareInfo
    scheduler: CPUSchedulerStats
