"""Makes the satellite loss lists with Sionna 2 and OpenNTN (A6).

Every frame is really sent: 680 random bits (85 bytes) with the coding and modulation of the
NB-IoT downlink, through a 3GPP TR 38.811 channel with the satellite at GEO height. A frame whose
checksum fails after decoding is lost. One list per place, speed and signal level; frame i of a
list is sent i slots after its start, so fading that outlasts a slot shows up as a burst.

    pip install "sionna-no-rt>=2.0.1,<3" && pip install --no-deps openntn
    python -m cart.sim.sionna_traces data/sionna

The lists are read by `satellite.py`, which does not need Sionna.

Simplifications: the receiver knows the channel exactly, the control channel never fails, there is
no interference, and the code is terminated with 6 zero bits instead of tail-biting (0.04 dB).
Path loss and shadowing are left out because the signal level is what we vary.
"""
from __future__ import annotations

import math
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import torch
from openntn import Antenna, Rural, Urban
from openntn.utils import gen_single_sector_topology
from sionna.phy import config
from sionna.phy.channel import cir_to_ofdm_channel, subcarrier_frequencies
from sionna.phy.fec.conv import ConvEncoder, ViterbiDecoder
from sionna.phy.fec.crc import CRCDecoder, CRCEncoder
from sionna.phy.mapping import Demapper, Mapper

from .satellite import FAST, ROBUST, Profile, write_trace

BITS = 680  # one 85-byte frame
CARRIER_HZ = 2.0e9
ELEVATION = 40.0
GEO_M = 35_786e3
SUBFRAME_HZ = 1000.0  # one channel value per subframe (1 ms)

# NB-IoT downlink: rate 1/3 code of constraint length 7 (133, 171, 165)
POLYNOMIALS = ("1011011", "1111001", "1110101")
COLUMNS = (1, 17, 9, 25, 5, 21, 13, 29, 3, 19, 11, 27, 7, 23, 15, 31,
           0, 16, 8, 24, 4, 20, 12, 28, 2, 18, 10, 26, 6, 22, 14, 30)  # TS 36.212, 5.1.4.2.1


@dataclass(frozen=True)
class Place:
    name: str
    model: type
    scenario: str
    line_of_sight: bool


OPEN = Place("rural", Rural, "rur", True)
CITY = Place("urban-nlos", Urban, "urb", False)


def rate_matching(stream_bits: int, count: int) -> list[int]:
    """Which coded bit (0, 3, 6... from the first output of the encoder) is sent at each place.

    Each of the three streams is written into 32 columns row by row and read column by column in
    the order COLUMNS; then the streams follow each other, from the start again if needed.
    """
    rows = math.ceil(stream_bits / 32)
    pad = rows * 32 - stream_bits
    order = [r * 32 + c - pad for c in COLUMNS for r in range(rows) if r * 32 + c >= pad]
    ring = [3 * i + stream for stream in range(3) for i in order]
    return [ring[i % len(ring)] for i in range(count)]


def data_subcarriers() -> list[int]:
    """Subcarrier of each of the 160 data symbols of a subframe, one antenna port."""
    pilots = {(5, 0), (5, 6), (6, 3), (6, 9), (12, 0), (12, 6), (13, 3), (13, 9)}
    return [k for symbol in range(14) for k in range(12) if (symbol, k) not in pilots]


class Receiver:
    """Sends frames over given channel values and says which were lost."""

    def __init__(self, profile: Profile) -> None:
        self.profile = profile
        self.add_crc = CRCEncoder("CRC24A")
        self.check_crc = CRCDecoder(self.add_crc)
        self.encode = ConvEncoder(gen_poly=POLYNOMIALS, terminate=True)
        self.decode = ViterbiDecoder(encoder=self.encode)
        self.map = Mapper("qam", 2)
        self.demap = Demapper("app", "qam", 2)
        self.subcarriers = torch.tensor(data_subcarriers())
        coded = BITS + 24 + 6
        sent = 2 * len(self.subcarriers) * profile.subframes
        self.coded_bits = 3 * coded
        self.matching = torch.tensor(rate_matching(coded, sent))

    def lost(self, h: torch.Tensor, snr_db: float) -> torch.Tensor:
        """h: [frames, subframes, repetitions, 12], mean power 1. SNR per symbol and repetition."""
        n = h.shape[0]
        bits = torch.randint(0, 2, (n, BITS), generator=config.torch_rng()).float()
        x = self.map(self.encode(self.add_crc(bits))[:, self.matching])
        x = x.reshape(n, self.profile.subframes, 1, -1)
        g = h[..., self.subcarriers]
        noise = 10 ** (-snr_db / 10)
        w = torch.randn(*g.shape, 2, generator=config.torch_rng()) * math.sqrt(noise / 2)
        y = g * x + torch.view_as_complex(w)
        power = (g.abs() ** 2).sum(2)  # repetitions are combined, the strong ones count more
        z = (g.conj() * y).sum(2) / power
        llr = self.demap(z.reshape(n, -1), (noise / power).reshape(n, -1))
        full = torch.zeros(n, self.coded_bits).index_add_(1, self.matching, llr)
        _, ok = self.check_crc(self.decode(full))
        return ~ok.reshape(n)


def fading(place: Place, kmh: float, profile: Profile, terminals: int, slots: int,
           chunk: int = 8) -> torch.Tensor:
    """Channel of every frame: [terminals, slots, subframes, repetitions, 12], mean power 1.

    Each terminal has a place of its own and moves for the whole time at constant speed.
    """
    antenna = Antenna(polarization="single", polarization_type="V", antenna_pattern="omni",
                      carrier_frequency=CARRIER_HZ)
    # A geostationary satellite stands still for the ground, hence no satellite Doppler.
    model = place.model(carrier_frequency=CARRIER_HZ, ut_array=antenna, bs_array=antenna,
                        direction="downlink", elevation_angle=ELEVATION, enable_pathloss=False,
                        enable_shadow_fading=False, doppler_enabled=False)
    period = round(profile.frame_ms)
    used = (torch.arange(slots)[:, None] * period + torch.arange(profile.airtime_ms)).flatten()
    frequencies = subcarrier_frequencies(12, 15e3)
    parts = []
    for first in range(0, terminals, chunk):
        topology = gen_single_sector_topology(
            batch_size=min(chunk, terminals - first), num_ut=1, scenario=place.scenario,
            elevation_angle=ELEVATION, bs_height=GEO_M,
            min_ut_velocity=kmh / 3.6, max_ut_velocity=kmh / 3.6)
        model.set_topology(*topology, los=place.line_of_sight)
        a, tau = model(num_time_samples=slots * period, sampling_frequency=SUBFRAME_HZ)
        h = cir_to_ofdm_channel(frequencies, a[..., used], tau)[:, 0, 0, 0, 0]
        parts.append(h.reshape(-1, slots, profile.subframes, profile.repetitions, 12))
    h = torch.cat(parts)
    return h / (h.abs() ** 2).mean().sqrt()


def losses(h: torch.Tensor, receiver: Receiver, snr_db: float, batch: int = 2000) -> list[int]:
    return [int(x) for part in h.flatten(0, 1).split(batch) for x in receiver.lost(part, snr_db)]


# place, km/h, link profile, mean SNR of one transmission in dB
RUNS: tuple[tuple[Place, float, Profile, tuple[float, ...]], ...] = (
    (OPEN, 3, FAST, (2, 4, 6, 8, 10, 12)),
    (OPEN, 50, FAST, (2, 4, 6, 8, 10, 12)),
    (CITY, 3, FAST, (6, 9, 12, 15, 18)),
    (OPEN, 3, ROBUST, (-8, -6, -4, -2, 0, 2)),
    (CITY, 3, ROBUST, (-4, -2, 0, 2, 4, 6)),
)
STEADY = ((FAST, (1, 1.5, 2, 2.5, 3, 3.5, 4)), (ROBUST, (-8.5, -8, -7.5, -7, -6.5, -6, -5.5)))


def make(directory: Path, terminals: int, slots: int) -> Iterator[str]:
    directory.mkdir(parents=True, exist_ok=True)
    for profile, levels in STEADY:  # no fading: a reference for the plot, not a list
        receiver = Receiver(profile)
        h = torch.ones(4, 1000, profile.subframes, profile.repetitions, 12, dtype=torch.complex64)
        for snr in levels:
            x = losses(h, receiver, snr)
            yield f"steady,{0},{profile.name},{snr:g},{len(x)},{sum(x) / len(x):.5f}"
    for place, kmh, profile, levels in RUNS:
        h = fading(place, kmh, profile, terminals, slots)
        receiver = Receiver(profile)
        for snr in levels:
            x = losses(h, receiver, snr)
            name = f"{profile.name}_{place.name}_{kmh:g}kmh_{snr:+g}dB"
            write_trace(directory / f"{name}.txt", x, {
                "place": place.name, "kmh": kmh, "profile": profile.name, "snr_db": snr,
                "rate_bps": profile.rate_bps, "elevation": ELEVATION, "satellite_km": GEO_M / 1e3,
                "terminals": terminals, "slots_per_terminal": slots,
            })
            yield f"{place.name},{kmh:g},{profile.name},{snr:g},{len(x)},{sum(x) / len(x):.5f}"


if __name__ == "__main__":
    if len(sys.argv) not in (2, 4):
        sys.exit("usage: python -m cart.sim.sionna_traces directory [terminals slots]")
    size = tuple(map(int, sys.argv[2:])) or (80, 500)
    config.seed = 476
    torch.manual_seed(476)
    print("place,kmh,profile,snr_db,frames,loss", flush=True)
    for line in make(Path(sys.argv[1]), *size):
        print(line, flush=True)
