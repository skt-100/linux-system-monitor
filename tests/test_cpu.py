from dataclasses import FrozenInstanceError

import pytest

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


def test_cpu_time_counters_creation():
    counters = CPUTimeCounters(100, 20, 50, 800, 10, 5, 8, 2, 3, 1)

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


def test_cpu_time_counters_immutability():
    counters = CPUTimeCounters(100, 20, 50, 800, 10, 5, 8, 2, 3, 1)

    with pytest.raises(FrozenInstanceError):
        counters.user = 999


def test_cpu_time_counters_slots():
    counters = CPUTimeCounters(100, 20, 50, 800, 10, 5, 8, 2, 3, 1)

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


def test_cpu_nested_snapshot():
    counters = CPUTimeCounters(100, 20, 50, 800, 10, 5, 8, 2, 3, 1)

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
    assert snapshot.utilization.total == 30.0
    assert snapshot.cores[0].cpu_id == 0
    assert snapshot.cores[0].frequency_mhz == 2200.0
    assert snapshot.frequency.governor == "schedutil"
    assert snapshot.temperature.package_celsius == 52.0
    assert snapshot.hardware.architecture == "x86_64"
    assert snapshot.scheduler.load_1m == 2.62

    with pytest.raises(FrozenInstanceError):
        snapshot.cores[0].frequency_mhz = 9999.0


def test_raw_cpu_stats():
    counters = CPUTimeCounters(100, 20, 50, 800, 10, 5, 8, 2, 3, 1)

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
