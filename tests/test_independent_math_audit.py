"""Equation-based regression tests. Known failures assert the intended behavior."""
from fractions import Fraction as F
from itertools import permutations
from math import log
import unittest

import numpy as np
from scipy import sparse

from afs_rgmnb.experiments.test_controls import _vote_metrics
from afs_rgmnb.methods.adaptive_sampling import initial_probabilities
from afs_rgmnb.methods.adaptive_search import AdaptiveConfig, search_subspaces
from afs_rgmnb.methods.ensemble import VotingEnsemble
from afs_rgmnb.methods.feature_scoring import jmh_scores
from afs_rgmnb.methods.mnb import MNBParameters, SubspaceMNB
from afs_rgmnb.methods.pso import PSOConfig, optimize_mnb
from afs_rgmnb.methods.random_generation import generate_parameters
from afs_rgmnb.methods.random_subspace import sample_subspace
from math_audit_reference import posterior_weights, reference_jmh, scalar_swarm, token_laws


ROWS = [[2,0,0], [1,1,0], [1,0,0], [0,2,1], [0,0,1], [1,0,3]]
LABELS = [0,0,0,1,1,2]


class IndependentMathAudit(unittest.TestCase):
    def test_unequal_priors_and_exact_complements(self):
        mixtures, scores = reference_jmh(ROWS, LABELS, 1)
        self.assertEqual(mixtures[0], [F(4,21), F(121,224), F(121,280)])
        got = jmh_scores(sparse.csr_matrix(ROWS), LABELS, alpha=1)
        np.testing.assert_allclose(got, scores, rtol=2e-14, atol=0)
        expected = [(1-.2)*s/sum(scores) + .2/3 for s in scores]
        np.testing.assert_allclose(initial_probabilities(got, epsilon=.2), expected, atol=1e-14)

    def test_subspace_product_matches_all_three_log_scores(self):
        prior, law = token_laws(ROWS, LABELS, [0,2], 1)
        posterior = posterior_weights(prior, law, [0,2])
        self.assertEqual(posterior, [F(1,72), F(3,16), F(2,27)])
        fitted = SubspaceMNB(alpha=1).fit(ROWS, LABELS, [0,2])
        np.testing.assert_allclose(fitted.feature_prob_, np.array(law, dtype=float))
        values = fitted.predict_log_scores([[0,999,2]])[0]
        np.testing.assert_allclose(np.exp(values), [float(p) for p in posterior], atol=1e-15)

    def test_exact_sampling_tree(self):
        # Enumerate paths. Capture the probabilities the actual RNG would receive.
        weights = [F(1,6), F(1,3), F(1,2)]
        masses = {}
        for order in permutations(range(3), 2):
            class Path:
                def __init__(self):
                    self.remaining = [0,1,2]
                    self.mass = 1.

                def choice(self, n, p):
                    wanted = order[3-n]
                    idx = self.remaining.index(wanted)
                    self.mass *= p[idx]
                    self.remaining.pop(idx)
                    return idx
            path = Path()
            np.testing.assert_array_equal(sample_subspace(weights, 2, rng=path), order)
            first, second = order
            exact = weights[first]*weights[second]/(1-weights[first])
            self.assertAlmostEqual(path.mass, float(exact))
            key = tuple(sorted(order))
            masses[key] = masses.get(key, 0.) + path.mass
        np.testing.assert_allclose([masses[key] for key in sorted(masses)], [3/20,4/15,7/12])

    def test_adaptive_history_from_original_counts_and_winners(self):
        search_rows = [[0,7,1],[0,1,3],[6,0,1],[1,2,0],[0,3,0]]
        search_labels = [0,2,0,1,2]
        cfg = AdaptiveConfig(2, 3, 2, 1., .2, .3, .2, 2, 8)
        result = search_subspaces(ROWS, LABELS, search_rows, search_labels, config=cfg,
                                  rng=np.random.default_rng(123), retain_draws=True)
        _, scores = reference_jmh(ROWS, LABELS, 1)
        q = np.array([.8*s/sum(scores)+.2/3 for s in scores])
        streak = 0
        for step, history in enumerate(result.history, 1):
            wins = []
            for draws, group in zip(history["draws"], history["groups"]):
                hits = []
                for draw in draws:
                    prior, law = token_laws(ROWS, LABELS, draw, 1)
                    correct = 0
                    for x, truth in zip(search_rows, search_labels):
                        w = posterior_weights(prior, law, [x[j] for j in draw])
                        correct += w.index(max(w)) == truth
                    hits.append(correct)
                np.testing.assert_allclose(group["accuracies"], np.array(hits)/len(search_rows))
                winner = draws[hits.index(max(hits))]
                self.assertEqual(group["selected_fit_columns"], winner)
                wins.append(winner)
            r = [sum(j in s for s in wins)/2 for j in range(3)]
            self.assertEqual(sum(r), 2)
            u = [x if x > .3/log(3) else .1 for x in r]
            new = np.array(u)/sum(u)
            delta = sum(abs(new-q))
            streak = streak + 1 if delta <= cfg.delta_q else 0
            self.assertAlmostEqual(history["delta"], delta)
            self.assertEqual(history["consecutive"], streak)
            q = new
            self.assertEqual(step == len(result.history), streak == cfg.rq or step == cfg.tmax)
        np.testing.assert_array_equal(result.selected_subspaces, wins)

    def test_synchronous_swarm_against_scalar_likelihood_oracle(self):
        x = [[3,0],[0,2],[1,2],[1,1],[2,1],[0,0]]
        labels = [0,1,2,1,2,0]
        # Production additionally sees an irrelevant column and a non-sorted label order.
        classes = np.array([9,2,15])
        original = np.array([[b, 99, a] for a,b in x])
        options = PSOConfig(5, 5, .7, 1.4, .18)
        state, personal, history = scalar_swarm(x, labels, 3, 2, 5, 5, .7, 1.4, .18, 42)
        got = optimize_mnb(original, classes[labels], classes=classes, feature_indices=[2,0],
                           n_features_in=3, config=options, seed=42)
        self.assertEqual(len(got.history), len(history))
        for i, (step, expected) in enumerate(zip(got.history, history)):
            scores, best, redraws, resets = expected
            self.assertEqual(step.fitness_evaluation_count, 5*(i+1))
            self.assertEqual(step.fitness_scores, tuple(scores))
            self.assertEqual(step.personal_best_scores, tuple(best))
            self.assertEqual(step.best_particle_index, best.index(max(best)))
            self.assertEqual((step.velocity_redraw_count, step.particle_reset_count), (redraws,resets))
        self.assertGreater(got.velocity_redraw_count, 0)
        self.assertGreater(got.particle_reset_count, 0)
        self.assertLess(got.particle_reset_count, 25)
        self.assertEqual(got.stop_reason, "max_iterations")
        np.testing.assert_allclose(got.positions, [z for z,v in state], atol=1e-14, rtol=0)
        np.testing.assert_allclose(got.velocities, [v for z,v in state], atol=1e-14, rtol=0)
        np.testing.assert_allclose(got.personal_best_positions, personal, atol=1e-14, rtol=0)
        best = personal[history[-1][1].index(max(history[-1][1]))]
        np.testing.assert_allclose(got.model.class_prior_, best[:3], atol=1e-14, rtol=0)
        np.testing.assert_allclose(got.model.feature_prob_, np.reshape(best[3:], (3,2)), atol=1e-14, rtol=0)

    def test_two_feature_initialization_has_normalized_uniform_tail(self):
        rng = np.random.default_rng(819)
        below = 0
        for _ in range(1000):
            draw = generate_parameters([9,2,15], [2,0], 3, rng=rng)
            below += np.count_nonzero(draw.feature_prob[:, 0] < .25)
        # P(U < V/3) = 1/6. Independent pairs in 3,000 different rows.
        self.assertLess(abs(below-500), 6*(3000*(1/6)*(5/6))**.5)

    def test_representable_leave_one_out_complement(self):
        rows = [[1,1,1],[1,1,1],[0,1,1],[0,2,2]]
        _, expected = reference_jmh(rows, [0,0,1,2], 1e-18)
        got = jmh_scores(rows, [0,0,1,2], alpha=1e-18)
        np.testing.assert_allclose(got, expected, rtol=1e-11, atol=0)

    def test_nearly_equal_token_laws_keep_their_jmh_scale(self):
        n = 10**9
        rows = [[n+(1+j)*int(i==j) for j in range(3)] for i in range(3)]
        _, expected = reference_jmh(rows, [0,1,2], 1)
        got = jmh_scores(rows, [0,1,2], alpha=1)
        q = initial_probabilities(got, epsilon=.05)
        np.testing.assert_allclose(q, [.95*s/sum(expected)+.05/3 for s in expected], rtol=1e-4)
        np.testing.assert_allclose(got, expected, rtol=1e-4, atol=0)
        permuted = jmh_scores(rows[::-1], [0,1,2], alpha=1)
        np.testing.assert_allclose(permuted, expected, rtol=1e-4, atol=0)

    def test_parameters_above_one_are_rejected(self):
        invalid = MNBParameters(np.arange(3), np.arange(2), np.array([1+1e-13, 1e-13, 1e-13]),
                                np.full((3,2), .5), 2)
        with self.assertRaises(ValueError):
            SubspaceMNB.from_parameters(invalid)
        for endpoint in (1., 1+1e-13):
            rows = np.array([[endpoint, 1e-13], [.5, .5], [.5, .5]])
            invalid_row = MNBParameters(np.arange(3), np.arange(2), np.full(3, 1/3), rows, 2)
            with self.subTest(endpoint=endpoint), self.assertRaises(ValueError):
                SubspaceMNB.from_parameters(invalid_row)

    def test_tie_diagnostic_respects_declared_order(self):
        classes = np.array([9,2,15])
        models = []
        for i in range(3):
            prior = np.full(3, .25)
            prior[i] = .5
            models.append(SubspaceMNB.from_parameters(MNBParameters(
                classes, np.arange(2), prior, np.full((3,2), .5), 2)))
        vote = VotingEnsemble(models)
        x = np.zeros((3,2), int)
        np.testing.assert_array_equal(vote.predict(x), [9,9,9])
        self.assertEqual(_vote_metrics(vote, x, classes)["voting_ties"], 3)
        for ordered in (np.array([2,9,15]), np.array(["z","a","m"])):
            with self.subTest(classes=ordered):
                other_models = [SubspaceMNB.from_parameters(MNBParameters(
                    ordered, np.arange(2), model.class_prior_, np.full((3,2), .5), 2))
                    for model in models]
                other_vote = VotingEnsemble(other_models)
                np.testing.assert_array_equal(other_vote.predict(x), [ordered[0]]*3)
                self.assertEqual(_vote_metrics(other_vote, x, ordered)["voting_ties"], 3)
