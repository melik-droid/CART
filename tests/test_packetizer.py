import random

import pytest

from cart.core.packet import ControlPacket, PacketType, decode, encode_control
from cart.core.packetizer import Layout, PacketConfig, Reassembly, packetize, wide_stride
from cart.fakes import FakeRecoverer, FakeTokenizer
from cart.interface import packet_digest


def message(n, exact_share=0.1, seed=0):
    r = random.Random(seed)
    return [(r.randrange(50_368), r.random() < exact_share) for _ in range(n)]


def receive(packets, config=PacketConfig()):
    packets = [decode(p) for p in packets]
    state = Reassembly(packets[0], config)
    for p in packets[1:]:
        state.add(p)
    return state


def number(packet):
    return decode(packet).header.packet_no


def without(packets, numbers):
    return [p for p in packets if number(p) not in numbers]


# --- layout


def test_wide_stride_matches_documented_example():
    n = 14
    assert [i * wide_stride(n) % n + 1 for i in range(n)][:7] == [1, 4, 7, 10, 13, 2, 5]


@pytest.mark.parametrize("n", [0, 1, 2, 7, 8, 9, 24, 25, 159, 400])
def test_every_text_token_and_digest_is_sent_once(n):
    layout = Layout(n, PacketConfig())
    blocks = [b for p in layout.packets for b in p]
    assert sorted(blocks) == list(range(layout.blocks))
    assert sorted(t for b in blocks for t in layout.tokens_of(b)) == list(range(n))
    assert all(1 <= len(layout.tokens_of(b)) <= 8 for b in blocks)
    if len(layout.packets) > 1:
        digests = [b for i in range(len(layout.packets)) for b in layout.digests_in(i)]
        assert sorted(digests) == sorted(blocks)


@pytest.mark.parametrize("distance", [None, 1, 2, 100])
def test_digest_travels_in_another_packet(distance):
    layout = Layout(159, PacketConfig(digest_distance=distance))
    for i, members in enumerate(layout.packets):
        assert not set(members) & set(layout.digests_in(i))


def test_burst_does_not_take_a_block_and_its_digest():
    layout = Layout(159, PacketConfig())  # 7 packets, distance 3
    for start in range(len(layout.packets) - 2):
        lost = range(start, start + 3)
        lost_blocks = {b for i in lost for b in layout.packets[i]}
        lost_digests = {b for i in lost for b in layout.digests_in(i)}
        assert not lost_blocks & lost_digests


# --- lossless round trip ("done" condition of A2)


@pytest.mark.parametrize("exact_share", [0, 0.1, 0.5, 1])
@pytest.mark.parametrize("n", [1, 2, 8, 9, 24, 25, 100, 173, 400])
def test_lossless_round_trip(n, exact_share):
    tokens = message(n, exact_share, seed=n)
    packets = packetize(7, tokens)
    assert max(map(len, packets)) <= 85
    state = receive(packets)
    assert state.tokens() == [t for t, _ in tokens]
    assert state.verified() and state.missing_packets() == []


def test_order_and_duplicates_do_not_matter():
    tokens = message(173)
    packets = packetize(7, tokens) * 2
    random.Random(1).shuffle(packets)
    assert receive(packets).verified()


def test_text_round_trip_through_tokenizer():
    t = FakeTokenizer()
    text = "Pay 250 USD by 12 May, then confirm the order  and\nwrite back to me."
    tokens = t.tokenize_message(text)
    assert t.decode(receive(packetize(1, tokens)).tokens()) == text


def test_other_packet_sizes():
    config = PacketConfig(frame_bytes=125, block_tokens=16, blocks_per_packet=2, exact_copies=1)
    tokens = message(300)
    packets = packetize(1, tokens, config)
    assert max(map(len, packets)) <= 125
    assert receive(packets, config).verified()


# --- losses


def test_every_packet_describes_the_whole_message():
    packets = packetize(7, message(173))
    count = len({number(p) for p in packets})
    for p in packets:
        state = receive([p])
        assert state.missing_packets() == [i for i in range(count) if i != number(p)]


def test_exact_packets_are_sent_twice_first_and_last():
    packets = packetize(7, message(173))
    count = decode(packets[0]).header.exact_packets
    assert count and packets[:count] == packets[-count:]
    assert all(decode(p).header.type == PacketType.EXACT for p in packets[:count])
    assert receive(packets[count:]).verified() and receive(packets[:-count]).verified()


def test_positions_unknown_without_exact_tokens():
    state = receive(without(packetize(7, message(173)), {0}))
    assert not state.positions_known and state.missing_packets() == [0]
    with pytest.raises(ValueError):
        state.recover_input()


def test_lost_text_packet_is_recovered_with_the_shared_interface():
    tokens = message(173)
    ids = [t for t, _ in tokens]
    packets = packetize(7, tokens)
    recoverer = FakeRecoverer(1.0)
    recoverer.register(ids)
    first_text = decode(packets[0]).header.exact_packets
    for lost in range(first_text, max(map(number, packets)) + 1):
        state = receive(without(packets, {lost}))
        assert state.missing_packets() == [lost] and state.tokens() is None
        partial, missing, digests = state.recover_input()
        assert 2 <= len(missing) <= 3 and set(digests) == set(missing)
        for block, at in missing.items():
            assert digests[block] == packet_digest(block, [ids[i] for i in at])
            assert all(partial[i] is None for i in at)
        for block, result in recoverer.recover(partial, missing, [], digests).items():
            assert state.fill(block, result.tokens)
        assert state.tokens() == ids
        assert state.verified()


def test_partly_recovered_packet_is_still_missing():
    tokens = message(173, exact_share=0)
    state = receive(without(packetize(7, tokens), {2}))
    _, missing, _ = state.recover_input()
    block, at = next(iter(missing.items()))
    assert state.fill(block, [tokens[i][0] for i in at])
    assert state.missing_packets() == [2]
    assert len(state.recover_input()[1]) == len(missing) - 1


def test_wrong_recovery_is_rejected():
    tokens = message(173, exact_share=0)
    state = receive(without(packetize(7, tokens), {2}))
    block, at = next(iter(state.recover_input()[1].items()))
    right = [tokens[i][0] for i in at]
    assert not state.fill(block, [right[0] ^ 1, *right[1:]])
    assert not state.fill(block, right[:-1])
    assert state.missing_packets() == [2]


def test_message_hash_survives_any_single_text_loss():
    packets = packetize(7, message(173, exact_share=0))
    assert all(receive(without(packets, {i})).message_hash for i in range(len(packets)))


# --- bad input


def test_control_packets_round_trip():
    for p in (ControlPacket(9, PacketType.NACK, (0, 3, 255)), ControlPacket(9, PacketType.ACK)):
        assert decode(encode_control(p)) == p


def test_malformed_packets_raise_value_error():
    packets = packetize(7, message(173))
    r = random.Random(0)
    for p in packets:
        if decode(p).header.type == PacketType.TEXT:
            for cut in range(len(p)):
                with pytest.raises(ValueError):
                    Reassembly(decode(p[:cut]))
    for _ in range(5000):  # random damage may pass, but must not raise anything else
        p = bytearray(r.choice(packets))
        p[r.randrange(len(p))] = r.randrange(256)
        try:
            if not isinstance(decode(bytes(p)), ControlPacket):
                receive([bytes(p)])
        except ValueError:
            pass


def test_packet_of_another_message_is_rejected():
    state = receive(packetize(7, message(173)))
    with pytest.raises(ValueError):
        state.add(decode(packetize(8, message(173))[0]))


def test_limits():
    with pytest.raises(ValueError):
        packetize(1, [])
    with pytest.raises(ValueError):
        packetize(1, message(3000, 0))
    with pytest.raises(ValueError):
        PacketConfig(blocks_per_packet=4)  # 97 bytes
