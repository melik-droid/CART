from cart.recovery.build_dataset import assign_splits, build, camel_conversations


def test_camel_filter():
    chats = [["a"] * 12, ["b"] * 11, ["caf\u00e9"] + ["c"] * 11, ["d  x"] * 13]
    out = camel_conversations(chats, count=10, length=12, seed=1)
    assert sorted(map(tuple, out)) == sorted([("a",) * 12, ("d x",) * 12])


def test_assign_splits_third():
    s = assign_splits([f"c{i}" for i in range(60)], 476)
    assert sum(v == "tune" for v in s.values()) == 20 and set(s.values()) == {"tune", "final"}
    assert sum(v == "tune" for v in assign_splits([f"i{i}" for i in range(20)], 476).values()) == 7


def test_build_is_deterministic():
    camel = [[f"c{i}-{k}" for k in range(12)] for i in range(6)]
    iot = [[f"i{i}-{k}" for k in range(12)] for i in range(3)]
    a, b = build(camel, iot, 476), build(camel, iot, 476)
    assert a == b and a[0].id == "camel-000" and a[-1].id == "iot-02"
    assert {c.split for c in a if c.src == "iot"} <= {"tune", "final"}
