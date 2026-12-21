"""The whole browser demo from one command; Ctrl-C ends it.

    python -m cart.udp.demo [--script iot-03] [--lm real] [--drop 1,2] [--limit N]

Starts the browser view, the proxy and both agents, waits until the models are loaded and then
says where the page is. Works without a network connection once the model has been downloaded.
The output of every process goes to a file in the folder that is printed.
"""
from __future__ import annotations

import argparse
import os
import signal
import socket
import subprocess
import sys
import tempfile
import time
from collections.abc import Mapping, Sequence
from pathlib import Path

ADDR = "127.0.0.1"
HTTP = 8080
VIEWER = 9100
CONTROL = {"A": 9101, "proxy": 9102, "B": 9103}
UDP_PORTS = (9000, 9001, 9002, 9003, VIEWER, *CONTROL.values())


def commands(script: str, lm: str, drop: str, limit: int | None) -> dict[str, list[str]]:
    python = [sys.executable, "-u", "-m"]
    out = {
        "web": [*python, "cart.udp.web"],
        "proxy": [*python, "cart.udp.proxy", "--mode", "selected", "--drop", drop,
                  "--viewer", str(VIEWER), "--control", str(CONTROL["proxy"])],
    }
    for name in ("B", "A"):
        # No --cache: a cached answer would come back at once and hide the time of the model.
        out[name] = [*python, "cart.udp.agent", name, "--lm", lm, "--script", script, "--step", "--warm",
                     "--viewer", str(VIEWER), "--control", str(CONTROL[name])]
        if limit is not None:
            out[name] += ["--limit", str(limit)]
    return out


def udp_bound(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.bind((ADDR, port))
        except OSError:
            return True
    return False


def busy_ports(ports: Sequence[int] = UDP_PORTS) -> list[int]:
    return [p for p in ports if udp_bound(p)]


def start_all(cmds: Mapping[str, Sequence[str]], logs: Path) -> dict[str, subprocess.Popen]:
    env = {**os.environ, "HF_HUB_OFFLINE": "1", "TOKENIZERS_PARALLELISM": "false"}
    processes = {}
    for name, cmd in cmds.items():
        with open(logs / f"{name}.log", "w") as log:
            processes[name] = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, env=env)
    return processes


def wait_ready(processes: Mapping[str, subprocess.Popen], ports: Sequence[int] = tuple(CONTROL.values()),
               timeout: float = 180.0) -> None:
    """An agent opens its control port after its model is loaded, so an open port means ready."""
    end = time.monotonic() + timeout
    while not all(udp_bound(p) for p in ports):
        died = [n for n, p in processes.items() if p.poll() is not None]
        if died:
            raise RuntimeError(f"process ended early: {', '.join(died)}")
        if time.monotonic() > end:
            raise RuntimeError("the demo was not ready in time")
        time.sleep(0.2)


def main(argv: Sequence[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="python -m cart.udp.demo")
    p.add_argument("--script", default="iot-03", help="B2 conversation id")
    p.add_argument("--lm", choices=["real", "none"], default="real")
    p.add_argument("--drop", default="1,2", help="packet numbers dropped from every message")
    p.add_argument("--limit", type=int, help="only the first N messages")
    a = p.parse_args(argv)
    if busy := busy_ports():
        raise SystemExit(f"portlar dolu: {busy}. Önceki demo hâlâ açık olabilir, önce onu kapatın.")
    logs = Path(tempfile.mkdtemp(prefix="cart-demo-"))
    print(f"başlıyor, model yükleniyor... (kayıtlar: {logs})", flush=True)
    signal.signal(signal.SIGTERM, signal.default_int_handler)  # end the four processes too
    processes = start_all(commands(a.script, a.lm, a.drop, a.limit), logs)
    try:
        wait_ready(processes)
        print(f"HAZIR: http://{ADDR}:{HTTP}/  (kapatmak için Ctrl-C)", flush=True)
        processes["web"].wait()
    except KeyboardInterrupt:
        pass
    except RuntimeError as e:
        raise SystemExit(f"{e}; ayrıntı: {logs}") from e
    finally:
        for proc in processes.values():
            proc.terminate()
        for proc in processes.values():
            proc.wait(10)


if __name__ == "__main__":
    main()
