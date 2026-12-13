import unittest
import numpy as np
from scipy.sparse import csr_matrix
from scripts.progressive import bagging as bg


class BenchmarkTests(unittest.TestCase):
    def setUp(self):
        self.X=csr_matrix([[4,1,1,0],[1,1,1,0],[0,1,0,0],[0,1,0,0]])
        self.y=np.array([0,0,1,2])

    def test_weighted_presence(self):
        # c0 perfectly separated (4), each singleton has Pearson 4/3
        np.testing.assert_allclose(bg.chi_scores(self.X,self.y),[8/3,0,8/3,0])
        np.testing.assert_array_equal(bg.rank(self.X,self.y,3),[0,2,1])
        np.testing.assert_array_equal(bg.rank(self.X*50,self.y,2),[0,2])
        with self.assertRaises(ValueError):
            bg.rank(self.X,self.y,5)

    def test_missing_class_count_smoothing(self):
        p,t=bg.fit(self.X,self.y,3,[0,0,0,2])
        np.testing.assert_allclose(p,[4/7,2/7,1/7])
        np.testing.assert_allclose(t[0],[13/22,4/22,4/22,1/22])
        np.testing.assert_allclose(t[2],.25)
        np.testing.assert_allclose(t.sum(1),1)
        np.testing.assert_allclose(bg.fit(self.X,self.y,3)[0],[.5,.25,.25])
        self.assertEqual(bg.predict(bg.log_model((p,t)),self.X).shape,(4,))
        with self.assertRaises(ValueError):
            bg.fit(self.X,self.y,4)

    def test_bootstrap_and_vote(self):
        rows=bg.bootstrap(40,42,0)
        np.testing.assert_array_equal(rows,bg.bootstrap(40,42,0))
        self.assertLess(len(set(rows)),40)
        self.assertFalse(np.array_equal(rows,bg.bootstrap(40,42,1)))
        pred,ties=bg.vote([[1,2],[0,2]],3)
        np.testing.assert_array_equal(pred,[0,2])
        self.assertEqual(ties,1)
