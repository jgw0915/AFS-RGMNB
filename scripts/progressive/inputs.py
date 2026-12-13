"""Read only the two training-side packages, including all historical role checks."""
from hashlib import sha256
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix
from afs_rgmnb.experiments.diagnostics import SearchData
from afs_rgmnb.experiments.datasets import file_sha256
from afs_rgmnb.experiments.checkpoints import fingerprint
from .design import PINS, require


def digest(a):
    return sha256(np.ascontiguousarray(a)).hexdigest()


def load(cfg,name,unit):
    path=Path(cfg["inputs"][name])
    meta=PINS[name]
    require(path.is_file() and path.stat().st_size==meta["size"] and file_sha256(path)==meta["sha256"],
            "Missing or mismatched training pack for "+name)
    with np.load(path,allow_pickle=False) as pack:
        a={k:pack[k] for k in pack.files}
    require({k:digest(v) for k,v in a.items()}==meta["array_hashes"],"Changed input arrays")
    X=csr_matrix((a["data"],a["indices"],a["indptr"]),shape=tuple(a["shape"]))
    y,groups=a["labels"],a["groups"]
    roles=[a[f"u{unit}_{j}"] for j in range(3)]
    require(np.array_equal(np.sort(np.concatenate(roles)),np.arange(len(y))),"Overlapping or missing samples")
    seen=set()
    for r in roles:
        current=set(groups[r])
        require(not seen.intersection(current) and len(np.unique(y[r]))==meta["classes"],"Isolation or coverage")
        seen.update(current)
    cols=np.unique(X[roles[0]].indices)
    info=dict(rows=list(map(len,roles)),columns=digest(cols),vocabulary=len(cols),
              hashes=[digest(a["rows"][r]) for r in roles])
    pin=meta["units"][str(unit)]
    require(info==pin["roles"] and fingerprint(info)==pin["partition"],"Different partition")
    fit,search,val=[X[r][:,cols].tocsr() for r in roles]
    return SearchData(fit,y[roles[0]],search,y[roles[1]]),val,y[roles[2]],cols
