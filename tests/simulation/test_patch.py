import numpy as np
import pytest

from blastradius.simulation.patch import diffuse, summarize


def chain():
    # 0 <- 1 <- 2 <- 3 : 1 dépend de 0, 2 de 1, 3 de 2 ; adj[u] = dépendants de u
    return [[1], [2], [3], []]


def test_q1_delai_egal_profondeur():
    d = diffuse(chain(), 0, 1.0, np.random.default_rng(0))
    assert d == {1: 1, 2: 2, 3: 3}


def test_dependant_attend_sa_dependance():
    for seed in range(50):
        d = diffuse(chain(), 0, 0.3, np.random.default_rng(seed))
        assert d[2] > d[1] and d[3] > d[2]


def test_diamant_un_seul_delai_par_paquet():
    adj = [[1, 2], [3], [3], []]   # 3 dépend de 1 et de 2, qui dépendent de 0
    d = diffuse(adj, 0, 1.0, np.random.default_rng(0))
    assert d == {1: 1, 2: 1, 3: 2}


def test_pas_de_dependants():
    assert diffuse(chain(), 3, 0.5, np.random.default_rng(0)) == {}
    assert summarize(chain(), 3, 0.5, 1)["n_adopters"] == 0


def test_q_invalide():
    with pytest.raises(ValueError):
        diffuse(chain(), 0, 0.0, np.random.default_rng(0))
