from cart.udp.proxy import Channel


class Script:
    """Loss model that drops the given slots."""

    def __init__(self, drop):
        self.drop = set(drop)

    def lost(self, slot):
        return slot in self.drop


def test_channel_serializes_and_counts_dropped_slots():
    ch = Channel(Script({1}), rtt_ms=600, frame_ms=26)
    assert ch.admit(0) == 26 + 300
    assert ch.admit(0) is None  # slot 1 dropped, but it still takes its frame
    assert ch.admit(0) == 3 * 26 + 300  # third frame
    assert ch.slots == 3


def test_channel_idle_link_starts_now():
    ch = Channel(Script(set()), 600, 26)
    ch.admit(0)
    assert ch.admit(1000) == 1000 + 26 + 300
