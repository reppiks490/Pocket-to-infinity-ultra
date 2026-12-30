import copy
from itertools import product
import math
from pathlib import Path
import random
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ultra.common import digest, Refusal
from ultra.runtime import Runtime, STUDY, STUDY_DESC
from ultra.research import run, ROUTES, SAMPLE

def calc(name,**args):
    return run("research."+name,args,"execute")["result"]


class Research(unittest.TestCase):
    def test_all_contracts_and_input_guards(self):
        rt = Runtime()
        self.assertEqual(len(ROUTES),9)
        for k,d in rt.catalog.items():
            with self.subTest(route=k):
                args = d["example_arguments"]
                plan = rt.call(k,args,"plan")
                self.assertFalse(plan["attempted"])
                self.assertNotIn("result",plan)
                result = rt.call(k,args,"execute")
                self.assertEqual(result["plan_sha256"],plan["plan_sha256"])
                self.assertEqual(result["result_sha256"],digest(result["result"]))
                self.assertFalse(result["trading_authorized"])
                for bad in ({}, dict(args,extra=0), {a:None for a in args}):
                    with self.assertRaises(Refusal):
                        rt.call(k,bad,"plan")
                for key in args:
                    with self.assertRaises(Refusal):
                        rt.call(k,dict(args,**{key:True}),"plan")

    def test_vintage_publication_is_causal(self):
        releases = [dict(period=2,known_at=5,value=22),dict(period=1,known_at=3,value=11),
                    dict(period=1,known_at=1,value=9),dict(period=2,known_at=3,value=21)]
        out = calc("vintages",releases=releases,cutoffs=[0,1,2,3,5])
        self.assertEqual(out["snapshots"],[[None,None],[9,None],[9,None],[11,21],[11,22]])
        self.assertEqual(out["release_times"][-1],[3,5])
        with self.assertRaises(Refusal):
            calc("vintages", releases=releases*2,cutoffs=[1])

    def test_purging_irregular_labels(self):
        f = calc("purged_folds",origins=[0,3,4,8,10,18,30],label_known=[1,8,6,20,10,19,32],
                 warmup=3,window=2,gap=2)["folds"]
        self.assertEqual(f[0],dict(train=[0],purged=[1,2],test=[3,4],strictly_before=6))
        self.assertEqual(f[1]["train"],[0,1,2,4])
        self.assertEqual(f[1]["purged"],[3])
        with self.assertRaises(Refusal):
            calc("purged_folds", origins=[1,3],label_known=[3,4],warmup=1,window=1,gap=0)

    def test_overlap_against_discrete_counting(self):
        rng = random.Random(180)
        for _ in range(60):
            start = [rng.randrange(18) for _ in range(rng.randint(1,25))]
            end = [i+rng.randrange(1,7) for i in start]
            ticks = [sum(a<=i<b for a,b in zip(start,end)) for i in range(max(end))]
            out = calc("event_overlap",start=start,end=end)
            self.assertEqual(out["peak"],max(ticks))
            self.assertEqual(out["active_duration"],sum(v!=0 for v in ticks))
            for a,b,z in zip(start,end,out["uniqueness"]):
                self.assertAlmostEqual(z,sum(1/i for i in ticks[a:b])/(b-a))
        far = calc("event_overlap",start=[0,999999999991,999999999991,999999999991],
                   end=[999999999990,999999999992,999999999992,999999999992])
        self.assertAlmostEqual(far["uniqueness"][-1],1/3)

    def test_moving_blocks_manual_reference(self):
        changes = [2,-1,2,0,-1]
        args = dict(actual=[0]*5,baseline=[3]*5,candidate=[3-d for d in changes],block=2,draws=200,seed=19)
        oracle = random.Random(19)
        samples = []
        for _ in range(200):
            u,v,w = [oracle.randrange(5) for _ in range(3)]
            samples.append(sum(changes[j%5] for j in (u,u+1,v,v+1,w))/5)
        samples.sort()
        out = calc("block_gain",**args)
        self.assertEqual(out["percentile_95"],[samples[4],samples[194]])
        self.assertAlmostEqual(out["mae_gain"],.4)

    def test_selection_uses_joint_resampling(self):
        # Perfectly anti-correlated gains. Independent resampling changes the answer.
        a,b = [2,0,2,0],[0,2,0,2]
        inputs = dict(actual=[0]*4,baseline=[1.5]*4,predictions=[a,b],block=1,draws=1000,seed=4)
        out = calc("reality_check",**inputs)
        self.assertEqual(out["best_indices"],[0,1])
        rng = random.Random(4)
        count = sum(abs(sum(1 if rng.randrange(4)%2 else -1 for _ in range(4)))>=2 for _ in range(1000))
        self.assertAlmostEqual(out["adjusted_p"],(count+1)/1001)
        inputs["baseline"]=[0]*4
        self.assertEqual(calc("reality_check",**inputs)["adjusted_p"],1)

    def test_no_future_feedback(self):
        args = dict(**SAMPLE,delay=3,rate=1.0)
        out = calc("delayed_pool",**args)
        other = calc("delayed_pool",**dict(args,actual=[2,4,6,40,30,20,40,80]))
        self.assertEqual(out["pooled"][:6],other["pooled"][:6])
        self.assertEqual(out["weights"][4],[1/(1+math.exp(-1)),math.exp(-1)/(1+math.exp(-1))])
        self.assertNotEqual(out["weights"][6],other["weights"][6])

    def test_likelihood_at_boundaries_and_all_binary_sequences(self):
        def ll(pairs):
            return sum(k*math.log(k/sum(pairs)) for k in pairs if k)
        for series in product([0,1],repeat=6):
            out = calc("breach_clusters",misses=list(series),nominal=.5)
            counts = [series[1:].count(i) for i in [0,1]]
            self.assertAlmostEqual(out["lr_independence"],2*(sum(ll(r) for r in out["transitions"])-ll(counts)))
            self.assertAlmostEqual(out["lr_frequency"],2*(ll([series.count(0),series.count(1)])+6*math.log(2)))

    def test_revision_changes_the_winner(self):
        r = calc("revision_impact",first=[0]*4,final=[1]*4,baseline=[0]*4,candidate=[1]*4)
        self.assertEqual(r["changed_sign_at"],[0,1,2,3])
        self.assertTrue(r["winner_reversed"])
        self.assertEqual((r["first_gain"],r["final_gain"]),(-1,1))

    def test_stack_minimum_and_causality(self):
        f = dict(actual=[2,2,2,2,9,9], baseline=[1]*6, predictions=[[3]*6,[-1]*6],
                 delay=2,window=3,penalty=1)
        r = calc("window_stack", **f)
        self.assertEqual(r["training_ranges"], [None]*4+[[0,3],[1,4]])
        self.assertEqual(r["blend"],[0]*4+[.25,.25])
        self.assertEqual(r["pooled"],[1]*4+[1.5,1.5])
        alt = calc("window_stack",**dict(f,actual=[2,2,2,2,-9,-9]))
        self.assertEqual(r["pooled"],alt["pooled"])
        flat = calc("window_stack",**dict(f,predictions=[[1]*6,[1]*6]))
        self.assertEqual(flat["specialist"],[None]*6)
        with self.assertRaises(Refusal):
            calc("window_stack",**dict(f,window=5))

    def test_stack_against_direct_loss_grid(self):
        rng=random.Random(79)
        for _ in range(20):
            y,b,p,q=[[rng.random()*6 for i in range(11)] for _ in range(4)]
            out=calc("window_stack",actual=y,baseline=b,predictions=[p,q],delay=1,window=10,penalty=.5)
            def loss(v,w):
                return sum((y[i]-b[i]-w*(v[i]-b[i]))**2+.5*(w*(v[i]-b[i]))**2 for i in range(10))
            optimum=loss([p,q][out["specialist"][-1] or 0],out["blend"][-1])
            for row in [p,q]:
                self.assertLessEqual(optimum,min(loss(row,k/100) for k in range(101))+1e-10)

    def test_workflow_separation_and_limits(self):
        args = copy.deepcopy(STUDY_DESC["example_arguments"])
        rt = Runtime()
        result = rt.call(STUDY,args,"execute")["result"]
        args["final"] = [1000]*8
        alternative = rt.call(STUDY,args,"execute")["result"]
        self.assertEqual(result["steps"][0],alternative["steps"][0])
        self.assertNotEqual(result["steps"][1],alternative["steps"][1])
        for bad in (dict(args,block=5),dict(args,delay=8),dict(args,first=[1]*9),
                    dict(args,predictions=[[0]*8]*16)):
            with self.assertRaises(Refusal):
                rt.call(STUDY,bad,"plan")
        with self.assertRaises(Refusal):
            calc("reality_check",actual=[0]*1024,baseline=[1]*1024,
                 predictions=[[0]*1024]*3,block=1,draws=5000,seed=4)


if __name__=="__main__":
    unittest.main()
