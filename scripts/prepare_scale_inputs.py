"""Local-only publisher of two private training packs, never outer test data."""
import argparse
import json
from pathlib import Path
import sys
from hashlib import sha256

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts import phase_a_pso as a
from scripts import run_phase_b as b
import numpy as np


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--destination",type=Path,required=True)
    folder=p.parse_args().destination
    folder.mkdir(parents=True,exist_ok=True)
    manifest=json.loads((ROOT/"reports/partial-random-mnb-velocity-study/experiment_manifest.json").read_bytes())
    result={}
    for name in ("20news","lsu"):
        records={int(x["unit"]):x for x in manifest["cases"] if x["dataset"]==name}
        cfg,_=b.settings_for(name,None,{})
        b.verify_inputs(name,cfg,"training",records[101]["sources"])
        X,y,groups,rows,_,_=a.load_training(name,batch_rows=128)
        X=X.tocsr()
        labels=np.asarray(y)
        if labels.dtype.kind=="O":
            labels=labels.astype(str)
        arrays=dict(data=X.data,indices=X.indices,indptr=X.indptr,shape=X.shape,
                    labels=labels,groups=np.unique(groups,return_inverse=True)[1],rows=rows)
        units={}
        for unit,record in records.items():
            roles=a._coverage_partitions(y,groups,[.6,.2,.2],unit)
            a.check_roles(roles,groups,y)
            cols=np.unique(X[roles[0]].indices)
            info=dict(rows=list(map(len,roles)),hashes=[a.digest(rows[r]) for r in roles],
                      columns=a.digest(cols),vocabulary=len(cols))
            if info!=record["roles"]:
                raise ValueError("Historical partition drift")
            units[unit]=dict(roles=info,partition=record["partition"])
            for i,idx in enumerate(roles):
                arrays[f"u{unit}_{i}"]=idx
        path=folder/(name+".npz")
        with path.open("xb") as stream:
            np.savez_compressed(stream,**arrays)
        result[name]=dict(sha256=b.file_sha256(path),size=path.stat().st_size,units=units,
                          sources=records[101]["sources"],classes=a.FILES[name][1],
                          array_hashes={k:sha256(np.ascontiguousarray(v)).hexdigest() for k,v in arrays.items()})
        print(name,X.shape,X.nnz,labels.dtype,path.stat().st_size,flush=True)
    with (folder/"pins.json").open("x",encoding="utf8") as f:
        json.dump(result,f,indent=2,sort_keys=True)
        f.write("\n")


if __name__=="__main__":
    main()
