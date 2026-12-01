"""Independent checks for Phase B execution and recovery."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import weakref

import numpy as np
from scipy.sparse import csr_matrix

from afs_rgmnb.experiments.diagnostics import SearchData, random_budget_control
from afs_rgmnb.experiments.resource_limits import admit, estimate_bytes
from afs_rgmnb.experiments.scalable import Checkpoints, compact_swarm, fit_compact
from afs_rgmnb.methods.adaptive_search import AdaptiveConfig, search_subspaces
from afs_rgmnb.methods.mnb import _counts, class_log_scores
from afs_rgmnb.methods.pso import PSOConfig, _prepared_predict, optimize_mnb
from afs_rgmnb.methods.random_generation import position_to_parameters
from afs_rgmnb.methods.random_subspace import sample_subspace_race
from scripts import run_phase_b as scheduler


class PhaseBTests(unittest.TestCase):
    def setUp(self):
        X = csr_matrix([[2,0,0,1],[0,5,0,1],[0,0,6,2],[4,0,0,1],[0,3,0,1],[0,0,2,1]])
        y = np.array([2,0,1,2,0,1])
        self.data = SearchData(X,y,X,y)
        self.cfg = PSOConfig(20,3,1.4,1.4,.2)
        self.adaptive = AdaptiveConfig(3,2,2,1.,.05,1.,.01,2,4)

    def test_prepared_scores_preserve_exact_and_near_ties(self):
        X = self.data.X_search[:, [3,0,2]]
        classes = np.array([2,1,0])
        conditional = [.25,.25,.5]
        near = [np.nextafter(.25,1.),.25,.5]
        z = np.array([.25,.25,.5,*conditional,*conditional,*near])
        params = position_to_parameters(z,classes,np.arange(3),3)
        expected = classes[class_log_scores(X,params).argmax(axis=1)]
        np.testing.assert_array_equal(expected,_prepared_predict(z,_counts(X),classes))
        tie = np.array([1/3]*3 + conditional*3)
        np.testing.assert_array_equal(_prepared_predict(tie,_counts(X),classes),[2]*len(expected))

    def test_compact_preserves_trajectory_and_control(self):
        data = self.data
        args = dict(classes=[2,1,0],feature_indices=[3,1,0],n_features_in=4,config=self.cfg,seed=19)
        ref = optimize_mnb(data.X_search,data.y_search,**args,diagnostics=True)
        optimized = optimize_mnb(data.X_search,data.y_search,**args,compact=True,prepared_fitness=True)
        np.testing.assert_array_equal(ref.positions,optimized.positions)
        np.testing.assert_array_equal(ref.velocities,optimized.velocities)
        np.testing.assert_array_equal(ref.personal_best_positions,optimized.personal_best_positions)
        np.testing.assert_array_equal(ref.diagnostics.initial_positions,optimized.diagnostics.initial_positions)
        for plain, compact in zip(ref.history,optimized.history,strict=True):
            self.assertEqual(plain.best_fitness,compact.best_fitness)
            self.assertEqual(plain.best_particle_index,compact.best_particle_index)
            self.assertEqual(plain.particle_reset_count,compact.particle_reset_count)
            self.assertEqual(plain.velocity_redraw_count,compact.velocity_redraw_count)
            self.assertEqual(plain.fitness_evaluation_count,compact.fitness_evaluation_count)
            self.assertFalse(compact.personal_best_scores)
        summary = compact_swarm(data,args["classes"],args["feature_indices"],self.cfg,19,controls=True)
        expected = random_budget_control(data,ref)
        np.testing.assert_array_equal(summary["random"],np.r_[expected.class_prior_,expected.feature_prob_.ravel()])
        self.assertEqual(summary["control_additional_evaluations"]+self.cfg.n_particles,
                         ref.fitness_evaluation_count)
        np.testing.assert_array_equal(summary["model"],np.r_[ref.model.class_prior_,ref.model.feature_prob_.ravel()])

    def test_round_resume_and_swarm_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            cp = Checkpoints(Path(tmp)/"interrupt", {"run":1})
            full = Checkpoints(Path(tmp)/"full", {"run":1})
            args = (self.data,self.adaptive,self.cfg,13,18)
            def interrupt_after_feature():
                if cp.read("features")["history"][-1]["iteration"] == 1:
                    raise TimeoutError
            with self.assertRaises(TimeoutError):
                fit_compact(*args,cp,guard=interrupt_after_feature)
            self.assertFalse(cp.read("swarm_0000"))
            def interrupt_after_swarm():
                if cp.read("swarm_0000"):
                    raise TimeoutError
            with self.assertRaises(TimeoutError):
                fit_compact(*args,cp,guard=interrupt_after_swarm)
            first = cp.read("swarm_0000")
            recovered = fit_compact(*args,cp)
            self.assertEqual(cp.read("swarm_0000"),first)
            continuous = fit_compact(*args,full)
            self.assertEqual(json.loads(json.dumps(recovered[1].history)),
                             json.loads(json.dumps(continuous[1].history)))
            for a,b in zip(recovered[0].members,continuous[0].members,strict=True):
                np.testing.assert_array_equal(a.feature_prob_,b.feature_prob_)
            for a,b in zip(recovered[4],continuous[4],strict=True):
                self.assertEqual(json.loads(json.dumps(a["history"])),
                                 json.loads(json.dumps(b["history"])))

    def test_population_released_between_members(self):
        refs = []
        def observe(*args,**kwargs):
            self.assertTrue(all(ref() is None for ref in refs))
            result = optimize_mnb(*args,**kwargs)
            refs.append(weakref.ref(result.positions))
            return result
        with tempfile.TemporaryDirectory() as tmp, patch(
            "afs_rgmnb.experiments.scalable.optimize_mnb",side_effect=observe
        ):
            ensemble,*_ = fit_compact(self.data,self.adaptive,self.cfg,42,42,
                                       Checkpoints(Path(tmp),{"unit":0}))
        self.assertEqual(len(ensemble.members),3)
        self.assertTrue(all(ref() is None for ref in refs))

    def test_atomic_checksum_identity_and_limits(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            cp = Checkpoints(directory,{"revision":1})
            cp.write("fold",{"accuracy":.4})
            self.assertEqual(cp.read("fold"),{"accuracy":.4})
            with self.assertRaises(ValueError):
                Checkpoints(directory,{"revision":2}).read("fold")
            value = json.loads((directory/"fold.json").read_bytes())
            value["body"]["payload"]["accuracy"] = .5
            (directory/"fold.json").write_text(json.dumps(value))
            with self.assertRaises(ValueError):
                cp.read("fold")
            required = estimate_bytes(classes=169,features=128,particles=50,groups=3,search_rows=1100)
            admit(required,workers=1,limit=2*required,directory=directory,available=4*required,disk=10**9)
            with self.assertRaises(MemoryError):
                admit(required,workers=4,limit=2*required,directory=directory,available=4*required,disk=10**9)
            with self.assertRaises(MemoryError):
                admit(required,workers=1,limit=2*required,directory=directory,available=4*required,disk=0)

    def test_race_matches_independent_ordered_law(self):
        weights = np.array([.15,.30,.55])
        rng = np.random.default_rng(726)
        counts = np.zeros((3,3))
        n = 12000
        for _ in range(n):
            i,j = sample_subspace_race(weights,2,rng=rng)
            counts[i,j] += 1
        expected = (weights[:,None]*weights)/(1-weights[:,None])
        np.fill_diagonal(expected,0)
        np.testing.assert_allclose(counts/n,expected,rtol=0,atol=.013)


def synthetic_unit(name, settings, identity, unit, directory, *, deadline, limits):
    seed = scheduler.seed_children([42,unit],1)[0]
    cp = Checkpoints(directory, dict(identity,unit=unit))
    r = dict(unit=unit,evaluation={"proposed":{"accuracy":seed/2**32}})
    cp.write("done",r)
    return r


class SchedulerTests(unittest.TestCase):
    def test_parallel_order_and_resume(self):
        from time import perf_counter

        identity = {"units":[2,0,1], "dataset":"synthetic"}
        with tempfile.TemporaryDirectory() as tmp, patch.object(scheduler, "admit"):
            seq, par = (Path(tmp)/name for name in ("seq","par"))
            for path, workers in ((seq,1),(par,2)):
                scheduler.run_configuration(path,identity,{},1,perf_counter()+60,1,workers,synthetic_unit)
            a,b = [Checkpoints(path,identity).read("complete") for path in (seq,par)]
            self.assertEqual(a["units"],b["units"])
            self.assertEqual(a["accuracy"],b["accuracy"])
            with patch.object(scheduler,"ProcessPoolExecutor",side_effect=AssertionError):
                scheduler.run_configuration(par,identity,{},1,perf_counter()+60,1,2,synthetic_unit)

    def test_training_role_cannot_call_outer_split(self):
        matrix = csr_matrix(np.arange(60).reshape(12,5))
        labels = np.repeat([0,1,2],4)
        loaded = matrix,labels,np.arange(12),np.arange(12),0,{}
        with patch.object(scheduler,"load_training",return_value=loaded), patch.object(
            scheduler,"group_aware_splits",side_effect=AssertionError
        ):
            data, X, y, roles, _ = scheduler.prepare("20news",{"cv":{}},"training",101)
        self.assertEqual(set(y),{0,1,2})
        self.assertEqual(sum(roles["rows"]),12)
        self.assertEqual(X.shape[1],data.X_fit.shape[1])
