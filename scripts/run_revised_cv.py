"""Evaluate the revised Chapter 3 workflow on fingerprinted count datasets."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from time import perf_counter

import numpy as np

from afs_rgmnb.experiments.datasets import load_dataset
from afs_rgmnb.experiments.runner import run_cv
from afs_rgmnb.methods.adaptive_search import AdaptiveConfig
from afs_rgmnb.methods.pso import PSOConfig
from afs_rgmnb.utils.io import ensure_output_outside_references


def main():
    repo = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    source_args = parser.add_mutually_exclusive_group()
    source_args.add_argument("--archive", type=Path, help="Legacy senior archive root")
    source_args.add_argument("--dataset-path", type=Path, help="Override the configured source path")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=repo / "configs/experiments/20news_revised_dev.json")
    folds_args = parser.add_mutually_exclusive_group()
    folds_args.add_argument("--all-folds", action="store_true", help="Evaluate every planned outer fold")
    folds_args.add_argument("--folds", type=int, nargs="+", help="Evaluate specified zero-based outer folds")
    parser.add_argument("--controls", action="store_true", help="Evaluate frozen MNB and random controls")
    args = parser.parse_args()
    archive = args.archive.resolve() if args.archive else None
    output = ensure_output_outside_references(args.output, repo_root=repo, archive_root=archive)
    if output.is_relative_to(repo) and not output.is_relative_to(repo / "outputs"):
        parser.error("Use outputs/ for local experiment artifacts")
    if output.is_relative_to(repo) and subprocess.run(
            ["git", "check-ignore", "-q", str(output / "run.json")], cwd=repo).returncode:
        parser.error("Experiment artifacts must be ignored")
    if output.exists() and any(output.iterdir()):
        parser.error("Choose an empty output directory for this run")
    start = perf_counter()
    raw = args.config.read_bytes()
    settings = json.loads(raw)
    canonical_config = json.dumps(settings, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    adaptive, pso = AdaptiveConfig(**settings["adaptive"]), PSOConfig(**settings["pso"])
    if archive is not None:
        if settings.get("source_format", "preserved_document") != "preserved_document":
            parser.error("--archive applies only to preserved document counts")
        paths = list(archive.glob("Program/*/text/20Newsgroup/20newsOutput.txt"))
        if len(paths) != 1:
            parser.error("Expected one preserved 20News count file. Use --dataset-path to select it explicitly.")
        source = paths[0]
    elif args.dataset_path:
        source = args.dataset_path.resolve()
    elif "source_path" in settings:
        source = repo / settings["source_path"]
    else:
        parser.error("Provide a configured source_path, --dataset-path, or --archive")
    try:
        dataset = load_dataset(settings, source, root=repo)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    load_seconds = perf_counter() - start
    minimum_samples = settings.get("minimum_samples", 0)
    if dataset.X.shape[0] < minimum_samples:
        parser.error(f"Expected at least {minimum_samples} samples, found {dataset.X.shape[0]}")
    cv = settings["cv"].copy()
    if args.all_folds:
        cv["folds"] = None
    if args.folds:
        cv["folds"] = args.folds
    controls = args.controls or settings.get("controls", False)
    random_control = controls and settings.get("equal_budget_random", True)
    result = run_cv(dataset.X, dataset.y, adaptive=adaptive, pso=pso, **cv,
                    sample_ids=dataset.sample_ids, source_feature_ids=dataset.feature_ids,
                    identity_groups=dataset.identity_groups, controls=controls, random_control=random_control,
                    output=output)
    result.update(dataset=settings["dataset"], source_fingerprint_sha256=dataset.fingerprints["source"],
                  fingerprints=dataset.fingerprints, taxonomy_rank=settings.get("taxonomy_rank"),
                  source_shape=list(dataset.X.shape), source_nonzero=dataset.X.nnz,
                  source_observed_features=int(len(np.unique(dataset.X.nonzero()[1]))),
                  config_sha256=hashlib.sha256(raw).hexdigest(), cv_settings=cv,
                  canonical_config_sha256=hashlib.sha256(canonical_config.encode("utf-8")).hexdigest(),
                  source_loading_seconds=load_seconds, total_runtime_seconds=perf_counter() - start)
    (output / "run.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    for fold in result["folds"]:
        print(f"Fold {fold['fold']}: {fold['test_correct']}/{fold['test_samples']} correct, "
              f"{fold['candidate_evaluations']} candidates, {fold['independent_searches']} PSO searches")


if __name__ == "__main__":
    main()
