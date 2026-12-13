import unittest

import numpy as np
from scipy.sparse import csr_matrix

from afs_rgmnb.experiments.datasets import _bounded_counts
from afs_rgmnb.experiments.diagnostics import SearchData
from afs_rgmnb.methods.ensemble import VotingEnsemble
from afs_rgmnb.methods.mnb import class_statistics, SubspaceMNB
from scripts.run_partial_panel import evaluate, full_fitted


class PanelTests(unittest.TestCase):
    def test_bounded_loader_identical_csr(self):
        rows = ["TACGACGTA", "TTCGACGTAT", "", "ACGTNNNACGT"]*65
        a, b = (_bounded_counts(rows, n) for n in (None, 128))
        self.assertEqual(a.shape, b.shape)
        for key in ("data", "indices", "indptr"):
            np.testing.assert_array_equal(getattr(a, key), getattr(b, key))

    def test_full_control_crosses_block_boundary(self):
        rng = np.random.default_rng(24)
        X = csr_matrix(rng.integers(0, 6, size=(38, 21)))
        labels = np.tile(np.arange(19), 2)
        stats = class_statistics(X, labels)
        data = SearchData(X, labels, X[::-1], labels)
        model = SubspaceMNB.from_statistics(stats, np.arange(21), alpha=.5)
        self.assertEqual(full_fitted(stats, data, X, labels, .5),
                         evaluate(VotingEnsemble([model]), data, X, labels))
