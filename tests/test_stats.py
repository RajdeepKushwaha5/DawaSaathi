"""Confidence intervals and paired tests used in the results tables."""

import pytest

from dawasaathi.stats import cluster_bootstrap_ci, mcnemar_exact, wilson_ci


def test_wilson_ci_brackets_the_rate():
    low, high = wilson_ci(12, 33)
    assert low < 12 / 33 < high
    assert 0.0 <= low and high <= 1.0


def test_wilson_ci_handles_zero_and_all():
    assert wilson_ci(0, 10)[0] == 0.0
    assert wilson_ci(10, 10)[1] == pytest.approx(1.0)


def test_mcnemar_counts_only_discordant_pairs():
    a = {"x": True, "y": True, "z": False, "w": True}
    b = {"x": True, "y": False, "z": False, "w": False}
    result = mcnemar_exact(a, b)
    assert (result["a_only"], result["b_only"]) == (2, 0)
    assert result["p"] == pytest.approx(0.5)      # 2 of 2 discordant: two-sided 2 * 0.5^2


def test_mcnemar_strong_difference_is_significant():
    a = {i: i < 12 for i in range(33)}
    b = {i: False for i in range(33)}
    assert mcnemar_exact(a, b)["p"] < 0.001


def test_cluster_bootstrap_is_deterministic_and_brackets_the_rate():
    clusters = [(3, 4), (1, 2), (5, 5), (0, 3), (2, 2)]     # (right, total) per bill
    first = cluster_bootstrap_ci(clusters, seed=1)
    assert first == cluster_bootstrap_ci(clusters, seed=1)
    assert first[0] < 11 / 16 < first[1]
