"""Frozen factors and portable case identity. No numerical imports at startup."""
import json
import platform
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from importlib.metadata import version

from afs_rgmnb.experiments.checkpoints import fingerprint
from afs_rgmnb.experiments.resource_limits import estimate_bytes, MIB

ROOT = Path(__file__).resolve().parents[2]
STAGES = tuple("S"+str(i) for i in range(9))
PLAN = json.loads((ROOT/"configs/experiments/phase_c_progressive.json").read_bytes())
PINS = json.loads((ROOT/"configs/deployment/phase_c_inputs.json").read_bytes())
LEVELS = {k:v for change in PLAN["factors"].values() for k,v in change.items()}


def require(test, reason):
    if not test:
        raise ValueError(reason)


def validate(values):
    require(set(values)==set(LEVELS) and all(type(x) is int and x in LEVELS[k]
            for k,x in values.items()),"Outside frozen factor levels")
    return values


def settings(path):
    cfg=json.loads(Path(path).read_text("utf-8-sig"))
    require(set(cfg)=={"inputs","output","scratch","workers","threads","max_memory_mib",
                     "min_free_mib","min_disk_mib","max_seconds","bag_reference","fit_diagnostics"},
            "Unexpected or missing deployment fields")
    for k in ("workers","threads","max_memory_mib","min_free_mib","min_disk_mib"):
        require(type(cfg[k]) is int and cfg[k]>0,"Invalid "+k)
    require(cfg["max_seconds"] is None or type(cfg["max_seconds"]) is int and cfg["max_seconds"]>0,
            "max_seconds must be null or positive integer")
    require(set(cfg["inputs"])==set(PINS) and type(cfg["fit_diagnostics"]) is bool,"Missing dataset or flag")
    for k in ("output","scratch"):
        require(isinstance(cfg[k],str) and cfg[k].strip(),"Invalid path")
        cfg[k]=str((ROOT/cfg[k]).resolve())
    require(cfg["output"]!=cfg["scratch"],"Separate output and scratch directories")
    for name,path in cfg["inputs"].items():
        require(isinstance(path,str) and path.strip(),"Invalid data path")
        cfg["inputs"][name]=str((ROOT/path).resolve())
    require(set(cfg["bag_reference"])=={"m","G"},"Set m and G for BAG")
    validate(dict(PLAN["reference"],**cfg["bag_reference"]))
    return cfg


def variants(stage, proposal=None):
    ref=PLAN["reference"]
    if proposal:
        require(proposal["next_stage"]==stage and stage not in ("S0","S1"),"Wrong proposal stage")
        ref=validate(proposal["values"])
    if stage=="S8":
        panel=proposal["combined"] if proposal else PLAN["combined"]
        require(set(panel)==set(PLAN["combined"]) and panel["reference"]=={},"S8 needs original and four named slots")
        choices={k:validate(dict(PLAN["reference"],**v)) for k,v in panel.items()}
        require(len(set(map(fingerprint,choices.values())))==len(choices),"Duplicate S8 setting")
        return choices
    if stage in ("S0","S5"):
        return {"base":ref}
    field,levels=next(iter(PLAN["factors"][stage].items()))
    return {field+str(x):dict(ref,**{field:x}) for x in levels}


def methods(stage,cfg):
    return (["B01","B02","B03","BAG"]+(["B01F","B02F"] if cfg["fit_diagnostics"] else [])
            +["P01"]+([] if stage=="S0" else ["P02","P03","P04","P05"])
            +(["P06"] if stage=="S5" else []))


def environment(threads):
    paths=["scripts/progressive","scripts/run_scale_up.py","src/afs_rgmnb",
           "configs/experiments/phase_c_progressive.json","configs/deployment/phase_c_inputs.json"]
    def git(*args):
        return subprocess.check_output(["git","-C",str(ROOT),*args],text=True).strip()
    files=git("ls-files","--",*paths).splitlines()
    require(files and not git("status","--porcelain","--",*paths),"Use a clean committed implementation")
    code=fingerprint({p:sha256((ROOT/p).read_bytes().replace(b"\r\n",b"\n")).hexdigest() for p in files})
    return dict(commit=git("log","-1","--format=%H","--",*paths),code=code,build_scope="active-v2",
                python=platform.python_version(),os=platform.platform(),cpu=platform.processor(),
                arch=platform.machine(),threads=threads,
                deps={x:version(x) for x in ("numpy","scipy","scikit-learn","threadpoolctl","psutil")})


def jobs(cfg,env,stage,profile,dataset=None,level=None,unit=None,proposal=None):
    require(stage in STAGES and profile in ("screening","full"),"Unknown stage or profile")
    choices=variants(stage,proposal)
    require(not level or level in choices,"Unknown configuration for this stage")
    for name in ([dataset] if dataset else PINS):
        meta=PINS[name]
        for u in ([unit] if unit else (101,102)):
            for seed in ([42] if profile=="screening" else [42,43,44]):
                for label,params in choices.items():
                    if level and level!=label:
                        continue
                    core=dict(dataset=name,unit=u,seed=seed,values=params,fixed=PLAN["fixed"],
                              variant="partial_random",bag=cfg["bag_reference"],arms=methods(stage,cfg),
                              dataset_sha=meta["sha256"],partition=meta["units"][str(u)]["partition"],
                              source_sha=meta["sources"]["source"],env=env)
                    spec=dict(**core,stage=stage,level=label,lineage=proposal)
                    yield dict(**spec,id=fingerprint(spec),shared=fingerprint(core))


def estimate(job):
    x=job["values"]
    n=PINS[job["dataset"]]["classes"]
    m,g,l,t,p,i=(x[k] for k in ("m","G","L","Tmax","Np","Imax"))
    mem=estimate_bytes(classes=n,features=m,particles=p,groups=g,search_rows=3100,
        source_bytes=(82 if n>20 else 26)*MIB,controls=True,feature_rounds=t,candidates=l,
        method_variant="partial_random")
    # Full vocabulary bagger, history, sparse slicing, transient receipt copies.
    mem+=3*8*n*60000+128*MIB+128*p*(i+1)+16*m*3100
    disk=12+(g*(m+500)*8*10+t*g*l*128)//MIB
    budget=g*p*(i+1)
    return dict(memory_mib=1+mem//MIB,disk_mib=disk,candidates_max=g*l*t,
                pso_max=budget if "P05" in job["arms"] else 0,
                unique_max=0 if job["stage"]=="S0" else g*p*(1+i*(3 if job["stage"]=="S5" else 2))+budget)
