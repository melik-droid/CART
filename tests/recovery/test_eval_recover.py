import math

from cart.core.packetizer import Layout, PacketConfig
from cart.recovery.eval_recover import expected_false_accepts, lost_blocks


def test_lost_blocks_and_digest_loss():
    lay = Layout(80, PacketConfig())  # 10 blocks, 4 packets
    blocks, no_digest = lost_blocks(lay, [0])
    assert blocks == sorted(lay.packets[0]) and no_digest == set()
    carrier = [p for p in range(len(lay.packets)) if set(lay.digests_in(p)) & set(blocks)]
    blocks2, nd2 = lost_blocks(lay, [0, carrier[0]])
    assert blocks2 == sorted(lay.packets[0] + lay.packets[carrier[0]])
    assert nd2 == set(blocks2) & set(lay.digests_in(0) + lay.digests_in(carrier[0]))
    assert nd2 >= set(blocks) & set(lay.digests_in(carrier[0]))


def test_expected_false_accepts():
    assert math.isclose(expected_false_accepts([256], 1), 1 - (255 / 256) ** 256)
    assert expected_false_accepts([], 2) == 0
