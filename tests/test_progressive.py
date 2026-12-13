"""No private archives needed, including on Windows CI."""
from concurrent.futures import ProcessPoolExecutor
from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
from io import StringIO
import json
from multiprocessing import get_context
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock

import numpy as np
from scipy.sparse import csr_matrix
from afs_rgmnb.experiments.checkpoints import Checkpoints, fingerprint, run_lock
from afs_rgmnb.experiments.diagnostics import SearchData
from afs_rgmnb.methods import pso
from scripts import run_scale_up as cli, phase_c_report as report
from scripts.progressive import design as d, engine, inputs, scheduler as s

CFG=d.ROOT/"configs/deployment/lab_server.example.json"
SMOKE=d.ROOT/"reports/phase-c-progressive-scale-up/smoke/manifest.json"


def tiny(stage, directory, guard=lambda *args: None, flipped=False):
    rng=np.random.default_rng(2)
    x,y,z=[csr_matrix(rng.integers(0,6,(15,12))) for _ in range(3)]
    a=np.tile([1,4,7],5)
    job=dict(values=dict(m=4,G=3,L=2,Tmax=2,Np=4,Imax=2),seed=42,
             bag=dict(m=5,G=4),arms=d.methods(stage,d.settings(CFG)))
    data=(SearchData(x,a,y,a),z,np.roll(a,1) if flipped else a,np.arange(12))
    return engine.compute(job,data,Checkpoints(directory,job),guard)


class Progressive(TestCase):
    def setUp(self):
        tmp=TemporaryDirectory(prefix="實驗 data ")
        self.addCleanup(tmp.cleanup)
        self.base=Path(tmp.name)
        self.cfg=d.settings(CFG)
        self.cfg.update(output=str(self.base/"out"),scratch=str(self.base/"tmp"))
        self.config=self.base/"local.json"
        self.config.write_text(json.dumps(self.cfg),encoding="utf8")

    def invoke(self,*args):
        buf=StringIO()
        with redirect_stdout(buf),redirect_stderr(buf),mock.patch.object(d,"environment",return_value={}):
            cli.main(["--config",str(self.config),*args])
        return buf.getvalue()

    def test_plan_profiles_are_dry_and_reusable(self):
        for stage,n in zip(d.STAGES,[12,48,48,48,48,12,36,60,60]):
            full=json.loads(self.invoke("plan","--stage",stage,"--profile","full"))
            small=json.loads(self.invoke("plan","--stage",stage))
            self.assertEqual((full["cases"],small["cases"]),(n,n//3))
            self.assertLess({r["id"] for r in small["schedule"]},{r["id"] for r in full["schedule"]})
        self.assertFalse(Path(self.cfg["output"]).exists())
        a,b=[next(d.jobs(self.cfg,{},st,"full")) for st in ("S1","S2")]
        self.assertEqual(a["shared"],b["shared"])
        self.assertNotEqual(a["id"],b["id"])
        self.assertNotEqual(a["id"],next(d.jobs(self.cfg,{"threads":3},"S1","full"))["id"])

    def test_invalid_cli_and_settings(self):
        for args in (["run"],["plan","--stage","S9"],["status","--unit","103"]):
            with self.assertRaises(SystemExit):
                self.invoke(*args)
        for args in (["plan","--stage","S1","--level","m8"],["plan","--stage","S5","--workers","2"]):
            with self.assertRaises(ValueError):
                self.invoke(*args)
        for key,value in (("threads",0),("max_seconds",-1),("bag_reference",{"m":129,"G":3})):
            self.config.write_text(json.dumps({**self.cfg,key:value}),encoding="utf8")
            with self.assertRaises(ValueError):
                d.settings(self.config)

    def test_missing_input_lock_and_capacity(self):
        self.cfg["inputs"]["20news"]=str(self.base/"absent")
        with self.assertRaisesRegex(ValueError,"pack"):
            inputs.load(self.cfg,"20news",101)
        s.folders(self.cfg)
        with run_lock(s.output(self.cfg)):
            self.assertTrue(s.active(self.cfg))
        self.assertFalse(s.active(self.cfg))
        with self.assertRaises(MemoryError):
            s.capacity(self.cfg,4000,2,1)
        with self.assertRaises(TimeoutError):
            s.capacity(self.cfg,500,2,1,0)

    def test_wrong_partition_rejected_even_for_intact_pack(self):
        f=self.base/"small.npz"
        self.cfg["inputs"]["lsu"]=str(f)
        x=csr_matrix(np.tile(np.eye(3),(3,1)))
        a=dict(data=x.data,indices=x.indices,indptr=x.indptr,shape=np.array(x.shape),rows=np.arange(9),
               labels=np.tile([0,1,2],3),groups=np.arange(9),
               u101_0=np.arange(3),u101_1=np.arange(3,6),u101_2=np.arange(6,9))
        np.savez(f,**a)
        meta=dict(size=f.stat().st_size,sha256=inputs.file_sha256(f),classes=3,
                  array_hashes={k:inputs.digest(v) for k,v in a.items()},units={"101":{"roles":{}}})
        with mock.patch.dict(inputs.PINS,lsu=meta),self.assertRaisesRegex(ValueError,"partition"):
            inputs.load(self.cfg,"lsu",101)

    def test_spawn_all_arm_sets(self):
        with ProcessPoolExecutor(2,mp_context=get_context("spawn")) as pool:
            jobs={k:pool.submit(tiny,k,self.base/k) for k in d.STAGES}
            for stage,future in jobs.items():
                z=future.result()["outcomes"]
                self.assertEqual(set(z),set(d.methods(stage,self.cfg)))
                self.assertEqual((z["B01"]["training_rows"],z["B02F"]["training_rows"]),(30,15))
                self.assertEqual(z["BAG"]["width"],5)

    def test_inertia_pairs_and_legacy_validation(self):
        for cls,c in [(pso.PSOConfig,0.),(engine.InertiaOnly,1.4)]:
            with self.assertRaises(ValueError):
                cls(4,2,c,c,None,"partial_random",1e-10,1.)
        draws={0.:[],1.4:[]}
        original=pso._initialize_particle
        def record(*args,**kwargs):
            pair=original(*args,**kwargs)
            draws[kwargs["config"].c1].append(np.stack(pair).copy())
            return pair
        with mock.patch.object(pso,"_initialize_particle",record):
            rec=tiny("S5",self.base)
        self.assertGreaterEqual(len(draws[0.]),12)
        np.testing.assert_array_equal(draws[0.][:4],draws[1.4][:4])
        for group in rec["groups"]:
            a,b=[group["traces"][k] for k in ("P05","P06")]
            for k in ("layout","initial_sha","evaluations"):
                self.assertEqual(a[k],b[k])
        self.assertEqual({rec["outcomes"][k]["evaluations"] for k in ["P02","P04","P05","P06"]},{36})

    def test_member_resume_and_validation_isolation(self):
        def stop(step,i,n):
            if step=="member_saved" and i==0:
                raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            tiny("S5",self.base,stop)
        calls=[]
        resumed=tiny("S5",self.base,lambda *args:calls.append(args))
        self.assertNotIn(("P05",0,0),calls)
        fresh=tiny("S5",self.base/"fresh")
        self.assertGreaterEqual(fresh["feature"]["feature_s"],sum(fresh["feature"]["kernels"].values()))
        flipped=tiny("S5",self.base/"flipped",flipped=True)
        for other in [flipped,fresh]:
            self.assertEqual(resumed["groups"],other["groups"])
            for k,v in resumed["outcomes"].items():
                self.assertEqual(v["search"],other["outcomes"][k]["search"])
                self.assertEqual(v["accuracy"],fresh["outcomes"][k]["accuracy"])

    def test_pending_status_and_export(self):
        args=["--stage","S2","--level","G50"]
        self.assertEqual(json.loads(self.invoke("status",*args))["counts"],{"pending":4})
        with mock.patch.object(inputs,"load",return_value=None) as load:
            with self.assertRaisesRegex(ValueError,"Incomplete"):
                self.invoke("verify",*args)
            self.assertEqual({(c.args[1],c.args[2]) for c in load.call_args_list},
                             {(ds,u) for ds in d.PINS for u in (101,102)})
        dst=self.base/"empty.json"
        self.invoke("export",*args,"--destination",str(dst))
        summaries=report.aggregate(report.unpack(dst))
        self.assertEqual(len(summaries["status"]),4)
        self.assertEqual(summaries["summary"],[])

    def test_cli_worker_resume_verify_and_propose(self):
        args=["--stage","S1","--unit","101","--dataset","lsu","--level","m256"]
        real=next(x for x in report.unpack(SMOKE)["records"]
                  if x["job"]["dataset"]=="lsu" and x["job"]["stage"]=="S1")
        with mock.patch.object(s,"preflight"),mock.patch.object(s,"capacity",return_value={}), \
             mock.patch.object(inputs,"load",return_value=None), \
             mock.patch.object(engine,"compute",return_value=real["record"]["result"]) as fn:
            self.invoke("run",*args)
            self.invoke("resume",*args)
            fn.assert_called_once()
            self.assertEqual(json.loads(self.invoke("verify",*args))["counts"],{"complete":1})
        where=str(self.base/"proposal.json")
        self.invoke("recommend",*args,"--pick","m256","--destination",where)
        selection=["--stage","S2","--selection",where]
        self.assertEqual(json.loads(self.invoke("plan",*selection))["schedule"][0]["values"]["m"],256)
        with self.assertRaisesRegex(ValueError,"confirm"):
            self.invoke("run",*selection)

    def test_report_from_public_evidence(self):
        payload=report.unpack(SMOKE)
        tables=report.aggregate(payload)
        self.assertEqual(len(tables["results"]),60)
        pairs=[x for x in tables["paired"] if x["against"]=="B02"]
        self.assertEqual(sum(x["delta_pp"]>0 for x in pairs),2)
        self.assertEqual(sum(x["delta_s"] is None for x in pairs),0)
        resumed=deepcopy(payload)
        item=next(x for x in resumed["records"] if x["job"]["stage"]=="S1")
        item["record"]["resumed"]=True
        item["engineering"]["receipt_sha"]=fingerprint(item["record"])
        excluded=[p for p in report.aggregate(resumed)["paired"] if p["id"]==item["job"]["id"]]
        self.assertTrue(excluded and all(x["delta_s"] is None for x in excluded))
        with self.assertRaises(ValueError):
            bad=deepcopy(payload)
            bad["records"][0]["record"]["result"]["outcomes"]["B02"]["accuracy"]=.34
            report.validate(bad)
        folder=self.base/"import"
        self.invoke("import","--package",str(SMOKE),"--destination",str(folder))
        self.assertTrue((folder/"summary.csv").exists())
        from tools.verify_phase_c_report import verify
        with (self.base/"console.txt").open("w",encoding="cp1252") as log,redirect_stdout(log):
            report.write_report(payload,self.base/"xlsx")
        verify(self.base/"xlsx")
