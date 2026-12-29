"""Check CPU hardware collection without depending on the host's topology."""

from pathlib import Path

import pytest

from linux_system_monitor.collectors import cpu


def _write(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value + "\n", encoding="utf-8")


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


def test_mixed_base_frequencies(sys_cpu, monkeypatch):
    monkeypatch.setattr(cpu, "get_cpufreq_path", lambda i: sys_cpu / str(i))
    _write(sys_cpu / "0/base_frequency", "1800000")
    _write(sys_cpu / "1/base_frequency", "2800000")
    assert cpu.collect_cpu_frequency((0, 1)).base_mhz is None
