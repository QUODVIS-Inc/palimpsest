import itertools,unittest
from analysis import *
class Test(unittest.TestCase):
    def test_exact(self):
        p=[2,1,7,3,4];v=[2,10,1,5,9];c=2.;bounds=(2,20);choices=[1,2,4]
        def parts(order):
            if not order:yield [];return
            for k in set(min(len(order),s) for s in choices+[len(order)]):
                for g in parts(order[k:]):yield [order[:k]]+g
        brute=max(group_score(g,p,v,c,bounds) for o in itertools.permutations(range(len(p))) for g in parts(o))
        exact=exact_small(p,v,c,bounds,choices)
        self.assertAlmostEqual(brute,exact)
        for o in itertools.permutations(range(len(p))):
            self.assertLessEqual(beam_fixed_order(o,p,v,c,bounds,choices,16),exact+1e-9)
        self.assertGreaterEqual(fractional_upper(p,v,bounds)+1e-9,exact)
    def test_fractional(self):
        # One job of 10 ms, unit reward, deadline U(0,10).
        self.assertAlmostEqual(fractional_upper([10],[1],(0,10)),.5)
        self.assertAlmostEqual(fractional_upper([10],[1],(10,20)),1.)
    def test_whole(self):
        self.assertAlmostEqual(group_score([[0,1,2]],[1,2,3],[1,2,3],1,(0,10)),group_score([[2,0,1]],[1,2,3],[1,2,3],1,(0,10)))
if __name__=="__main__":unittest.main()
