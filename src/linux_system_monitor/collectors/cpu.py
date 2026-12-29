"""Collect Linux CPU statistics, frequencies, temperatures and hardware details."""

import errno
from math import isfinite
from pathlib import Path
from platform import machine
from time import monotonic

from linux_system_monitor.config import (
    PROC_CPUINFO,
    PROC_LOADAVG,
    PROC_STAT,
    SYS_CLASS_HWMON,
    SYS_CPU,
    get_cpufreq_path,
)
from linux_system_monitor.models.cpu import (
    CPUFrequency,
    CPUHardwareInfo,
    CPUTemperature,
    CPUTimeCounters,
    RawCPUStats,
)
from linux_system_monitor.utils.calculations import calculate_average
from linux_system_monitor.utils.readers import (
    list_directory,
    read_file,
    read_lines,
    read_number,
)

# Raw CPU statistics


def _parse_cpu_time_counters(fields: list[str]) -> CPUTimeCounters | None:
    if len(fields) < 10:
        return None

    # Keep the ten counters in /proc/stat order, in clock ticks.
    try:
        values = [int(value) for value in fields[:10]]
    except ValueError:
        return None

    if any(value < 0 for value in values):
        return None

    return CPUTimeCounters(*values)


def _parse_cpu_line(line: str) -> tuple[int | None, CPUTimeCounters] | None:
    fields = line.split()
    if not fields:
        return None

    # The aggregate row is "cpu". Logical CPUs have a numeric suffix.
    name = fields[0]
    cpu_id = None
    if name != "cpu":
        if not name.startswith("cpu") or not name[3:].isdecimal():
            return None
        cpu_id = int(name[3:])

    counters = _parse_cpu_time_counters(fields[1:])
    if counters is None:
        return None

    return cpu_id, counters


def _parse_stat_counter(fields: list[str]) -> int | None:
    # Only the first number on the long intr line is the total.
    if len(fields) < 2:
        return None

    try:
        value = int(fields[1])
    except ValueError:
        return None

    return value if value >= 0 else None


def collect_raw_cpu_stats() -> RawCPUStats | None:
    lines = read_lines(PROC_STAT)
    if lines is None:
        return None

    # Timestamp the sample before parsing so parsing time is excluded.
    timestamp = monotonic()
    total = None
    cores = []
    stats = {}

    # Handle all rows from the same read in a single pass.
    for line in lines:
        if line.startswith("cpu"):
            parsed = _parse_cpu_line(line)
            if parsed is None:
                continue
            cpu_id, counters = parsed
            if cpu_id is None:
                total = counters
            else:
                cores.append((cpu_id, counters))
        elif line.startswith(("ctxt", "intr", "procs_running", "procs_blocked")):
            fields = line.split(maxsplit=2)
            stats[fields[0]] = _parse_stat_counter(fields)

    if total is None:
        return None

    return RawCPUStats(
        timestamp=timestamp,
        total=total,
        cores=tuple(cores),
        context_switches=stats.get("ctxt"),
        interrupts=stats.get("intr"),
        running_tasks=stats.get("procs_running"),
        blocked_tasks=stats.get("procs_blocked"),
    )


def collect_load_average() -> tuple[float, float, float, int] | None:
    content = read_file(PROC_LOADAVG)
    if not content:
        return None

    fields = content.split()
    if len(fields) < 4:
        return None

    try:
        loads = tuple(map(float, fields[:3]))
        # The fourth field contains runnable/total scheduling entities.
        running, total = map(int, fields[3].split("/"))
    except ValueError:
        return None

    if not all(isfinite(load) and load >= 0 for load in loads):
        return None
    if running < 0 or total < 0:
        return None

    return loads[0], loads[1], loads[2], total


# CPU frequency


def _read_frequency(cpu_id: int, filename: str) -> float | None:
    frequency = read_number(get_cpufreq_path(cpu_id) / filename)
    if frequency is None or frequency <= 0:
        return None

    # sysfs reports kHz. CPUFrequency stores MHz.
    return frequency / 1000


def collect_core_frequency(cpu_id: int) -> float | None:
    return _read_frequency(cpu_id, "scaling_cur_freq")


def collect_frequency_limits(cpu_id: int) -> tuple[float | None, float | None]:
    minimum = _read_frequency(cpu_id, "cpuinfo_min_freq")
    maximum = _read_frequency(cpu_id, "cpuinfo_max_freq")
    return minimum, maximum


def collect_base_frequency(cpu_id: int) -> float | None:
    return _read_frequency(cpu_id, "base_frequency")


def collect_cpu_governor(cpu_id: int) -> str | None:
    governor = read_file(get_cpufreq_path(cpu_id) / "scaling_governor")
    return (governor or "").strip() or None


def collect_cpu_frequency(cpu_ids: tuple[int, ...]) -> CPUFrequency:
    frequencies = []
    minimums = []
    maximums = []
    bases = set()
    governors = set()

    for cpu_id in cpu_ids:
        frequencies.append(collect_core_frequency(cpu_id))
        base = collect_base_frequency(cpu_id)
        if base is not None:
            bases.add(base)
        minimum, maximum = collect_frequency_limits(cpu_id)
        governor = collect_cpu_governor(cpu_id)

        if minimum is not None:
            minimums.append(minimum)
        if maximum is not None:
            maximums.append(maximum)
        if governor is not None:
            governors.add(governor)

    # CPUs can use different frequency policies.
    policy = next(iter(governors), None)
    if len(governors) > 1:
        policy = "mixed"

    return CPUFrequency(
        current_mhz=calculate_average(frequencies),
        minimum_mhz=min(minimums, default=None),
        maximum_mhz=max(maximums, default=None),
        # A mixed CPU has no single base frequency.
        base_mhz=next(iter(bases)) if len(bases) == 1 else None,
        governor=policy,
    )


# Temperature sensor discovery


def _discover_hwmon_devices() -> dict[Path, str]:
    devices = {}
    for directory in list_directory(SYS_CLASS_HWMON) or ():
        name = (read_file(directory / "name") or "").strip()
        if name:
            devices[directory] = name
    return devices


def _find_cpu_sensors() -> tuple[Path, ...]:
    supported = {"coretemp", "k10temp", "zenpower"}
    devices = _discover_hwmon_devices()
    return tuple(sorted(path for path, name in devices.items() if name in supported))


def _discover_temperature_labels(sensor: Path) -> dict[str, Path]:
    labels = {}
    for file in list_directory(sensor) or ():
        if file.match("temp*_label"):
            label = (read_file(file) or "").strip()
            if label:
                labels[label] = file
    return labels


def discover_cpu_temperature_sensors() -> dict[Path, dict[str, Path]]:
    """Keep one label map per device. Rediscover after hardware changes."""
    return {
        sensor: _discover_temperature_labels(sensor) for sensor in _find_cpu_sensors()
    }


# Temperature readings


def _read_temperature(path: Path) -> float | None:
    try:
        value = read_number(path)
    except OSError as error:
        # A sensor can temporarily have no valid reading.
        if error.errno == errno.ENODATA:
            return None
        raise

    # Convert millidegrees Celsius to degrees Celsius.
    return None if value is None else value / 1000


def _temperature_file(label_file: Path, attribute: str) -> Path:
    # Example: temp1_label -> temp1_input or temp1_crit.
    prefix = label_file.name.removesuffix("_label")
    return label_file.with_name(f"{prefix}_{attribute}")


def _read_package_temperature(labels: dict[str, Path], attribute: str) -> float | None:
    for label, file in labels.items():
        # Tctl may include a cooling offset. Use Tdie for die temperature.
        if label.startswith("Package id ") or label == "Tdie":
            return _read_temperature(_temperature_file(file, attribute))
    return None


def collect_package_temperature(labels: dict[str, Path]) -> float | None:
    return _read_package_temperature(labels, "input")


def collect_critical_temperature(labels: dict[str, Path]) -> float | None:
    return _read_package_temperature(labels, "crit")


def collect_core_temperatures(labels: dict[str, Path]) -> tuple[tuple[int, float], ...]:
    temperatures = []
    for label, file in labels.items():
        if not label.startswith("Core "):
            continue

        # Physical core IDs can have gaps.
        core_id = label.removeprefix("Core ")
        if not core_id.isdecimal():
            continue

        value = _read_temperature(_temperature_file(file, "input"))
        if value is not None:
            temperatures.append((int(core_id), value))

    return tuple(sorted(temperatures))


def collect_cpu_temperature(sensor: Path | dict[str, Path]) -> CPUTemperature:
    """Pass a device path once or reuse its discovered labels across updates."""
    labels = (
        _discover_temperature_labels(sensor) if isinstance(sensor, Path) else sensor
    )
    return CPUTemperature(
        package_celsius=collect_package_temperature(labels),
        cores_celsius=collect_core_temperatures(labels),
        critical_celsius=collect_critical_temperature(labels),
    )


# CPU hardware and topology


def collect_cpu_model() -> str | None:
    lines = read_lines(PROC_CPUINFO)

    if lines is None:
        return None

    # Return the first available CPU model.
    for line in lines:
        key, _, value = line.partition(":")

        if key.strip() == "model name" and value.strip():
            return value.strip()

    return None


def collect_cpu_architecture() -> str | None:
    # Get the machine architecture reported by the system.
    return machine().strip() or None


def _parse_cpu_list(content: str) -> tuple[int, ...] | None:
    cpu_ids = set()

    for part in content.strip().split(","):
        try:
            if "-" in part:
                start, end = map(int, part.split("-"))

                if start < 0 or start > end:
                    return None

                # Expand CPU ranges including the last ID.
                cpu_ids.update(range(start, end + 1))
            else:
                cpu_id = int(part)

                if cpu_id < 0:
                    return None

                cpu_ids.add(cpu_id)

        except ValueError:
            return None

    return tuple(sorted(cpu_ids)) or None


def _read_cpu_list(path: Path) -> tuple[int, ...] | None:
    content = read_file(path)
    if content is None:
        return None

    return _parse_cpu_list(content)


def collect_present_cpus() -> tuple[int, ...] | None:
    return _read_cpu_list(SYS_CPU / "present")


def collect_online_cpus() -> tuple[int, ...] | None:
    return _read_cpu_list(SYS_CPU / "online")


def collect_physical_core_count(cpu_ids: tuple[int, ...]) -> int | None:
    cores = set()
    assigned = set()

    for cpu_id in cpu_ids:
        path = SYS_CPU / f"cpu{cpu_id}" / "topology" / "core_cpus_list"
        siblings = _read_cpu_list(path)
        if siblings is None or cpu_id not in siblings:
            return None

        # Sibling groups must be identical or disjoint.
        if siblings not in cores:
            if not assigned.isdisjoint(siblings):
                return None
            assigned.update(siblings)
            cores.add(siblings)

    return len(cores) or None


def collect_socket_count(cpu_ids: tuple[int, ...]) -> int | None:
    sockets = set()

    for cpu_id in cpu_ids:
        path = SYS_CPU / f"cpu{cpu_id}" / "topology" / "physical_package_id"
        socket_id = read_number(path)

        if not isinstance(socket_id, int) or socket_id < 0:
            return None

        # Count each physical CPU package only once.
        sockets.add(socket_id)

    return len(sockets) or None


# CPU cache sizes


def _parse_cache_size(value: str) -> int | None:
    value = value.strip().upper()

    if not value.endswith("K"):
        return None

    try:
        size = int(value[:-1])
    except ValueError:
        return None

    if size <= 0:
        return None

    # Convert KiB to bytes.
    return size * 1024


def _get_cache_key(index: Path, cpu_id: int) -> tuple[str, tuple[int, ...]] | None:
    cache_type = (read_file(index / "type") or "").strip()
    shared = _read_cpu_list(index / "shared_cpu_list")
    if cache_type not in {"Data", "Instruction", "Unified"}:
        return None
    if shared is None or cpu_id not in shared:
        return None
    return cache_type, shared


def collect_cache_sizes(cpu_ids: tuple[int, ...]) -> dict[int, int | None]:
    """Return bytes per level, or None where the total cannot be verified."""
    totals: dict[int, int | None] = {1: None, 2: None, 3: None}
    sizes: dict[tuple[int, str, tuple[int, ...]], int | None] = {}
    incomplete = set()

    for cpu_id in cpu_ids:
        directory = SYS_CPU / f"cpu{cpu_id}" / "cache"
        indexes = [p for p in list_directory(directory) or () if p.match("index*")]
        if not indexes:
            # A missing directory may hide private caches at any level.
            return totals

        for index in indexes:
            level = read_number(index / "level")
            if not isinstance(level, int) or level < 1:
                return totals
            if level not in totals:
                continue

            identity = _get_cache_key(index, cpu_id)
            if identity is None:
                incomplete.add(level)
                continue

            key = (level, *identity)
            # Another CPU sharing this cache may supply a missing size.
            if sizes.get(key) is None:
                content = read_file(index / "size")
                sizes[key] = _parse_cache_size(content) if content else None

    for (level, _, _), size in sizes.items():
        if size is None:
            incomplete.add(level)
        else:
            totals[level] = (totals[level] or 0) + size

    for level in incomplete:
        totals[level] = None
    return totals


def collect_cpu_hardware_info() -> CPUHardwareInfo:
    """Refresh hardware details at startup and after CPU topology changes."""
    cpu_ids = collect_present_cpus()
    online_cpus = collect_online_cpus()

    # Collect hardware topology and cache information.
    physical_cores = None
    logical_cpus = None
    sockets = None
    caches = {}

    if cpu_ids is not None:
        physical_cores = collect_physical_core_count(cpu_ids)
        logical_cpus = len(cpu_ids)
        sockets = collect_socket_count(cpu_ids)
        caches = collect_cache_sizes(cpu_ids)

    return CPUHardwareInfo(
        model=collect_cpu_model(),
        architecture=collect_cpu_architecture(),
        physical_cores=physical_cores,
        logical_cpus=logical_cpus,
        sockets=sockets,
        l1_cache_bytes=caches.get(1),
        l2_cache_bytes=caches.get(2),
        l3_cache_bytes=caches.get(3),
        online_cpus=online_cpus,
    )


if __name__ == "__main__":
    from pprint import pprint

    pprint(collect_cpu_hardware_info())
