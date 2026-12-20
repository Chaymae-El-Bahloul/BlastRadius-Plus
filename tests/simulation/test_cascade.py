import numpy as np

from blastradius.simulation.cascade import simulate

# 0 -> 1 -> 2 -> 3 (la compromission de 0 atteint 1, puis 2, puis 3) ; 0 -> 4
ADJ = [[1, 4], [2], [3], [], []]


def run(audited_idx=(), origin=0, p=1.0):
    aud = np.zeros(5, dtype=bool)
    aud[list(audited_idx)] = True
    return simulate(ADJ, aud, origin, p, np.random.default_rng(0))[0]


def test_full_propagation():
    assert run() == 5


def test_audited_node_blocks_its_downstream():
    assert run([1]) == 2          # seuls 0 et 4 sont compromis : 2 et 3 sont protégés


def test_audited_origin_infects_nobody():
    assert run([0]) == 0


def test_zero_probability_infects_only_origin():
    assert run(p=0.0) == 1
