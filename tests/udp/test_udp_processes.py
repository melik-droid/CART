import socket
import subprocess
import sys

import pytest

pytest.importorskip("tokenizers")


def free_ports(n):
    socks = [socket.socket(socket.AF_INET, socket.SOCK_DGRAM) for _ in range(n)]
    for s in socks:
        s.bind(("127.0.0.1", 0))
    ports = [s.getsockname()[1] for s in socks]
    for s in socks:
        s.close()
    return ports


@pytest.mark.parametrize("method", ["cart", "cart-fec"])
def test_three_processes_play_conversation(method):
    pa, pb, a, b = free_ports(4)
    common = ["--rtt", "100", "--no-color"]
    py = [sys.executable, "-m"]
    proxy = subprocess.Popen(
        py + ["cart.udp.proxy", "--a-port", str(pa), "--b-port", str(pb), "--a-peer", str(a), "--b-peer", str(b),
              "--loss", "0.1", "--rtt", "100", "--seed", "1"],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
    )
    agent = ["--lm", "none", "--script", "iot-00", "--method", method, *common]
    try:
        bp = subprocess.Popen(py + ["cart.udp.agent", "B", "--port", str(b), "--proxy", str(pb), *agent],
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        ap = subprocess.Popen(py + ["cart.udp.agent", "A", "--port", str(a), "--proxy", str(pa), *agent],
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        out_a, _ = ap.communicate(timeout=120)
        out_b, _ = bp.communicate(timeout=120)
    finally:
        proxy.kill()
        proxy.communicate()
    assert ap.returncode == 0, out_a
    assert bp.returncode == 0, out_b
    assert out_a.count("delivered") == 6 and out_b.count("delivered") == 6, (out_a, out_b)
    assert "not sent" not in out_a + out_b and "not received" not in out_a + out_b
