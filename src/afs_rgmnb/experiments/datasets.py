"""Verified inputs for the revised flat multiclass experiment."""
from dataclasses import dataclass
import csv
import hashlib
from pathlib import Path

import numpy as np
from scipy import sparse

from ..data.readers import fasta_iter
from ..data.senior_archive import read_document_counts
from ..data.taxonomy import load_ranked_metadata
from ..features.dna_kmer import sparse_dna_matrix


@dataclass(frozen=True)
class ExperimentDataset:
    X: sparse.csr_matrix
    y: np.ndarray
    sample_ids: list[str]
    feature_ids: np.ndarray
    fingerprints: dict[str, str]
    identity_groups: list[str] | None = None


def file_sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def join_fasta(path, taxonomy):
    seen = set()
    for header, sequence in fasta_iter(path):
        fields = header.split(maxsplit=1)
        accession = fields[0] if fields else ""
        if accession in seen or accession not in taxonomy or not sequence:
            raise ValueError(f"Duplicate, unmatched or empty FASTA record: {accession!r}")
        seen.add(accession)
        yield taxonomy[accession], sequence
    if seen != set(taxonomy):
        raise ValueError("Ranked metadata contains accessions absent from FASTA")


def _aligned_matrix_metadata(path):
    with Path(path).open(encoding="utf-8", newline="") as source:
        reader = csv.DictReader(source, delimiter="\t")
        if not {"sample_id", "label"}.issubset(reader.fieldnames or []):
            raise ValueError("Sparse metadata needs row-ordered sample_id and label columns")
        rows = list(reader)
    if not rows or any(not row["sample_id"] or not row["label"] for row in rows):
        raise ValueError("Sparse metadata sample IDs and labels must be nonempty")
    groups = [row.get("group_id", "") for row in rows] if "group_id" in reader.fieldnames else None
    return [row["sample_id"] for row in rows], np.asarray([row["label"] for row in rows]), groups


def _bounded_counts(sequences, batch_rows):
    """All rows in source order, with temporary Python lists limited to one batch."""
    if batch_rows is None:
        return sparse_dna_matrix(sequences, 8, None)
    if not isinstance(batch_rows, int) or batch_rows < 1:
        raise ValueError("batch_rows must be positive")
    blocks = [sparse_dna_matrix(sequences[i:i+batch_rows], 8, None)
              for i in range(0, len(sequences), batch_rows)]
    return sparse.vstack(blocks, format="csr")


def load_dataset(settings, source, *, root, batch_rows=None):
    fingerprints = {}

    def verify(key, path):
        actual = file_sha256(path)
        expected = settings.get("fingerprints", {}).get(key)
        if key == "source":
            expected = expected or settings.get("source_fingerprint_sha256")
        if not expected or actual != expected:
            raise ValueError(f"{key} fingerprint missing or mismatched: {path}")
        fingerprints[key] = actual
        return path

    source = Path(source)
    format_name = settings.get("source_format", "preserved_document")
    if format_name not in {"preserved_document", "ranked_fasta", "sparse_counts"}:
        raise ValueError(f"Unknown source format: {format_name!r}")
    if format_name == "preserved_document":
        counts = read_document_counts(source, n_features=settings["declared_features"])
        if counts.source_fingerprint != settings["source_fingerprint_sha256"]:
            raise ValueError("Preserved count source fingerprint mismatch")
        return ExperimentDataset(counts.X, counts.y, counts.identifiers,
                                 np.arange(1, counts.X.shape[1] + 1), {"source": counts.source_fingerprint})

    verify("source", source)
    metadata = verify("metadata", root / settings["metadata_path"])
    if format_name == "sparse_counts":
        ids, labels, groups = _aligned_matrix_metadata(metadata)
        X = sparse.load_npz(source)
        feature_path = verify("features", root / settings["feature_ids_path"])
        features = np.load(feature_path, allow_pickle=False)
        if X.shape != (len(ids), len(features)) or features.ndim != 1:
            raise ValueError("Sparse counts, metadata and feature axis do not align")
        return ExperimentDataset(X, labels, ids, features, fingerprints, groups)
    taxonomy = load_ranked_metadata(metadata)
    population = None
    if "population_path" in settings:
        path = verify("population", root / settings["population_path"])
        ids = path.read_text(encoding="utf-8").splitlines()
        population = set(ids)
        if len(ids) != len(population) or not population.issubset({r.sample_id for r in taxonomy.values()}):
            raise ValueError("Population IDs must be unique and present in the metadata")
    selected = [(record, sequence) for record, sequence in join_fasta(source, taxonomy)
                if population is None or record.sample_id in population]
    rank = settings["taxonomy_rank"]
    labels = [record.label(rank) for record, _ in selected]
    groups = [record.group_id for record, _ in selected]
    if not labels or any(label is None for label in labels) or not all(groups):
        raise ValueError("Every eligible sequence needs a resolved target and an audited identity group")
    X = _bounded_counts([sequence for _, sequence in selected], batch_rows)
    return ExperimentDataset(X, np.asarray(labels), [r.sample_id for r, _ in selected],
                             np.arange(4**8), fingerprints, groups)
