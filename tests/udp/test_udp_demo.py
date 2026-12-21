import socket

import pytest

from cart.udp.demo import busy_ports, commands, start_all, udp_bound, wait_ready


def free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def test_commands_wire_the_four_processes_together():
    c = commands("iot-03", "real", "1,2", None)
    assert list(c) == ["web", "proxy", "B", "A"]
    assert "--mode" in c["proxy"] and "selected" in c["proxy"] and "9102" in c["proxy"]
    for name, control in (("A", "9101"), ("B", "9103")):
        assert {"--step", "--script", "iot-03", control} <= set(c[name])
        assert "--limit" not in c[name]
    assert "--limit" in commands("iot-03", "real", "1,2", 4)["A"]


def test_udp_bound():
    port = free_port()
    assert not udp_bound(port)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind(("127.0.0.1", port))
        assert udp_bound(port) and busy_ports([port]) == [port]


def test_wait_ready_reports_a_process_that_died():
    import subprocess
    import sys

    dead = subprocess.Popen([sys.executable, "-c", "raise SystemExit(3)"])
    dead.wait()
    with pytest.raises(RuntimeError, match="A"):
        wait_ready({"A": dead}, [free_port()], timeout=5)


def test_demo_starts_and_stops_without_a_model(tmp_path):
    if busy_ports():
        pytest.skip("demo ports in use")
    pytest.importorskip("tokenizers")
    processes = start_all(commands("iot-03", "none", "1,2", 2), tmp_path)
    try:
        wait_ready(processes, timeout=60)
        assert all(p.poll() is None for p in processes.values())
    finally:
        for p in processes.values():
            p.terminate()
        for p in processes.values():
            p.wait(10)
    assert not busy_ports()
