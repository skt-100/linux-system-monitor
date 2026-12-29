"""CPU model and collector tests using simulated Linux system files."""

import errno
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from linux_system_monitor.collectors import cpu
from linux_system_monitor.models.cpu import (
    CPUCoreStats,
    CPUFrequency,
    CPUHardwareInfo,
    CPUSchedulerStats,
    CPUSnapshot,
    CPUTemperature,
    CPUTimeCounters,
    CPUUtilization,
    RawCPUStats,
)

# 01. CPU models — field order, immutable readings and missing values.


@pytest.fixture
def counters() -> CPUTimeCounters:
    return CPUTimeCounters(100, 20, 50, 800, 10, 5, 8, 2, 3, 1)


def test_cpu_time_counters_creation(counters):
    assert counters.user == 100
    assert counters.nice == 20
    assert counters.system == 50
    assert counters.idle == 800
    assert counters.iowait == 10
    assert counters.irq == 5
    assert counters.softirq == 8
    assert counters.steal == 2
    assert counters.guest == 3
    assert counters.guest_nice == 1


def test_cpu_time_counters_immutability(counters):
    with pytest.raises(FrozenInstanceError):
        counters.user = 999


def test_cpu_time_counters_slots(counters):
    assert not hasattr(counters, "__dict__")


def test_cpu_missing_values():
    temperature = CPUTemperature(None, (), None)
    frequency = CPUFrequency(None, None, None, None, None)
    core = CPUCoreStats(0, None, None, None)

    assert temperature.package_celsius is None
    assert temperature.cores_celsius == ()
    assert temperature.critical_celsius is None

    assert frequency.current_mhz is None
    assert frequency.minimum_mhz is None
    assert frequency.maximum_mhz is None
    assert frequency.base_mhz is None
    assert frequency.governor is None

    assert core.utilization is None
    assert core.frequency_mhz is None
    assert core.online is None


def test_cpu_nested_snapshot(counters):
    utilization = CPUUtilization(
        total=30.0,
        user=20.0,
        nice=2.0,
        system=6.0,
        idle=68.0,
        iowait=2.0,
        irq=1.0,
        softirq=1.0,
        steal=0.0,
        guest=0.0,
        guest_nice=0.0,
    )
    core = CPUCoreStats(0, utilization, 2200.0, True)
    frequency = CPUFrequency(2200.0, 400.0, 4700.0, 2800.0, "schedutil")
    temperature = CPUTemperature(52.0, ((0, 48.0),), 100.0)
    hardware = CPUHardwareInfo(
        model="Test CPU",
        architecture="x86_64",
        physical_cores=1,
        logical_cpus=1,
        sockets=1,
        l1_cache_bytes=65536,
        l2_cache_bytes=524288,
        l3_cache_bytes=8388608,
        online_cpus=(0,),
    )
    scheduler = CPUSchedulerStats(
        runnable_tasks=3,
        blocked_tasks=1,
        waiting_tasks=2,
        context_switches_per_sec=11585.0,
        interrupts_per_sec=4250.0,
        total_threads=952,
        load_1m=2.62,
        load_5m=2.45,
        load_15m=2.36,
    )
    snapshot = CPUSnapshot(
        timestamp=1000.0,
        counters=counters,
        utilization=utilization,
        cores=(core,),
        frequency=frequency,
        temperature=temperature,
        hardware=hardware,
        scheduler=scheduler,
    )

    assert snapshot.timestamp == 1000.0
    assert snapshot.counters.user == 100
    assert snapshot.utilization is not None
    assert snapshot.utilization.total == 30.0
    assert snapshot.cores[0].cpu_id == 0
    assert snapshot.cores[0].frequency_mhz == 2200.0
    assert snapshot.frequency.governor == "schedutil"
    assert snapshot.temperature.package_celsius == 52.0
    assert snapshot.hardware.architecture == "x86_64"
    assert snapshot.scheduler.load_1m == 2.62

    # Historical snapshots must also protect their nested readings.
    with pytest.raises(FrozenInstanceError):
        snapshot.cores[0].frequency_mhz = 9999.0


def test_raw_cpu_stats(counters):
    stats = RawCPUStats(
        timestamp=1000.0,
        total=counters,
        cores=((0, counters),),
        context_switches=15000,
        interrupts=8000,
        running_tasks=3,
        blocked_tasks=1,
    )
    assert stats.timestamp == 1000.0
    assert stats.total == counters
    assert stats.cores[0][0] == 0
    assert stats.cores[0][1] == counters
    assert stats.context_switches == 15000
    assert stats.interrupts == 8000
    assert stats.running_tasks == 3
    assert stats.blocked_tasks == 1


# 02. Shared helpers — build temporary /proc and /sys files.


def _write(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value + "\n", encoding="utf-8")


def _write_files(directory, files):
    for name, value in files.items():
        _write(directory / name, str(value))


def _add_cache(root, number, index, level, kind, shared, size):
    directory = root / f"cpu{number}" / "cache" / f"index{index}"
    _write(directory / "level", str(level))
    _write(directory / "type", kind)
    _write(directory / "shared_cpu_list", shared)
    _write(directory / "size", size)
    return directory


@pytest.fixture
def sys_cpu(tmp_path, monkeypatch):
    root = tmp_path / "cpu"
    root.mkdir()
    monkeypatch.setattr(cpu, "SYS_CPU", root)
    monkeypatch.setattr(cpu, "PROC_CPUINFO", tmp_path / "cpuinfo")
    monkeypatch.setattr(cpu, "machine", lambda: "x86_64")
    return root


# 03. CPU collectors — parse /proc/stat and /proc/loadavg.


def test_collect_raw_cpu_stats(tmp_path, monkeypatch):
    values = "100 20 50 800 10 5 8 2 3 1"
    rows = [
        f"cpu {values}",
        f"cpu3 {values}",
        "cpu4 bad",
        "intr 123 4 5",
        "ctxt 99",
        "procs_running 2",
        "procs_blocked 0",
    ]
    _write_files(tmp_path, {"stat": "\n".join(rows)})
    monkeypatch.setattr(cpu, "PROC_STAT", tmp_path / "stat")
    stats = cpu.collect_raw_cpu_stats()
    assert stats is not None
    assert stats.cores == ((3, stats.total),)
    assert (stats.interrupts, stats.context_switches) == (123, 99)
    assert (stats.running_tasks, stats.blocked_tasks) == (2, 0)


@pytest.mark.parametrize(
    "row", ["", "cpu 1 2", "cpu 1 2 3 4 5 6 7 8 9 x", "cpu -1 2 3 4 5 6 7 8 9 0"]
)
def test_invalid_total(row, tmp_path, monkeypatch):
    _write_files(tmp_path, {"stat": row})
    monkeypatch.setattr(cpu, "PROC_STAT", tmp_path / "stat")
    assert cpu.collect_raw_cpu_stats() is None


@pytest.mark.parametrize(
    "row,expected",
    [
        ("2.62 2.45 2.36 3/952 18452", (2.62, 2.45, 2.36, 952)),
        ("nan 1 2 1/2", None),
        ("1 2 3 bad/4", None),
        ("1 2 3 1/-1", None),
    ],
)
def test_load_average(row, expected, tmp_path, monkeypatch):
    _write_files(tmp_path, {"loadavg": row})
    monkeypatch.setattr(cpu, "PROC_LOADAVG", tmp_path / "loadavg")
    assert cpu.collect_load_average() == expected


# 04. Frequency — check MHz conversion and mixed CPU policies.


def test_frequency(tmp_path, monkeypatch):
    monkeypatch.setattr(cpu, "get_cpufreq_path", lambda i: tmp_path / str(i))
    _write_files(
        tmp_path / "0",
        {
            "scaling_cur_freq": 2200000,
            "cpuinfo_min_freq": 400000,
            "scaling_governor": "powersave",
            "base_frequency": 2800000,
        },
    )
    _write_files(
        tmp_path / "3",
        {
            "scaling_cur_freq": 2400000,
            "cpuinfo_max_freq": 4700000,
            "scaling_governor": "performance",
        },
    )
    freq = cpu.collect_cpu_frequency((0, 3, 5))
    assert freq.current_mhz == 2300
    assert (freq.minimum_mhz, freq.maximum_mhz, freq.base_mhz) == (400, 4700, 2800)
    assert freq.governor == "mixed"


def test_mixed_base_frequencies(sys_cpu, monkeypatch):
    monkeypatch.setattr(cpu, "get_cpufreq_path", lambda i: sys_cpu / str(i))
    _write(sys_cpu / "0/base_frequency", "1800000")
    _write(sys_cpu / "1/base_frequency", "2800000")
    assert cpu.collect_cpu_frequency((0, 1)).base_mhz is None


# 05. Temperature — check Intel and AMD sensors, live updates and errors.


def test_reuse_labels_with_live_values(tmp_path, monkeypatch):
    monkeypatch.setattr(cpu, "SYS_CLASS_HWMON", tmp_path)
    sensor = tmp_path / "hwmon5"
    _write_files(tmp_path / "hwmon3", {"name": "nvme"})
    _write_files(
        sensor,
        {
            "name": "coretemp",
            "temp1_label": "Package id 0",
            "temp1_input": 52000,
            "temp1_crit": 100000,
            "temp2_label": "Core 3",
            "temp2_input": 51000,
            "temp3_label": "Core 0",
            "temp3_input": 48000,
            "temp4_label": "Core 1",
        },
    )
    sensors = cpu.discover_cpu_temperature_sensors()
    assert list(sensors) == [sensor]
    first = cpu.collect_cpu_temperature(sensor)
    assert first.cores_celsius == ((0, 48.0), (3, 51.0))
    assert (first.package_celsius, first.critical_celsius) == (52.0, 100.0)

    # Warm updates must not scan the directory or reopen label files.
    original_open = Path.open

    def checked_open(path, *args, **kwargs):
        assert not path.name.endswith("_label")
        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", checked_open)
    monkeypatch.setattr(
        cpu, "list_directory", lambda _: pytest.fail("Unexpected rescan")
    )
    _write_files(sensor, {"temp1_input": 53500})
    assert cpu.collect_cpu_temperature(sensors[sensor]).package_celsius == 53.5
    assert first.package_celsius == 52.0


def test_amd_tdie(tmp_path):
    _write_files(
        tmp_path,
        {
            "temp1_label": "Tctl",
            "temp1_input": 78000,
            "temp1_crit": 99000,
            "temp2_label": "Tdie",
            "temp2_input": 58000,
        },
    )
    result = cpu.collect_cpu_temperature(tmp_path)
    assert result.package_celsius == 58
    assert result.critical_celsius is None
    assert result.cores_celsius == ()


def test_no_sensors(tmp_path, monkeypatch):
    monkeypatch.setattr(cpu, "SYS_CLASS_HWMON", tmp_path)
    assert cpu.discover_cpu_temperature_sensors() == {}
    assert cpu.collect_cpu_temperature({}) == CPUTemperature(None, (), None)


def test_temperature_errors(monkeypatch):
    def fail(_):
        raise OSError(code, "sensor error")

    monkeypatch.setattr(cpu, "read_number", fail)
    code = errno.ENODATA
    assert cpu._read_temperature(Path("temp1_input")) is None
    code = errno.EIO
    with pytest.raises(OSError) as error:
        cpu._read_temperature(Path("temp1_input"))
    assert error.value.errno == errno.EIO


# 06. CPU lists — distinguish installed CPUs from online CPUs.


@pytest.mark.parametrize(
    "text, expected",
    [
        ("0-2,6,8-9", (0, 1, 2, 6, 8, 9)),
        ("3,0,3", (0, 3)),
        ("0", (0,)),
        ("", None),
        ("-1", None),
        ("5-3", None),
        ("bad", None),
        ("1,,2", None),
    ],
)
def test_cpu_list(text, expected):
    assert cpu._parse_cpu_list(text) == expected


@pytest.mark.parametrize(
    "present, online, expected_present, expected_online",
    [
        ("0-3", "0,3", (0, 1, 2, 3), (0, 3)),
        ("1,4-5", "1", (1, 4, 5), (1,)),
        (None, "0", None, (0,)),
        ("0", "", (0,), None),
        ("bad", "4-1", None, None),
    ],
)
def test_cpu_ids(sys_cpu, present, online, expected_present, expected_online):
    for name, data in (("present", present), ("online", online)):
        if data is not None:
            _write(sys_cpu / name, data)
    assert cpu.collect_present_cpus() == expected_present
    assert cpu.collect_online_cpus() == expected_online


# 07. Hardware — assemble CPU information and handle missing fields.


def test_hardware_info(sys_cpu):
    _write(cpu.PROC_CPUINFO, "processor : 0\nmodel name : Example CPU")
    _write(sys_cpu / "present", "0-3")
    _write(sys_cpu / "online", "0,2-3")
    for number in range(4):
        topology = sys_cpu / f"cpu{number}" / "topology"
        siblings = "0,2" if number % 2 == 0 else "1,3"
        _write(topology / "core_cpus_list", siblings)
        _write(topology / "physical_package_id", "0")
        _add_cache(sys_cpu, number, 0, 1, "Data", siblings, "48K")
        _add_cache(sys_cpu, number, 1, 1, "Instruction", siblings, "32K")
        _add_cache(sys_cpu, number, 2, 2, "Unified", siblings, "1280K")
        _add_cache(sys_cpu, number, 3, 3, "Unified", "0-3", "8192K")
    info = cpu.collect_cpu_hardware_info()
    assert info.model == "Example CPU"
    assert info.architecture == "x86_64"
    assert info.physical_cores == 2
    assert info.logical_cpus == 4
    assert info.online_cpus == (0, 2, 3)
    assert info.sockets == 1
    assert info.l1_cache_bytes == 160 * 1024
    assert info.l2_cache_bytes == 2560 * 1024
    assert info.l3_cache_bytes == 8192 * 1024


def test_missing_hardware(sys_cpu):
    _write(sys_cpu / "online", "2")
    info = cpu.collect_cpu_hardware_info()
    assert info.online_cpus == (2,)
    assert info.model is info.logical_cpus is info.physical_cores is None
    assert info.sockets is info.l1_cache_bytes is None


# 08. Topology — count physical cores and sockets without duplicates.


@pytest.mark.parametrize(
    "left,right,expected",
    [
        ("0,1", "0-1", 1),
        ("0", "1", 2),
        ("0,1", "1", None),
        ("invalid", "1", None),
        ("1", "1", None),
        ("0", "", None),
    ],
)
def test_core_topology(sys_cpu, left, right, expected):
    _write(sys_cpu / "cpu0/topology/core_cpus_list", left)
    _write(sys_cpu / "cpu1/topology/core_cpus_list", right)
    assert cpu.collect_physical_core_count((0, 1)) == expected


def test_socket_ids(sys_cpu):
    for number, socket in enumerate(["0", "0", "2", "2"]):
        _write(sys_cpu / f"cpu{number}/topology/physical_package_id", socket)
    assert cpu.collect_socket_count((0, 1, 2, 3)) == 2
    _write(sys_cpu / "cpu3/topology/physical_package_id", "-1")
    assert cpu.collect_socket_count((0, 1, 2, 3)) is None


# 09. Cache — count shared caches once and reject incomplete totals.


@pytest.mark.parametrize("field", ["shared_cpu_list", "type", "size"])
def test_partial_cache_rejects_only_affected_level(sys_cpu, field):
    for number in (0, 1):
        _add_cache(sys_cpu, number, 0, 3, "Unified", "0-1", "8K")
        entry = _add_cache(sys_cpu, number, 1, 2, "Unified", str(number), "256K")
    (entry / field).unlink()
    assert cpu.collect_cache_sizes((0, 1)) == {1: None, 2: None, 3: 8192}


def test_shared_cache_recovery(sys_cpu):
    _add_cache(sys_cpu, 0, 0, 3, "Unified", "0-1", "bad")
    _add_cache(sys_cpu, 1, 0, 3, "Unified", "0,1", "8192K")
    assert cpu.collect_cache_sizes((0, 1))[3] == 8388608


def test_unknown_cache_level(sys_cpu):
    _add_cache(sys_cpu, 0, 0, 2, "Unified", "0", "256K")
    entry = _add_cache(sys_cpu, 0, 1, 2, "Unified", "0", "256K")
    (entry / "level").unlink()
    assert cpu.collect_cache_sizes((0,)) == {1: None, 2: None, 3: None}


def test_missing_cache_directory(sys_cpu):
    _add_cache(sys_cpu, 0, 0, 2, "Unified", "0", "256K")
    assert cpu.collect_cache_sizes((0, 1)) == {1: None, 2: None, 3: None}
