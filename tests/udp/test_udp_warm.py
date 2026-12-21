import threading
import time

from cart.recovery.lm import Specials
from cart.udp.warm import LENGTH, Activity, WarmScorer


class Slow:
    name, specials, max_len, machine = "m", Specials(1, 2, 3), 100, "test"

    def __init__(self):
        self.calls, self.running, self.overlap = [], 0, False

    def score(self, ids, at, top_k):
        self.running += 1
        self.overlap |= self.running > 1
        time.sleep(0.01)
        self.calls.append(len(ids))
        self.running -= 1
        return [{7: -0.1}]


def test_real_calls_pass_through_and_never_overlap_a_dummy():
    inner = Slow()
    warm = WarmScorer(inner)
    assert (warm.name, warm.machine) == ("m", "test")
    t = threading.Thread(target=lambda: [warm.ping() for _ in range(5)])
    t.start()
    assert [warm.score([1, 3, 2], [1], 1) for _ in range(5)] == [[{7: -0.1}]] * 5
    t.join()
    assert inner.calls.count(LENGTH) == 5 and inner.calls.count(3) == 5 and not inner.overlap


def test_no_dummy_while_a_message_is_on_its_way():
    now = [0.0]
    activity = Activity(1000, clock=lambda: now[0])
    warm = WarmScorer(Slow(), activity.idle)
    assert warm.ping()
    activity.touch()
    now[0] = 999
    assert not warm.ping()
    now[0] = 1000
    assert warm.ping()
