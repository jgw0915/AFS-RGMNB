"""Paired one-step sensitivity on independent synthetic probability blocks."""
import csv
from pathlib import Path

import numpy as np

from audit_pso_boundaries import random_position, wilson


def target_bound(classes, m, probability):
    return -8 * np.log1p(-probability) / (classes * (classes - 1 + m * (m - 1)))


def simulate(classes, m, bound, mode, n=800, seed=20261201):
    rng = np.random.default_rng(seed)
    resets = redraws = violations = 0
    movement = 0.
    dimension = classes * (1 + m)
    for start in range(0, n, 16):
        size = min(16, n - start)
        z = random_position(rng, size, classes, m)
        personal = random_position(rng, size, classes, m)
        social = random_position(rng, size, classes, m)
        r = rng.random((size, 2))
        kick = rng.uniform(-bound, bound, z.shape)
        repair = rng.uniform(-bound, bound, z.shape)
        velocity = kick.copy()
        if mode != "fresh":
            velocity *= .9
            velocity += 1.4 * r[:, 0, None] * (social - z)
            if mode == "two_targets":
                velocity += 1.4 * r[:, 1, None] * (personal - z)
        mask = abs(velocity) > bound
        redraws += int(mask.sum())
        trial = z + np.where(mask, repair, velocity)
        invalid = (trial <= 0) | (trial >= 1)
        accepted = ~invalid.any(axis=1)
        violations += int(invalid.sum())
        resets += int((~accepted).sum())
        valid = trial[accepted]
        prior = valid[:, :classes]
        prior /= prior.sum(axis=1, keepdims=True)
        conditional = valid[:, classes:].reshape(len(valid), classes, m)
        conditional /= conditional.sum(axis=2, keepdims=True)
        movement += float(abs(valid - z[accepted]).sum())
    low, high = wilson(resets, n)
    lam = bound * classes * (classes - 1 + m * (m - 1)) / 8
    return dict(classes=classes, features=m, dimension=dimension, vmax=bound, mode=mode,
                seed=seed, trials=n, resets=resets, reset_rate=resets/n,
                wilson_low=low, wilson_high=high, violations_per_trial=violations/n,
                redraw_rate=redraws/(n*dimension), accepted=n-resets,
                mean_accepted_coordinate_L1=movement/((n-resets)*dimension) if n>resets else None,
                fresh_poisson=-np.expm1(-lam) if mode=="fresh" else None)


if __name__ == "__main__":
    path = Path("reports/pso-effectiveness-phase-a/boundary_simulation_results.csv")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as out:
        writer = None
        for M in (20, 169):
            bounds = [(10.**i, "") for i in range(-8, -1)]
            bounds += [(target_bound(M, 128, p), p) for p in (.01, .05, .1, .25, .5)]
            for a, target in bounds:
                for mode in ("fresh", "social", "two_targets"):
                    row = dict(target=target, **simulate(M, 128, a, mode))
                    if writer is None:
                        writer = csv.DictWriter(out, fieldnames=list(row))
                        writer.writeheader()
                    writer.writerow(row)
                    out.flush()
