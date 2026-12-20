import math
from dataclasses import fields

from cart.sim.experiment import Record

DEFAULTS = dict(
    method="cart", recovery="modernbert-large", channel="c", loss_rate=0.1, burst=0.0, rtt_ms=600.0,
    rate_bps=26000.0, frame_bytes=85, seed=0, message="m", source="camel", history=0, tokens=50,
    exact_tokens=0, delivered=True, time_ms=500.0, waited=False, data_frames=8, control_frames=1,
    data_bytes=500, control_bytes=20, resent_packets=0, probes=0, requests=0, recover_calls=0,
    recover_ms=0.0, blocks_tried=0, blocks_recovered=0, hash_failures=0,
)
assert set(DEFAULTS) == {f.name for f in fields(Record)}


def rec(method="cart", loss_rate=0.1, burst=0.0, time_ms=500.0, **kw):
    r = dict(DEFAULTS, method=method, loss_rate=loss_rate, burst=burst, time_ms=time_ms, **kw)
    if not r["delivered"]:
        r["time_ms"] = math.nan
    return Record(**r)
