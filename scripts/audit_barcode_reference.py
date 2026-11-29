"""Audit official UNITE ITS and MIDORI2 COI representative releases."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import re
import struct
import tarfile
from time import perf_counter

import numpy as np

from afs_rgmnb.data.readers import fasta_iter
from afs_rgmnb.data.splitting import _coverage_partitions, merge_identity_groups
from afs_rgmnb.data.taxonomy import STANDARD_RANKS, RankedTaxonomy, parse_ranked_lineage, resolved_name
from afs_rgmnb.experiments.datasets import file_sha256
from afs_rgmnb.features.dna_kmer import count_kmers
from afs_rgmnb.utils.reproducibility import peak_rss_bytes

from prepare_refseq_lsu import COMPLEMENT, repeated

UNITE_MEMBER = "sh_general_release_dynamic_20.11.2026.fasta"


def unite_records(path):
    for header, seq in fasta_iter(path):
        raw_name, accession, hypothesis, selection, lineage = header.split("|", maxsplit=4)
        if (not re.fullmatch(r"SH\d+\.\d+[A-Z]+", hypothesis)
                or selection not in {"refs", "reps", "refs_singleton"}):
            raise ValueError(f"Unexpected UNITE header: {header!r}")
        ranks = parse_ranked_lineage(lineage)
        raw_species = next((t[3:] for t in lineage.split(";") if t.startswith("s__")), "")
        environmental = re.search(r"uncultured|environmental|unidentified|metagenome|unknown",
                                  raw_name + " " + raw_species, re.IGNORECASE)
        if ranks["species"] and len(ranks["species"].replace("_", " ").split()) < 2:
            ranks["species"] = ""
        kind = ("environmental_or_unidentified" if environmental else
                "named_as_reported" if ranks["species"] else "species_unresolved")
        yield RankedTaxonomy(hypothesis, accession, "", ranks, {}, lineage,
                             "UNITE 10.2 fungi general FASTA DOI 10.15156/BIO/3671841"), seq, selection, kind


def midori_header(header):
    sample, sep, raw = header.partition("\t")
    if not sep or not re.fullmatch(r"[A-Z]+\d+\.\d+\.[<>]?\d+\.[<>]?\d+(?:,[<>]?\d+\.[<>]?\d+)*", sample):
        raise ValueError(f"Unexpected MIDORI2 RAW header: {header!r}")
    names, ids = dict.fromkeys(STANDARD_RANKS, ""), {}
    taxid = ""
    for token in raw.split(";"):
        tag, marker, taxid = token.rpartition("_")
        if not marker or not taxid.isdecimal():
            raise ValueError(f"Invalid MIDORI2 taxonomy token {token!r}")
        rank, marker, name = tag.partition("_")
        if marker:
            if rank in names:
                if rank in ids:
                    raise ValueError(f"Repeated ranked taxon: {header!r} {rank!r}")
                names[rank], ids[rank] = resolved_name(name), taxid
    return sample, taxid, names, ids, raw


def midori_records(path):
    for header, seq in fasta_iter(path):
        sample, taxid, names, ids, lineage = midori_header(header)
        accession = ".".join(sample.split(".")[:2])
        mapping_source = "MIDORI2 GB274 CO1 NUC LONGEST RAW official ranked lineage"
        yield RankedTaxonomy(sample, accession, taxid, names, ids, lineage, mapping_source), seq, "longest", (
            "named_as_reported" if names["species"] else "species_unresolved")


def main():
    started = perf_counter()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", choices=("unite", "midori"), required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    if args.dataset == "unite":
        fasta = args.output / UNITE_MEMBER
        with tarfile.open(args.input, "r:gz") as archive:
            member = archive.getmember(UNITE_MEMBER)
            if not member.isfile():
                raise ValueError("Expected regular FASTA member")
            import shutil

            with archive.extractfile(member) as source, fasta.open("wb") as destination:
                shutil.copyfileobj(source, destination)
        records = unite_records(fasta)
    else:
        fasta = args.input
        records = midori_records(fasta)
    dimensions = np.zeros(4**8, dtype=bool)
    lengths, accessions, exact, reverse, vectors, sample_ids = [], [], [], [], [], []
    nonzero, complete = 0, 0
    status, reference = Counter(), Counter()
    labels, names = {r: [] for r in STANDARD_RANKS}, {r: {} for r in STANDARD_RANKS}
    with (args.output / "taxonomy.tsv").open("w", encoding="utf-8", newline="") as output:
        writer = csv.writer(output, delimiter="\t")
        writer.writerow(["sample_id", "accession", "taxid", *STANDARD_RANKS, "rank_ids",
                         "original_lineage", "mapping_source", "selection", "species_status"])
        for record, sequence, selection, kind in records:
            seq = sequence.upper()
            if not seq:
                raise ValueError(f"Empty sequence: {record.sample_id}")
            counts = count_kmers(seq, 8)
            idx = sorted(counts)
            dimensions[idx] = True
            nonzero += len(idx)
            pairs = bytearray(8 * len(idx))
            for i, key in enumerate(idx):
                struct.pack_into("<II", pairs, i * 8, key, counts[key])
            lengths.append(len(seq))
            sample_ids.append(record.sample_id)
            accessions.append(record.accession)
            exact.append(hashlib.sha256(seq.encode("ascii")).digest())
            reverse.append(hashlib.sha256(min(seq, seq.translate(COMPLEMENT)[::-1]).encode("ascii")).digest())
            vectors.append(hashlib.sha256(pairs).digest())
            complete += all(record.names.values())
            status[kind] += 1
            reference[selection] += 1
            for rank in STANDARD_RANKS:
                label = record.label(rank)
                labels[rank].append(label)
                if label is not None:
                    names[rank][label] = record.names[rank]
            writer.writerow([record.sample_id, record.accession, record.taxid, *record.names.values(),
                             json.dumps(record.rank_ids), record.original_lineage, record.mapping_source,
                             selection, kind])
    identity = merge_identity_groups(accessions, reverse, vectors, sample_ids)
    ranks = {}
    with (args.output / "class_distribution.tsv").open("w", encoding="utf-8", newline="") as output:
        writer = csv.writer(output, delimiter="\t")
        writer.writerow(("rank", "label", "name", "rows", "identity_groups", "conservative_groups", "pure_groups"))
        for rank in STANDARD_RANKS:
            values = labels[rank]
            counts = Counter(values)
            missing = counts.pop(None, 0)
            grouped, guarded = defaultdict(set), defaultdict(set)
            group_labels, guard_labels = defaultdict(set), defaultdict(set)
            guard_rank = {"family": "genus", "genus": "species"}.get(rank)
            conservative = merge_identity_groups(identity, labels[guard_rank]) if guard_rank else identity
            for group, guard, label in zip(identity, conservative, values):
                if label is not None:
                    grouped[label].add(group)
                    guarded[label].add(guard)
                    group_labels[group].add(label)
                    guard_labels[guard].add(label)
            pure = {label: sum(len(guard_labels[g]) == 1 for g in gs) for label, gs in guarded.items()}
            for label, count in sorted(counts.items()):
                writer.writerow((rank, label, names[rank][label], count, len(grouped[label]), len(guarded[label]),
                                 pure[label]))
            eligible = {label for label, n in pure.items() if n >= 5}
            selected = np.fromiter((label in eligible for label in values), dtype=bool, count=len(values))
            split_status = {"blocked": "Fewer than two eligible classes or 500 retained records"}
            if len(eligible) >= 2 and selected.sum() >= 500:
                y = np.asarray(values, dtype=object)[selected].astype(str)
                groups = conservative[selected]
                all_rows = np.arange(len(y))
                tests = _coverage_partitions(y, groups, [0.2] * 5, 42)
                sample_sizes = []
                for i, test in enumerate(tests):
                    train = np.setdiff1d(all_rows, test, assume_unique=True)
                    fit, search = _coverage_partitions(y[train], groups[train], [0.8, 0.2], 43 + i)
                    roles = [train[fit], train[search], test]
                    role_groups = [set(groups[role]) for role in roles]
                    if (any(set(y[role]) != eligible for role in roles)
                            or any(role_groups[a] & role_groups[b] for a, b in ((0, 1), (0, 2), (1, 2)))):
                        raise ValueError(f"Invalid candidate coverage: {rank}, fold {i}")
                    sample_sizes.append([len(role) for role in roles])
                if not np.array_equal(np.sort(np.concatenate(tests)), all_rows):
                    raise ValueError(f"Invalid candidate outer coverage: {rank}")
                split_status = {"fit_search_test_sizes": sample_sizes, "all_class_group_disjoint": True}
            ranks[rank] = dict(classes=len(counts), missing=missing, classes_ge5=sum(len(s) >= 5 for s in grouped.values()),
                               guarded_classes_ge5=sum(len(s) >= 5 for s in guarded.values()),
                               guarded_rows_ge5=sum(counts[label] for label, gs in guarded.items() if len(gs) >= 5),
                               pure_guarded_classes_ge5=sum(n >= 5 for n in pure.values()),
                               pure_guarded_rows_ge5=sum(counts[label] for label, n in pure.items() if n >= 5),
                               conflicting_groups=sum(len(s) > 1 for s in group_labels.values()), guard_rank=guard_rank,
                               subset_split=split_status)
    audit = dict(source_sha256=file_sha256(args.input), fasta_sha256=file_sha256(fasta), rows=len(lengths),
                 lengths=np.percentile(lengths, [0, 25, 50, 75, 100]).tolist(), mean_length=float(np.mean(lengths)),
                 observed_features=int(dimensions.sum()), theoretical_features=len(dimensions), nonzero=nonzero,
                 csr_int32_estimate_bytes=8 * nonzero + 4 * (len(lengths) + 1), complete=complete,
                 accessions=repeated(accessions), exact=repeated(exact), reverse_complement=repeated(reverse),
                 count_vectors=repeated(vectors), identity=repeated(identity), sample_ids=repeated(sample_ids),
                 status=status, reference=reference, ranks=ranks, audit_seconds=perf_counter() - started,
                 peak_process_rss_bytes=peak_rss_bytes())
    (args.output / "audit.json").write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
