"""Chapter 3 equations (3.1)-(3.3): count-event JMH, fitted on Dfit only.

Input counts and class aggregates remain sparse. Dense class-by-feature work
is limited to a column block. Bernoulli here splits one count
event into feature j versus the other features, not sample-level presence.
"""
from __future__ import annotations

import numpy as np
from scipy import sparse
from scipy.special import rel_entr


def _kl_component(p, q, delta):
    """Evaluate p log(p/q) - (p-q) with its quadratic limit at equality."""
    near = np.abs(delta) <= 0.01 * q
    result = np.empty_like(p)
    u = delta[near] / q[near]
    # (1+u) log(1+u) - u, through degree eight.
    series = 1/2 + u*(-1/6 + u*(1/12 + u*(-1/20 + u*(1/30 + u*(-1/42 + u/56)))))
    result[near] = (q[near] * u) * u * series
    result[~near] = rel_entr(p[~near], q[~near]) - delta[~near]
    return result


def jmh_scores(X_fit, y_fit, *, alpha: float) -> np.ndarray:
    """Sum unweighted class KLs against empirical-prior-weighted complements.

    Natural logarithms, float64. Reject undefined or unrepresentable regimes
    rather than silently clipping probabilities or substituting an entropy score.
    This API accepts only fit data; no search/test input participates in scoring.
    """
    if not np.isfinite(alpha) or alpha <= 0:
        raise ValueError("alpha must be finite and positive")
    X = sparse.csr_matrix(X_fit)
    if X.shape[0] == 0 or X.shape[1] < 2:
        raise ValueError("JMH requires nonempty fit data with at least two features")
    if not np.isrealobj(X.data):
        raise ValueError("X_fit counts must be real")
    if (not np.all(np.isfinite(X.data)) or np.any(X.data < 0)
            or np.any(X.data != np.floor(X.data))):
        raise ValueError("X_fit must contain finite nonnegative integer counts")
    y = np.asarray(y_fit)
    if y.ndim != 1 or len(y) != X.shape[0]:
        raise ValueError("y_fit must be one-dimensional and aligned with X_fit")
    if any(label is None for label in y):
        raise ValueError("Missing class labels are not allowed")
    if np.issubdtype(y.dtype, np.number) and not np.all(np.isfinite(y)):
        raise ValueError("Class labels must be finite")
    classes, encoded, sizes = np.unique(y, return_inverse=True, return_counts=True)
    if len(classes) < 2:
        raise ValueError("JMH requires at least two represented classes")
    n, d = X.shape
    assignment = sparse.csr_matrix((np.ones(n), (encoded, np.arange(n))),
                                    shape=(len(classes), n))
    counts = (assignment @ X.astype(np.float64)).tocsc()
    denominators = np.asarray(counts.sum(axis=1)).ravel() + d * alpha
    scores = np.empty(d, dtype=np.float64)
    block_size = max(1, 262_144 // len(classes))
    for start in range(0, d, block_size):
        stop = min(start + block_size, d)
        prob = counts[:, start:stop].toarray()
        prob += alpha
        prob /= denominators[:, None]
        if not np.all(np.isfinite(prob)) or np.any((prob <= 0) | (prob >= 1)):
            raise ValueError("Smoothed probabilities cannot be represented safely in float64 (0,1)")
        # Sum both outcomes directly so the smaller one survives near either endpoint.
        events = np.stack((prob, 1 - prob), axis=1)
        weighted = events * sizes[:, None, None]
        suffix = np.zeros((len(classes) + 1, 2, stop - start))
        np.cumsum(weighted[::-1], axis=0, out=suffix[-2::-1])
        prefix = np.zeros_like(events[0])
        block_scores = scores[start:stop]
        block_scores.fill(0)
        for i, (p, p_other) in enumerate(events):
            q, q_other = (prefix + suffix[i + 1]) / (n - sizes[i])
            prefix += weighted[i]
            if np.any((q <= 0) | (q_other <= 0)):
                raise ValueError("Complement outcome probabilities are not representably positive")
            # Derive the signed difference from the smaller outcome and use its
            # negation for the other. The linear terms cancel algebraically.
            delta = np.where(q <= q_other, p - q, q_other - p_other)
            block_scores += _kl_component(p, q, delta)
            block_scores += _kl_component(p_other, q_other, -delta)
        if not np.all(np.isfinite(block_scores)) or np.any(block_scores < 0):
            raise ValueError("Nonfinite or negative JMH divergence")
        block_scores[np.all(prob == prob[0], axis=0)] = 0
    return scores
