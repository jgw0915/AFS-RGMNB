"""Training-only presence ranking and occurrence-count bootstrap MNB."""
import numpy as np
from scipy.sparse import csr_matrix


def counts(X):
    X = csr_matrix(X, dtype=np.float64, copy=True)
    X.sum_duplicates()
    X.eliminate_zeros()
    if not np.all(np.isfinite(X.data) & (X.data >= 0) & (X.data == np.floor(X.data))):
        raise ValueError("Expected nonnegative integer counts")
    return X


def chi_scores(X, labels):
    presence = counts(X)
    presence.data.fill(1)
    y = np.asarray(labels)
    N = len(y)
    if N != X.shape[0] or N == 0 or y.ndim != 1:
        raise ValueError("Invalid training labels")
    t = np.asarray(presence.sum(axis=0)).ravel()
    result = np.zeros_like(t)
    for c in np.unique(y):
        mask = y == c
        n = float(mask.sum())
        a = np.asarray(presence[mask].sum(axis=0)).ravel()
        den = n*(N-n)*t*(N-t)
        result += n/N * np.divide(N*(N*a-n*t)**2, den, out=np.zeros_like(t), where=den>0)
    return result


def rank(X, y, m):
    if type(m) is not int or not 1 <= m <= X.shape[1]:
        raise ValueError("Invalid feature budget")
    return np.argsort(-chi_scores(X,y), kind="stable")[:m]


def bootstrap(n, seed, member):
    return np.random.default_rng(np.random.SeedSequence([seed,701,member])).integers(
        0,n,n,dtype=np.int64)


def fit(X, encoded, classes, rows=None):
    """Build a single model using bootstrap multiplicities, without duplicating X."""
    n,k = X.shape
    y = np.asarray(encoded)
    if y.shape!=(n,) or y.dtype.kind not in "iu" or not np.array_equal(np.unique(y),np.arange(classes)):
        raise ValueError("Incomplete training pool or wrong class order")
    if rows is None:
        w = np.ones(n)
    else:
        rows = np.asarray(rows)
        if rows.shape!=(n,) or rows.dtype.kind not in "iu" or rows.min()<0 or rows.max()>=n:
            raise ValueError("Invalid bootstrap")
        w = np.bincount(rows,minlength=n).astype(float)
    indicators = csr_matrix((w,(y,np.arange(n))),shape=(classes,n))
    b = np.bincount(y,weights=w,minlength=classes)
    prior = b/n if rows is None else (b+1)/(n+classes)
    theta = (indicators @ X).toarray().astype(float,copy=False)
    theta += 1.
    theta /= theta.sum(axis=1,keepdims=True)
    return prior,theta


def log_model(parameters):
    prior,theta = parameters
    return np.log(prior),np.log(theta,out=theta)


def predict(model, X):
    prior,theta = model
    return np.argmax(X @ theta.T + prior,axis=1)


def vote(predictions, classes):
    p = np.asarray(predictions)
    if p.ndim!=2 or not p.size or p.min()<0 or p.max()>=classes:
        raise ValueError("Invalid ensemble")
    scores = np.zeros((p.shape[1],classes),dtype=np.int32)
    for pred in p:
        scores[np.arange(p.shape[1]),pred] += 1
    return scores.argmax(1), int(((scores==scores.max(1,keepdims=True)).sum(1)>1).sum())
