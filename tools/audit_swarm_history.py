"""Reconstruct boundary events from saved seeds and Dsearch scores. Read only."""
import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np


def replay(folder, group, config):
    record = json.loads((folder / "metrics.json").read_text(encoding="utf-8"))
    swarm = record["pso"][group]
    rng = np.random.default_rng(swarm["seed"])
    M = len(record["classes"])
    m = len(record["final_source_feature_ids"][group])
    D = M*(1+m)
    N = config["n_particles"]
    a = config["vmax"]

    def normalize(z):
        z[:M] /= z[:M].sum()
        rows = z[M:].reshape(M, m)
        rows /= rows.sum(axis=1)[:, None]
        return z

    def fresh():
        u = rng.random(D)
        # Under the archived RNG contract each block is drawn before the next.
        # No exact zero was encountered along the validated histories.
        if np.any(u == 0):
            raise ValueError("An exact zero requires separate block-wise stream replay")
        return normalize(u), rng.uniform(-a, a, D)

    z, v = (np.stack(parts) for parts in zip(*(fresh() for _ in range(N))))
    initial, *steps = swarm["history"]
    scores = np.array(initial["fitness_scores"])
    best_fresh = scores.max()
    pb = z.copy()
    origin = np.full(N, "initial", dtype="<U8")
    counter = Counter()
    for step in steps:
        leader = np.argmax(scores)
        rho = rng.random((N, 2))
        v = .9*v + (config["c1"]*rho[:, :1])*(pb-z) + (config["c2"]*rho[:, 1:])*(pb[leader]-z)
        invalid = abs(v) > a
        assert int(invalid.sum()) == step["velocity_redraw_count"]
        reset = np.zeros(N, dtype=bool)
        for i, mask in enumerate(invalid):
            v[i, mask] = rng.uniform(-a, a, mask.sum())
            trial = z[i]+v[i]
            reset[i] = np.any((trial <= 0) | (trial >= 1))
            if reset[i]:
                z[i], v[i] = fresh()
            else:
                z[i] = normalize(trial)
        assert int(reset.sum()) == step["particle_reset_count"]
        current = np.array(step["fitness_scores"])
        improved = current > scores
        previous_leader_score = scores.max()
        if np.any(reset):
            best_fresh = max(best_fresh, current[reset].max())
        pb[improved] = z[improved]
        origin[improved & reset] = "reset"
        origin[improved & ~reset] = "accepted"
        counter["pbest via reset"] += int((improved & reset).sum())
        counter["pbest via accepted"] += int((improved & ~reset).sum())
        scores = np.maximum(scores, current)
        np.testing.assert_array_equal(scores, step["personal_best_scores"])
        leader = int(np.argmax(scores))
        assert leader == step["best_particle_index"] and scores[leader] == step["best_fitness"]
        if scores[leader] > previous_leader_score:
            counter["leader gain via " + origin[leader]] += 1
    winner = int(np.argmax(scores))
    with np.load(folder / "ensemble.npz", allow_pickle=False) as saved:
        expected = np.r_[saved["priors"][group], saved["conditionals"][group].ravel()]
        np.testing.assert_array_equal(pb[winner], expected)
    counter["final from " + origin[winner]] += 1
    counter["best strictly above all fresh"] += int(scores[winner] > best_fresh)
    return counter


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    for name, paths in [("20News", ["20news-controls"]), ("LSU", ["lsu-fold0", "lsu-fold1to4"])]:
        total = Counter()
        folds = []
        for path in paths:
            root = args.archive / path
            run = json.loads((root / "run.json").read_text(encoding="utf-8"))
            for folder in sorted(root.glob("fold_*")):
                folds.append(folder.name)
                for group in range(run["adaptive"]["n_groups"]):
                    total.update(replay(folder, group, run["pso_config"]))
        assert sorted(folds) == [f"fold_{i:02}" for i in range(5)]
        print(name, dict(sorted(total.items())))
