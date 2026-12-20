from cart.recovery.eval_lm import rank


def test_rank_counts_better_combinations():
    assert rank([{5: 0.0, 6: -1.0}], [5]) == 1
    assert rank([{5: 0.0, 6: -1.0}], [6]) == 2
    assert rank([{5: 0.0}], [9]) == float("inf")
