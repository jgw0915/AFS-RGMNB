from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np
from scipy.sparse import csr_matrix

from afs_rgmnb.methods.pso import PSOConfig, _move_swarm, optimize_mnb
from afs_rgmnb.methods.partial_random import PartialLayout
from afs_rgmnb.methods.adaptive_search import AdaptiveConfig
from afs_rgmnb.experiments.scalable import Checkpoints, fit_compact
from afs_rgmnb.experiments.diagnostics import SearchData


class VelocityTests(unittest.TestCase):
    def setUp(self):
        self.X = csr_matrix([[2,1,0],[0,5,1],[0,1,3]]*2)
        self.y = np.array([3,8,1]*2)
        self.cfg = PSOConfig(12,5,1.4,1.4,None,"partial_random",1e-10,1.)
        self.layout = PartialLayout.estimate(self.X[:, :2], self.y, [3,8,1], [0,1], 3, 9, 1.)

    def run_swarm(self, cfg, fast=True):
        return optimize_mnb(self.X,self.y,classes=[3,8,1],feature_indices=[0,1],
                            n_features_in=3,config=cfg,seed=9,compact=True,prepared_fitness=fast)

    def test_ambiguous_missing_nonfinite(self):
        for a,b in [(None,1),(0,None),(0,0),(2,1),(np.nan,1),(0,np.inf),(True,2)]:
            with self.assertRaises(ValueError):
                replace(self.cfg,velocity_lower_bound=a,velocity_upper_bound=b)
        with self.assertRaises(ValueError):
            replace(self.cfg,vmax=.4)

    def test_legacy_and_reference(self):
        legacy = PSOConfig(12,5,1.4,1.4,1e-5,"partial_random")
        sym = replace(self.cfg, velocity_lower_bound=-1e-5,velocity_upper_bound=1e-5)
        a,b = map(self.run_swarm,[legacy,sym])
        self.assertEqual(a.history,b.history)
        self.assertEqual(a.diagnostics.steps,b.diagnostics.steps)
        np.testing.assert_array_equal(a.positions,b.positions)
        c = self.run_swarm(self.cfg)
        self.assertEqual(c.diagnostics.initial_sha,a.diagnostics.initial_sha)
        self.assertGreater(c.particle_reset_count,0)
        for d in (self.run_swarm(self.cfg),self.run_swarm(self.cfg,False)):
            np.testing.assert_array_equal(c.personal_best_positions,d.personal_best_positions)
            self.assertEqual(c.history,d.history)
        np.testing.assert_array_equal(c.model.feature_prob_[c.layout.fixed], self.layout.theta)
        for res in [c,self.run_swarm(replace(self.cfg,n_particles=1))]:
            self.assertTrue(np.all((res.velocities>=1e-10)&(res.velocities<=1.)))

    def test_redraw_and_positive_decrease(self):
        z = np.array([[.2,.3,.5,.8,.2,.5,.5]])
        cfg = replace(self.cfg,n_particles=1,velocity_lower_bound=.001,velocity_upper_bound=.1)
        v = np.array([[-1,1,.05,.01,.09,.03,.03]])/.9
        from afs_rgmnb.methods.pso import SwarmDiagnostics
        trace = SwarmDiagnostics(z,compact=True)
        p,s,r,t = _move_swarm(z,v,z,z[0],classes=[3,8,1],feature_indices=[0,1],
                             n_features_in=3,config=cfg,rng=np.random.default_rng(1),
                             trace=trace,layout=self.layout)
        self.assertEqual((r,t),(2,0))
        m = trace.steps[0]["movement"]["all"]
        self.assertEqual((m["low"],m["high"]),(1,1))
        self.assertTrue(np.all((s>=.001)&(s<=.1)))
        np.testing.assert_allclose(s[0,2:],v[0,2:]*.9)
        self.assertAlmostEqual(p[0,3],.81/1.10)
        self.assertLess(p[0,3],.8)

    def test_bounds_bind_resume(self):
        with TemporaryDirectory() as temp:
            args = (SearchData(self.X,self.y,self.X,self.y),AdaptiveConfig(1,1,2,1.,.05,1.,.01,2,2))
            cp = Checkpoints(Path(temp),{})
            fit_compact(*args,self.cfg,1,2,cp)
            with self.assertRaisesRegex(ValueError,"configuration"):
                fit_compact(*args,replace(self.cfg,velocity_lower_bound=-1.),1,2,cp)
