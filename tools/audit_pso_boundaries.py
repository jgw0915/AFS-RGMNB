"""Independent one-move simulations and read-only November 30 history counts.

Run from the repository root. No production optimizer, fitting or holdout selection.
"""
import argparse
import json
from math import expm1, sqrt
from pathlib import Path

import numpy as np


def random_position(rng, n, classes, features):
    prior = 1 - rng.random((n, classes))
    rows = 1 - rng.random((n, classes, features))
    # The continuous U(0,1) law is invariant under 1-U. Exclude machine 1.
    for block in (prior, rows):
        while (block == 1).any():
            mask = block == 1
            block[mask] = 1 - rng.random(mask.sum())
        block /= block.sum(axis=-1, keepdims=True)
    return np.column_stack([prior, rows.reshape(n, -1)])


def wilson(hits, n):
    z = 1.96
    p = hits / n
    center = (p + z*z/(2*n)) / (1 + z*z/n)
    half = z * sqrt(p*(1-p)/n + z*z/(4*n*n)) / (1 + z*z/n)
    return center - half, center + half


def simulate(classes, features, bound, mode, trials, seed):
    rng = np.random.default_rng(seed)
    dimension = classes * (1 + features)
    hits = redraws = bad_coords = 0
    conditional_sum = 0.
    for start in range(0, trials, 24):
        n = min(24, trials-start)
        z = random_position(rng, n, classes, features)
        if mode == "flat":
            z[:, :classes] = 1/classes
            z[:, classes:] = 1/features
        v = rng.uniform(-bound, bound, z.shape)
        if mode == "uniform kick":
            # Independent bounded steps throughout, irrespective of history.
            step = v
        else:
            step = .9*v
            if mode in {"social", "both", "flat"}:
                target = random_position(rng, n, classes, features)
                step += 1.4*rng.random((n, 1))*(target-z)
            if mode == "both":
                personal = random_position(rng, n, classes, features)
                step += 1.4*rng.random((n, 1))*(personal-z)
            mask = np.abs(step) > bound
            redraws += int(mask.sum())
            if mode != "inertia":
                # Condition on the scalar rhos and candidate speeds, integrate
                # out independent coordinate repairs before observing their draws.
                certain = (((z+step <= 0) | (z+step >= 1)) & ~mask).any(axis=1)
                tails = (np.maximum(0, bound-z) + np.maximum(0, bound-(1-z))) / (2*bound)
                failure = -np.expm1(np.where(mask, np.log1p(-tails), 0.).sum(axis=1))
                conditional_sum += float(np.where(certain, 1., failure).sum())
            step[mask] = rng.uniform(-bound, bound, int(mask.sum()))
        outside = (z + step <= 0) | (z + step >= 1)
        hits += int(outside.any(axis=1).sum())
        bad_coords += int(outside.sum())
        if mode in {"uniform kick", "inertia"}:
            width = bound * (.9 if mode == "inertia" else 1)
            tail = (np.maximum(0, width-z) + np.maximum(0, width-(1-z))) / (2*width)
            conditional_sum += float((-np.expm1(np.log1p(-tail).sum(axis=1))).sum())
    low, high = wilson(hits, trials)
    width = bound * (.9 if mode == "inertia" else 1)
    approx = -expm1(-width*(classes*(classes-1) + classes*features*(features-1))/8)
    conditional = f"{100*conditional_sum/trials:.2f}"
    poisson = f"{100*approx:.2f}" if mode in {"uniform kick", "inertia"} else "n/a"
    return (f"{classes:3d} {features:3d} {bound:g} {mode:12} {hits:4d}/{trials} "
            f"{100*hits/trials:6.2f} [{100*low:.2f},{100*high:.2f}] "
            f"{100*redraws/(trials*dimension):6.2f} {bad_coords/trials:.4f} "
            f"{conditional} {poisson}")


def archived(root):
    for name, paths in [("20News", ["20news-controls"]), ("LSU", ["lsu-fold0", "lsu-fold1to4"])]:
        records = [json.loads(p.read_text(encoding="utf-8")) for subdir in paths
                   for p in sorted((root / subdir).glob("fold_*/metrics.json"))]
        if sorted(r["fold"] for r in records) != list(range(5)):
            raise ValueError(f"Expected exactly five {name} folds")
        totals = np.zeros((5, 4), dtype=np.int64)
        gains = []
        for record in records:
            for model, features in zip(record["pso"], record["final_source_feature_ids"], strict=True):
                initial, *steps = model["history"]
                assert len(steps) == 5 and len(features) == 128
                gains.append(steps[-1]["best_fitness"] - initial["best_fitness"])
                for i, step in enumerate(steps):
                    n = len(step["fitness_scores"])
                    totals[i] += [step["particle_reset_count"], n, step["velocity_redraw_count"],
                                  n*len(record["classes"])*(1+len(features))]
                    assert step["fitness_evaluation_count"] == (i+2)*n
        print(name, "per generation [resets, moves, redraws, coordinates]")
        print(totals.tolist(), "totals", totals.sum(axis=0).tolist())
        print("swarms with positive best-score gain", np.count_nonzero(gains),
              "of", len(gains), "mean gain (pp)", 100*np.mean(gains))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, help="Optional ignored outputs/2026-11-30 directory")
    args = parser.parse_args()
    if args.archive:
        archived(args.archive)
    print("M m vmax mechanism hits/n reset% Wilson95% redraw% violations/trial conditional% Poisson-kick%")
    cases = [(20,128,1e-5,"uniform kick"), (169,128,1e-5,"uniform kick"),
             (60,42,1e-5,"uniform kick"), (20,64,1e-5,"uniform kick"),
             (20,128,5e-6,"uniform kick"), (20,128,2e-5,"uniform kick"),
             (20,128,1e-5,"inertia"), (20,128,1e-5,"social"),
             (169,128,1e-5,"social"), (20,128,1e-5,"both"), (20,128,1e-5,"flat"),
             (20,128,1e-4,"social"), (20,64,1e-5,"social")]
    for index, case in enumerate(cases):
        print(simulate(*case, trials=3000, seed=20261130+index))
