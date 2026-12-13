"""Read-only recovery gate for the released 84-case experiment. Run without -O."""
import itertools
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from scripts.run_velocity import C, ROWS, R, OUT, b, environment, phase_a, read
from tools import export_velocity as exporter
from tools.report_partial_panel import digest, verified


def verify():
    if not __debug__:
        raise RuntimeError("Run with Python assertions enabled")
    manifest = json.loads((R/"experiment_manifest.json").read_bytes())
    env = environment()
    assert env == manifest["environment"] and C == manifest["settings"]
    assert env["commit"] == "63cc2ab1450ac936d0eb0df1401f250e9719868f"
    ids = {f"{d}-{u}-{s}-{v}" for d,u,s,v in itertools.product(
        ("20news","lsu"), (101,102), (42,43,44), C["bounds"])}
    assert len(ids)==len(ROWS)==84 and ids=={x["id"] for x in ROWS}
    old = {}
    for row,entry in zip(ROWS,manifest["cases"],strict=True):
        name,unit,root,v = row["dataset"],int(row["unit"]),int(row["seed"]),row["config"]
        k = f"{name}-{unit}-{root}"
        assert row["id"]==entry["id"]==k+"-"+v and entry["status"]=="complete"
        if k not in old:
            old[k]=read(name,unit,root,"partial_random",phase_a(name,unit,root))
            cfg,base_hash = b.settings_for(name,None,{})
            assert base_hash==old[k]["identity"]["config"]
            b.verify_inputs(name,cfg,"training",old[k]["identity"]["sources"])
        ref=old[k]
        base=dict(row=row,env=env,sources=ref["identity"]["sources"],roles=ref["roles"],
                  base=ref["identity"]["config"],
                  swarms=[(s["contract"],s["initial_sha"]) for s in ref["swarms"]])
        path=OUT/entry["id"]
        assert b.file_sha256(path/"done.json")==entry["receipt"]
        done=verified(path/"done.json","done",base)
        assert done["features"]==ref["features"] and entry["class_order"]==digest(ref["classes"])
        assert entry["configuration"]==digest([C,v]) and entry["partition"]==digest(ref["roles"])
        assert done["receipts"]==entry["groups"] and len(entry["groups"])==3
        for i,sha in enumerate(entry["groups"]):
            p=path/f"g{i}.json"
            assert b.file_sha256(p)==sha
            s=verified(p,f"g{i}",base)
            contract=s["contract"]
            a=ref["swarms"][i]
            assert s["seed"]==b.group_seed(root,i)==a["seed"]
            assert s["initial_sha"]==a["initial_sha"]
            lo,hi=C["bounds"][v]
            assert contract["settings"]==dict(C["pso"],method_variant=C["method_variant"],
                velocity_lower_bound=lo,velocity_upper_bound=hi,vmax=None)
            for field in ("partial","classes","features","selection_stream","random_control_stream",
                          "initialization_seed","pso_seed","alpha"):
                assert contract[field]==a["contract"][field]
            if v=="V00":
                for field in ("best_fitness","resets","redraws","winner","evaluations"):
                    assert s[field]==a[field]
            assert s["iterations"]==5 and s["evaluations"]==300
    # Divert all exporter writes to temporary storage. Source receipts stay read-only.
    with TemporaryDirectory() as temp, patch.object(exporter,"R",Path(temp)):
        exporter.export()
        files=list(Path(temp).iterdir())
        assert len(files)==8
        for file in files:
            assert file.read_text("utf8")== (R/file.name).read_text("utf8"),file.name
    print("Verified 84 cases, 252 private swarm receipts, 8 derived files (newline-normalized)")


if __name__=="__main__":
    verify()
