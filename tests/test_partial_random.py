"""Independent checks of the proposed two-row revision and legacy boundary."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from scipy.sparse import csr_matrix

from afs_rgmnb.data.splitting import GroupSplit
from afs_rgmnb.experiments.diagnostics import SearchData, random_budget_control
from afs_rgmnb.experiments.resource_limits import estimate_bytes
from afs_rgmnb.experiments.runner import evaluate_fold
from afs_rgmnb.experiments.scalable import Checkpoints, fit_compact
from afs_rgmnb.methods.adaptive_search import AdaptiveConfig
from afs_rgmnb.methods.ensemble import VotingEnsemble
from afs_rgmnb.methods.mnb import class_log_scores
from afs_rgmnb.methods.partial_random import PartialLayout, PartialScorer
from afs_rgmnb.methods.pso import PSOConfig, _move_swarm, optimize_mnb


class PartialTests(unittest.TestCase):
    def setUp(self):
        self.classes = np.array([81, -3, 14, 2])
        self.y = np.repeat(self.classes, 2)
        self.X = csr_matrix([[2,999,1], [3,1,0], [0,5,0], [0,7,0],
                             [1,2,4], [0,1,2], [3,9,2], [0,7,0]])
        self.cols = np.array([2, 0])
        self.data = SearchData(self.X[:, [2, 1, 0]], self.y, self.X, self.y)
        self.cfg = PSOConfig(19, 5, 1.4, 1.4, .19, "partial_random")
        self.adaptive = AdaptiveConfig(3, 2, 2, 2., .05, 1., .01, 2, 3)

    def layout(self, seed=7, alpha=1):
        return PartialLayout.estimate(self.X[:, self.cols], self.y, self.classes,
                                      self.cols, 3, seed, alpha)

    def run_one(self, seed=7, **kwargs):
        return optimize_mnb(self.X, self.y, classes=self.classes, feature_indices=self.cols,
                            n_features_in=3, config=kwargs.pop("config", self.cfg), seed=seed,
                            diagnostics=True, **kwargs)

    def test_layout_draws_and_hand_estimates(self):
        expected = np.array([[2/8, 6/8], [.5, .5], [7/9, 2/9], [3/7, 4/7]])
        pairs = set()
        for seed in range(16):
            layout = self.layout(seed)
            self.assertEqual(layout.dimension, 8)
            self.assertLess(*layout.pair)
            pairs.add(tuple(layout.pair))
            np.testing.assert_array_equal(layout.theta, expected[layout.fixed])
            with self.assertRaises(ValueError):
                layout.theta[0, 0] = 1
            z = layout.draw(np.random.default_rng(seed))
            uniform = np.random.default_rng(seed).random(8)
            want = np.concatenate([v/v.sum() for v in np.split(uniform, [4, 6])])
            np.testing.assert_array_equal(z, want)
            p = layout.decode(z)
            np.testing.assert_array_equal(layout.encode(p), z)
            np.testing.assert_array_equal(p.feature_prob[layout.pair].ravel(), z[4:])
            np.testing.assert_array_equal(p.feature_prob[layout.fixed], layout.theta)
            self.assertTrue(np.all((z > 0) & (z < 1)))
            np.testing.assert_allclose(p.feature_prob.sum(axis=1), 1.)
            self.assertAlmostEqual(sum(p.class_prior), 1.)
        self.assertGreater(len(pairs), 1)

    def test_invalid_layout_and_position(self):
        for count in (1, 2):
            with self.assertRaises(ValueError):
                PartialLayout.estimate(self.X[:count*2, self.cols], self.y[:count*2],
                                       self.classes[:count], self.cols, 3, 7, 1)
        with self.assertRaises(ValueError):
            replace(self.cfg, method_variant="partial")
        for bad in (0., -1., np.nan, np.inf, 1., .1):
            with self.assertRaises(ValueError):
                self.layout().decode([bad, .25, .25, .25, .5, .5, .5, .5])

    def test_fixed_cache_bitwise_reference_and_dynamic_priors(self):
        layout = self.layout()
        scorer = PartialScorer(layout, self.X[:, self.cols], True)
        self.assertEqual(scorer.cache.nbytes, 8*8*2)
        rng = np.random.default_rng(13)
        for _ in range(40):
            z = layout.draw(rng)
            actual = scorer.scores(z)
            reference = class_log_scores(self.X, layout.decode(z))
            np.testing.assert_array_equal(actual, reference)
            np.testing.assert_array_equal(scorer.predict(z), self.classes[reference.argmax(1)])
        for i, label in enumerate(self.classes):
            z[:4] = .1
            z[i] = .7
            self.assertEqual(scorer.predict(z)[2], label)
        z[:4] = .25
        self.assertEqual(scorer.predict(z)[2], self.classes[0])

    def test_reset_one_redraw_and_one_accepted(self):
        layout = self.layout()
        cfg = replace(self.cfg, n_particles=2, vmax=.5)
        positions = np.tile([.25]*4+[.5]*4, (2, 1))
        v = np.zeros_like(positions)
        v[0, 1] = -.4
        v[0, 4] = 1.
        v[1, 0] = .1
        z, speeds, redraws, resets = _move_swarm(
            positions, v, positions, positions[0], classes=self.classes,
            feature_indices=self.cols, n_features_in=3, config=cfg,
            rng=np.random.default_rng(42), layout=layout)
        self.assertEqual((redraws, resets), (1, 1))
        self.assertTrue(np.all(np.abs(speeds) <= .5))
        np.testing.assert_allclose(z[1, :4], np.array([.34, .25, .25, .25])/1.09)
        for pos in z:
            np.testing.assert_array_equal(layout.decode(pos).feature_prob[layout.fixed], layout.theta)

    def test_trajectory_history_and_random_control(self):
        ref = self.run_one()
        fast = self.run_one(prepared_fitness=True, compact=True)
        repeat = self.run_one()
        self.assertEqual(ref.history, repeat.history)
        self.assertGreater(ref.particle_reset_count, 0)
        self.assertGreater(ref.velocity_redraw_count, 0)
        self.assertEqual(fast.diagnostics.cache_bytes, 128)
        self.assertEqual(ref.layout.metadata(), fast.layout.metadata())
        self.assertTrue(np.all(np.diff([h.best_fitness for h in ref.history]) >= 0))
        self.assertEqual(ref.fitness_evaluation_count, 19*6)
        for field in ("positions", "velocities", "personal_best_positions", "fitness_scores"):
            np.testing.assert_array_equal(getattr(ref, field), getattr(fast, field))
        for field in ("velocity_redraw_count", "particle_reset_count", "best_fitness"):
            self.assertEqual([getattr(h, field) for h in ref.history],
                             [getattr(h, field) for h in fast.history])
        np.testing.assert_array_equal(ref.layout.encode(ref.model.parameters_),
                                      ref.personal_best_positions[ref.history[-1].best_particle_index])
        control = random_budget_control(self.data, ref)
        rng = np.random.default_rng(np.random.SeedSequence([7, 117]))
        pop = list(ref.diagnostics.initial_positions) + [ref.layout.draw(rng) for _ in range(95)]
        scores = [np.mean(self.classes[class_log_scores(self.X, ref.decode(z)).argmax(1)] == self.y)
                  for z in pop]
        np.testing.assert_array_equal(ref.layout.encode(control.parameters_), pop[np.argmax(scores)])
        single = self.run_one(config=replace(self.cfg, n_particles=1))
        self.assertEqual((single.stop_reason, single.fitness_evaluation_count), ("positions_identical", 1))

    def test_legacy_default_and_memory(self):
        default = PSOConfig(19, 5, 1.4, 1.4, .19)
        self.assertEqual(default.method_variant, "total_random")
        self.assertEqual(self.run_one(config=default).positions.shape, (19, 12))
        kwargs = dict(classes=169, features=128, particles=50, groups=3, search_rows=1182)
        saving = estimate_bytes(**kwargs) - estimate_bytes(**kwargs, method_variant="partial_random")
        self.assertEqual(saving, 10*8*50*167*128 - 8*1182*167)

    def test_compact_interruption_and_identity(self):
        with TemporaryDirectory() as tmp:
            cp = Checkpoints(Path(tmp), {"dataset":"synthetic"})
            args = (self.data, self.adaptive, self.cfg, 11, 12)
            def stop():
                if cp.read("swarm_0000"):
                    raise TimeoutError
            with self.assertRaises(TimeoutError):
                fit_compact(*args, cp, guard=stop)
            recovered = fit_compact(*args, cp)
            full = fit_compact(*args, Checkpoints(Path(tmp)/"full", {}), prepared=False)
            for left, right in zip(recovered[0].members, full[0].members, strict=True):
                np.testing.assert_array_equal(left.feature_prob_, right.feature_prob_)
            for group in recovered[4]:
                self.assertEqual(group["evaluations"], self.cfg.n_particles +
                                 group["control_additional_evaluations"])
            with self.assertRaisesRegex(ValueError, "configuration"):
                fit_compact(self.data, self.adaptive, replace(self.cfg, method_variant="total_random"),
                            11, 12, cp)
            for key, bad in (("pair", [1,1]), ("fixed_sha256", "wrong")):
                record = cp.read("swarm_0000")
                original = cp.read("swarm_0000")
                record["contract"]["partial"][key] = bad
                cp.write("swarm_0000", record)
                with self.assertRaisesRegex(ValueError, "layout"):
                    fit_compact(*args, cp)
                cp.write("swarm_0000", original)

    def test_search_only_nonunit_alpha_and_heldout_isolation(self):
        rows = np.arange(8)
        split = GroupSplit(rows, rows+8, rows+16)
        with TemporaryDirectory() as tmp:
            path = Path(tmp)
            for scale in (1, 100):
                X = np.vstack([self.data.X_fit.toarray(), self.X.toarray(), self.X.toarray()*scale])
                evaluate_fold(X, np.tile(self.y, 3), split, adaptive=self.adaptive, pso=self.cfg,
                              seed=42, fold_index=0, source_feature_ids=np.arange(3),
                              controls=True, random_control=True, output=path)
                model = VotingEnsemble.load(path/"ensemble.npz")
                if scale == 1:
                    saved = model
                self.assertEqual(saved.layouts, model.layouts)
                for member, old, meta in zip(model.members, saved.members, model.layouts, strict=True):
                    np.testing.assert_array_equal(member.feature_prob_, old.feature_prob_)
                    np.testing.assert_array_equal(member.class_prior_, old.class_prior_)
                    for i, label in enumerate(model.classes):
                        if i not in meta["pair"]:
                            counts = self.X.toarray()[self.y == label][:, member.feature_indices_].sum(0)
                            expected = (counts+2)/(counts.sum()+4)
                            np.testing.assert_array_equal(member.feature_prob_[i], expected)
