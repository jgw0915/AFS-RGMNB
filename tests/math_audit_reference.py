"""Small independent oracles. No AFS-RGMNB, SciPy or fitted-model imports."""
from decimal import Decimal, localcontext
from fractions import Fraction
from math import fsum, prod

import numpy as np


def token_laws(rows, labels, columns, alpha):
    """Rational event counts, empirical priors and row-restricted smoothing."""
    classes = sorted(set(labels))
    priors, laws = [], []
    for c in classes:
        members = [row for row, label in zip(rows, labels) if label == c]
        priors.append(Fraction(len(members), len(rows)))
        counts = [sum(row[j] for row in members) + Fraction(str(alpha)) for j in columns]
        laws.append([n/sum(counts) for n in counts])
    return priors, laws


def reference_jmh(rows, labels, alpha):
    priors, laws = token_laws(rows, labels, range(len(rows[0])), alpha)
    def decimal(x):
        return Decimal(x.numerator) / Decimal(x.denominator)

    mixtures, scores = [], []
    with localcontext() as context:
        context.prec = 70
        for column in zip(*laws):
            other = []
            score = Decimal(0)
            for c, focal in enumerate(column):
                mixture = sum(weight*p for i, (weight, p) in enumerate(zip(priors, column))
                              if i != c) / (1-priors[c])
                other.append(mixture)
                for p, q in ((focal, mixture), (1-focal, 1-mixture)):
                    score += decimal(p)*decimal(p/q).ln()
            mixtures.append(other)
            scores.append(float(score))
    return mixtures, scores


def posterior_weights(priors, rows, counts):
    return [p * prod(q**n for q, n in zip(row, counts)) for p, row in zip(priors, rows)]


def scalar_swarm(counts, labels, M, m, n, steps, c1, c2, bound, seed):
    """Independent small swarm driven by the same PCG64 variates.

    Each position is a Python list normalized block by block. Fitness compares likelihood products.
    All generation inputs remain snapshots until the next population is complete.
    """
    rng = np.random.default_rng(seed)
    widths = [M] + [m]*M
    dimension = sum(widths)

    def normalize(values):
        result = []
        for width in widths:
            block, values = values[:width], values[width:]
            result.extend(x/fsum(block) for x in block)
        return result

    def fresh():
        values = []
        for width in widths:
            block = list(rng.random(width))
            for i in range(width):
                while block[i] == 0:
                    block[i] = rng.random()
            values.extend(block)
        return normalize(values), list(rng.uniform(-bound, bound, dimension))

    def evaluate(position):
        rows = [position[M+i*m:M+(i+1)*m] for i in range(M)]
        correct = 0
        for x, y in zip(counts, labels):
            likelihood = posterior_weights(position[:M], rows, x)
            correct += max(range(M), key=likelihood.__getitem__) == y
        return correct/len(labels)

    population = [fresh() for _ in range(n)]
    personal = [z for z, _ in population]
    best = [evaluate(z) for z in personal]
    history = [(best.copy(), best.copy(), 0, 0)]
    for _ in range(steps):
        if all(z == population[0][0] for z, v in population):
            break
        leader = personal[max(range(n), key=best.__getitem__)]
        coeffs = [(rng.random(), rng.random()) for _ in range(n)]
        next_population = []
        redraws = resets = 0
        for (z, v), pb, (r1, r2) in zip(population, personal, coeffs):
            speed = []
            for x, old, p, g in zip(z, v, pb, leader):
                value = .9*old + c1*r1*(p-x) + c2*r2*(g-x)
                if abs(value) > bound:
                    value = rng.uniform(-bound, bound)
                    redraws += 1
                speed.append(value)
            trial = [x+change for x, change in zip(z, speed)]
            if min(trial) <= 0 or max(trial) >= 1:
                next_population.append(fresh())
                resets += 1
            else:
                next_population.append((normalize(trial), speed))
        population = next_population
        scores = [evaluate(z) for z, _ in population]
        for i, score in enumerate(scores):
            if score > best[i]:
                personal[i], best[i] = population[i][0], score
        history.append((scores, best.copy(), redraws, resets))
    return population, personal, history
