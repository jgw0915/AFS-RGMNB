"""Independent checks on Phase A's data access, pairing, accounting and recovery."""
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest

import numpy as np
from scipy.sparse import csr_matrix

from scripts import phase_a_pso as a


class PhaseATests(unittest.TestCase):
    def test_training_allowlist_only(self):
        supplied = {"fit": np.array([5, 1]), "search": np.array([2])}
        rows, fit = a.training_indices(supplied, 7)
        np.testing.assert_array_equal(rows, [5, 1, 2])
        self.assertEqual(fit, 2)
        with self.assertRaises(ValueError):
            a.training_indices(dict(supplied, search=np.array([1])), 7)

    def test_role_group_coverage_and_isolation(self):
        roles = [np.array([i,i+1]) for i in (0,2,4)]
        labels = np.tile([1,2], 3)
        a.check_roles(roles, np.arange(6), labels)
        with self.assertRaises(ValueError):
            a.check_roles(roles, np.array([0,1,0,3,4,5]), labels)
        with self.assertRaises(ValueError):
            a.check_roles(roles, np.arange(6), np.array([1,1,1,2,1,2]))

    def test_paired_positions_and_scaled_velocities(self):
        pairs = []
        for bound in (1e-8, 1e-4):
            rng = np.random.default_rng(42)
            cfg = a.pso.PSOConfig(4,2,1.4,1.4,bound)
            pairs.append([a.pso._initialize_particle(np.array([1,2]), np.arange(3), 3,
                                                     config=cfg, rng=rng) for _ in range(4)])
        for (z1,v1),(z2,v2) in zip(*pairs):
            np.testing.assert_array_equal(z1,z2)
            np.testing.assert_allclose(v1/1e-8, v2/1e-4, atol=5e-16, rtol=0)

    def test_observer_preserves_trajectory_and_random_budget(self):
        X = csr_matrix([[4,1],[2,3],[0,2],[1,0]])
        y = np.array([1,1,2,2])
        cfg = a.pso.PSOConfig(6,3,1.4,1.4,.3)
        res, events = a.observe_swarm(X,y,np.unique(y),cfg,42)
        plain = a.pso.optimize_mnb(X,y,classes=[1,2],feature_indices=[0,1],n_features_in=2,
                                   config=cfg,seed=42)
        self.assertEqual(res.history, plain.history)
        np.testing.assert_array_equal(res.positions, plain.positions)
        record = a.provenance(res,events)
        self.assertEqual(record["moves"],18)
        self.assertEqual(record["coordinates"],108)
        self.assertEqual(record["resets"], np.sum(events=="reset"))
        self.assertEqual(record["accepted"] + record["resets"],18)
        data = a.diagnostics.SearchData(X,y,X,y)
        model, curve, extra = a.matched_random(data,res)
        self.assertEqual(6+extra,24)
        self.assertEqual(len(curve),4)
        self.assertEqual(curve[-1],np.mean(model.predict(X)==y))

    def test_provenance_strict_best_and_tied_leader(self):
        def step(i, scores, best, idx, resets):
            return SimpleNamespace(fitness_scores=scores, personal_best_scores=best, best_fitness=max(best),
                                   best_particle_index=idx, particle_reset_count=resets, iteration=i,
                                   fitness_evaluation_count=2*(i+1))
        history = [step(0,[.1,.2],[.1,.2],1,0), step(1,[.1,.4],[.1,.4],1,1),
                   step(2,[.4,.3],[.4,.4],0,0)]
        result = SimpleNamespace(history=history, positions=np.zeros((2,6)), particle_reset_count=1,
                                 velocity_redraw_count=7, fitness_evaluation_count=6, iterations=2,
                                 best_fitness=.4, stop_reason="max_iterations",
                                 diagnostics=SimpleNamespace(steps=[dict(accepted_absolute_movement=.1)]))
        events = np.array([["accepted","reset"],["accepted","accepted"]])
        row = a.provenance(result,events)
        self.assertEqual(row["winner"],"accepted")
        self.assertEqual((row["gbest_reset"],row["gbest_accepted"]), (1,0))
        self.assertEqual((row["pbest_accepted"],row["pbest_reset"]), (1,1))
        self.assertFalse(row["accepted_beats_fresh"])
        self.assertEqual(row["pbest_ties"],1)

    def test_seed_schedule(self):
        expected = np.random.SeedSequence([43,1]).generate_state(1)[0]
        self.assertEqual(a.group_seed(43,1), int(expected))
        seeds = [a.group_seed(s,g) for s in (42,43,44) for g in range(3)]
        self.assertEqual(len(set(seeds)),9)

    def test_atomic_checkpoint_and_mismatched_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"case.json"
            path.with_suffix(".tmp").write_text("{")
            self.assertFalse(a.completed(path, {"seed":42}))
            a.persist(path, dict(identity={"seed":42},result={"members":[1,2,3]}))
            self.assertTrue(a.completed(path, {"seed":42}))
            self.assertFalse(path.with_suffix(".tmp").exists())
            with self.assertRaises(ValueError):
                a.completed(path, {"seed":43})
