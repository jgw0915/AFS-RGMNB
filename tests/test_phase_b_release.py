"""Release checks for resource admission, receipt graphs and fixed-state scoring."""
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest import TestCase
from unittest.mock import Mock, patch

import numpy as np
from scipy.sparse import csr_matrix

from afs_rgmnb.experiments.scalable import Checkpoints, fingerprint
from afs_rgmnb.methods.pso import _prepared_predict, _search_fitness
from scripts import run_phase_b as runner


def fake_unit(name, settings, identity, unit, directory, **kwargs):
    Checkpoints(directory, dict(identity, unit=unit)).write(
        "done", {"unit": unit, "evaluation": {"proposed": {"accuracy": 0.5}}})


class ReleaseChecks(TestCase):
    def test_fixed_particles_against_integer_probability_products(self):
        X = csr_matrix([[2,0,1],[0,2,1],[0,0,0],[1,1,0],[3,0,0]])
        classes = np.array([91, 17, 42])
        target = np.array([91, 17, 42, 91, 17])
        # Dyadic probabilities make the independent product calculation exact.
        prior = [.25,.25,.5]
        probs = [[.5,.25,.25],[.25,.5,.25],[.125,.125,.75]]
        pos = np.r_[prior,np.ravel(probs)]
        scores = [max(range(3), key=lambda c: prior[c] * np.prod(np.power(probs[c], row)))
                  for row in X.toarray()]
        expected = classes[scores]
        np.testing.assert_array_equal(_prepared_predict(pos,X,classes),expected)
        self.assertEqual(_search_fitness(pos,X,target,classes=classes),float(np.mean(expected==target)))

    def test_completion_graph_and_prelaunch_admission(self):
        identity = {"dataset":"synthetic","units":[0,1]}
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            output = root/fingerprint(identity)
            callback = Mock(side_effect=fake_unit)
            with patch.object(runner,"admit",side_effect=MemoryError):
                with self.assertRaises(MemoryError):
                    runner.run_configuration(output,identity,{},100,perf_counter()+30,1,1,callback)
            callback.assert_not_called()
            # Simulate one worker having persisted its result before interruption.
            fake_unit(None,None,identity,0,output/"unit_0")
            with patch.object(runner,"admit"):
                runner.run_configuration(output,identity,{},1,perf_counter()+30,1,1,callback)
                self.assertEqual(callback.call_count,1)
                self.assertEqual(callback.call_args.args[3],1)
                self.assertEqual(len(list(runner.aggregate_completed(root))),1)
                (output/"unit_0/done.json").unlink()
                with self.assertRaises(ValueError):
                    runner.run_configuration(output,identity,{},1,perf_counter()+30,1,1,callback)
                with self.assertRaises(ValueError):
                    list(runner.aggregate_completed(root))

    def test_duplicate_unit_in_different_configuration_views(self):
        with TemporaryDirectory() as tmp, patch.object(runner,"admit"):
            root = Path(tmp)
            for units in ([0],[0,1]):
                identity = {"dataset":"synthetic","units":units}
                runner.run_configuration(root/fingerprint(identity),identity,{},
                                         1,perf_counter()+30,1,1,fake_unit)
            with self.assertRaisesRegex(ValueError,"Duplicate"):
                list(runner.aggregate_completed(root))

    def test_alternate_dataset_cannot_reuse_frozen_admission_envelope(self):
        cfg, _ = runner.settings_for("20news",None,{})
        runner.validate_frozen_input("20news",cfg)
        with self.assertRaisesRegex(ValueError,"frozen dataset"):
            runner.validate_frozen_input("20news",dict(cfg, source_path="other-counts"))
