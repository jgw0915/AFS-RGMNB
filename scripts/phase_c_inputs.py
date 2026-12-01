"""Export and verify private fit/search allowlists without opening held-out arrays."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

import json
import numpy as np

from afs_rgmnb.data.splitting import group_count_vectors, merge_identity_groups
from afs_rgmnb.experiments.datasets import file_sha256, load_dataset
from afs_rgmnb.experiments.scalable import canonical

PATH = Path("outputs/phase-c-training-pools")
MANIFEST = ROOT/"configs/experiments/phase_c_training_pools.json"
STEM = {"20news":"20news","lsu":"ncbi_lsu_family"}


def config_for(dataset):
    path = ROOT/f"configs/experiments/{STEM[dataset]}_20261130_v1.json"
    return json.loads(path.read_bytes())


def archive_path(dataset, fold):
    return ROOT/f"outputs/reproduction-20261130-corrected-a860eb6/{dataset}/fold_{fold:02}/fold.npz"


def export():
    """Create a manifest proposal and private row files from the local archive."""
    (ROOT/PATH).mkdir(parents=True,exist_ok=True)
    datasets = {}
    for dataset in STEM:
        units = {}
        for fold in (1,2):
            archive = archive_path(dataset,fold)
            with np.load(archive,allow_pickle=False) as saved:
                payload = {role:saved[role].tolist() for role in ("fit","search")}
            path = PATH/f"{dataset}_fold_{fold:02}.json"
            (ROOT/path).write_bytes(canonical(payload))
            for seed in (101+fold,201+fold):
                units[str(seed)] = dict(fold=fold, split_seed=seed, path=path.as_posix(),
                                        sha256=file_sha256(ROOT/path), archive_sha256=file_sha256(archive))
        datasets[dataset] = units
    print(json.dumps(datasets,indent=2))


def expected_inputs(dataset, data_root, units):
    cfg = config_for(dataset)
    paths = {"source":(cfg["source_path"], cfg.get("source_fingerprint_sha256")
                       or cfg["fingerprints"]["source"])}
    for key in ("metadata","population"):
        if key+"_path" in cfg:
            paths[key] = (cfg[key+"_path"],cfg["fingerprints"][key])
    for unit, pool in units.items():
        paths[f"pool_{unit}"] = (pool["path"],pool["sha256"])
    for key,(path,expected) in paths.items():
        if file_sha256(data_root/path) != expected:
            raise ValueError(f"Input fingerprint mismatch: {dataset} {key}")
    return {key:expected for key,(_,expected) in paths.items()}


def verified_rows(pool, root, n):
    path = root/pool["path"]
    if file_sha256(path) != pool["sha256"]:
        raise ValueError("Training pool SHA-256 mismatch")
    record = json.loads(path.read_bytes())
    if set(record) != {"fit","search"}:
        raise ValueError("Expected only fit and search rows")
    fit, search = (np.asarray(record[role]) for role in ("fit","search"))
    if any(values.ndim != 1 or values.dtype.kind not in "iu" or not len(values)
           for values in (fit,search)):
        raise ValueError("Expected nonempty integer training row arrays")
    rows = np.concatenate((fit,search))
    if rows.min()<0 or rows.max()>=n or len(np.unique(rows))!=len(rows):
        raise ValueError("Training pool contains duplicate or out-of-range rows")
    return rows


def load_pool(name, settings, pool, data_root):
    dataset = load_dataset(settings,data_root/settings["source_path"],root=data_root)
    rows = verified_rows(pool,data_root,len(dataset.y))
    matrix, labels = dataset.X[rows],dataset.y[rows]
    groups = group_count_vectors(matrix)
    if dataset.identity_groups is not None:
        groups = merge_identity_groups(groups,np.asarray(dataset.identity_groups)[rows])
    return matrix,labels,groups,rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("export","verify"))
    parser.add_argument("--data-root",type=Path,default=ROOT)
    args = parser.parse_args()
    if args.action == "export":
        export()
    else:
        for name, units in json.loads(MANIFEST.read_bytes()).items():
            print(name, expected_inputs(name,args.data_root,units))


if __name__ == "__main__":
    main()
