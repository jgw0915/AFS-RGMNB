"""Join the official RefSeq LSU FASTA and GenBank snapshot to ranked NCBI TaxIDs."""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import re
import tarfile

import numpy as np

from afs_rgmnb.data.readers import fasta_iter
from afs_rgmnb.data.splitting import group_aware_splits, group_count_vectors, merge_identity_groups
from afs_rgmnb.data.taxonomy import STANDARD_RANKS, RankedTaxonomy, resolved_name
from afs_rgmnb.experiments.datasets import file_sha256
from afs_rgmnb.features.dna_kmer import sparse_dna_matrix
from afs_rgmnb.utils.io import open_text

COMPLEMENT = str.maketrans("ACGTRYMKBDHVSWN", "TGCAYRKMVHDBSWN")


def taxonomy_snapshot(path, taxids):
    with tarfile.open(path, "r:gz") as archive:
        def rows(name):
            with archive.extractfile(name) as stream:
                for line in stream:
                    yield line.decode("utf-8").rstrip("\t|\n").split("\t|\t")

        merged = {int(old): int(new) for old, new, *_ in rows("merged.dmp") if int(old) in taxids}
        parents = {int(node): (int(parent), rank) for node, parent, rank, *_ in rows("nodes.dmp")}
        paths = {}
        needed = set()
        for taxid in taxids:
            node = merged.get(taxid, taxid)
            lineage = []
            while node != 1:
                parent, rank = parents[node]
                lineage.append((node, rank))
                needed.add(node)
                node = parent
            paths[taxid] = list(reversed(lineage))
        del parents
        names = {int(node): name for node, name, _, kind in rows("names.dmp")
                 if kind == "scientific name" and int(node) in needed}
    return {tid: [(node, rank, names[node]) for node, rank in path] for tid, path in paths.items()}


def genbank_records(path):
    from Bio import SeqIO

    result = {}
    with open_text(path) as source:
        for record in SeqIO.parse(source, "genbank"):
            source_features = [f for f in record.features if f.type == "source"]
            if len(source_features) != 1 or "BioProject:PRJNA51803" not in record.dbxrefs:
                raise ValueError(f"Unexpected RefSeq LSU record: {record.id}")
            qualifiers = source_features[0].qualifiers
            taxids = [int(x[6:]) for x in qualifiers.get("db_xref", []) if x.startswith("taxon:")]
            if len(taxids) != 1 or record.id in result:
                raise ValueError(f"Nonunique accession or TaxID: {record.id}")
            specimens = [value.upper().replace(" ", "") for field in ("culture_collection", "specimen_voucher")
                         for value in qualifiers.get(field, [])]
            comment = record.annotations.get("comment", "")
            source_accessions = re.findall(r"\b(?:identical to|derived from)\s+([A-Z]{1,4}\d{5,})(?:\.\d+)?\b", comment)
            result[record.id] = (taxids[0], specimens, source_accessions, str(record.seq).upper(),
                                 record.annotations.get("taxonomy", []), qualifiers.get("strain", []))
    return result


def repeated(values):
    counts = Counter(values)
    return {"distinct": len(counts), "duplicate_groups": sum(n > 1 for n in counts.values()),
            "duplicate_excess_rows": sum(n - 1 for n in counts.values())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--minimum-groups", type=int, default=5)
    args = parser.parse_args()
    if args.minimum_groups < 5:
        parser.error("Five outer folds require at least five groups per eligible class")
    args.output.mkdir(parents=True, exist_ok=False)
    fasta, gbff, snapshot = (args.source_dir / f for f in
                            ("fungi.28SrRNA.fna.gz", "fungi.28SrRNA.gbff.gz", "taxdump.tar.gz"))
    hashes = {path.name: file_sha256(path) for path in (fasta, gbff, snapshot)}
    gb = genbank_records(gbff)
    paths = taxonomy_snapshot(snapshot, {record[0] for record in gb.values()})
    records, sequences, specimens, upstream, aliases = [], [], [], [], []
    seen = set()
    for header, sequence in fasta_iter(fasta):
        accession = header.split()[0]
        taxid, collections, source_ids, original_seq, original_lineage, strains = gb[accession]
        sequence = sequence.upper()
        if accession in seen or sequence != original_seq:
            raise ValueError(f"FASTA/GenBank mismatch: {accession}")
        seen.add(accession)
        typed = paths[taxid]
        names = dict.fromkeys(STANDARD_RANKS, "")
        ids = {}
        for node, rank, name in typed:
            if rank in names:
                if rank in ids:
                    raise ValueError(f"Repeated NCBI rank {rank!r} for TaxID {taxid}")
                names[rank], ids[rank] = resolved_name(name), str(node)
        records.append(RankedTaxonomy(accession, accession, str(taxid), names, ids,
                                     json.dumps({"GenBank": original_lineage, "NCBI": typed}),
                                     f"PRJNA51803 GBFF source db_xref + taxdump SHA256 {hashes[snapshot.name]}"))
        sequences.append(sequence)
        specimens.append(collections)
        upstream.append(source_ids)
        aliases.append(strains)
    if seen != set(gb):
        raise ValueError("GenBank contains records absent from the FASTA")

    X = sparse_dna_matrix(sequences, 8, None)
    vectors = group_count_vectors(X)
    reverse = [min(s, s.translate(COMPLEMENT)[::-1]) for s in sequences]
    genus = [r.label("genus") or r.label("species") for r in records]
    accession = [r.accession.split(".")[0] for r in records]
    identity = merge_identity_groups(vectors, reverse, specimens, upstream, accession)
    groups = merge_identity_groups(identity, genus)
    fields = ["sample_id", "accession", "taxid", *STANDARD_RANKS, "rank_ids", "original_lineage",
              "mapping_source", "group_id", "specimens", "strains", "source_accessions"]
    with (args.output / "taxonomy.tsv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fields, delimiter="\t")
        writer.writeheader()
        for rec, group, collection, strain, source_ids in zip(records, groups, specimens, aliases, upstream):
            writer.writerow(dict(sample_id=rec.sample_id, accession=rec.accession, taxid=rec.taxid,
                                 **rec.names, rank_ids=json.dumps(rec.rank_ids), original_lineage=rec.original_lineage,
                                 mapping_source=rec.mapping_source, group_id=group, specimens=json.dumps(collection),
                                 strains=json.dumps(strain), source_accessions=json.dumps(source_ids)))
    rank_summary = {}
    for rank in STANDARD_RANKS:
        counts = Counter(r.label(rank) for r in records)
        missing = counts.pop(None, 0)
        group_sets = defaultdict(set)
        label_sets = defaultdict(set)
        for record, group in zip(records, identity):
            label = record.label(rank)
            if label:
                group_sets[label].add(group)
                label_sets[group].add(label)
        names = {r.label(rank): r.names[rank] for r in records if r.label(rank)}
        rank_summary[rank] = {
            "missing": missing, "classes": len(counts),
            "classes_with_at_least_five_identity_groups": sum(len(v) >= 5 for v in group_sets.values()),
            "conflicting_identity_groups": sum(len(v) > 1 for v in label_sets.values()),
            "distribution": {label: {"name": names[label], "rows": count, "groups": len(group_sets[label])}
                             for label, count in sorted(counts.items())},
        }

    labels = np.asarray([r.label("family") or "" for r in records])
    family_by_group = defaultdict(set)
    for group, label in zip(groups, labels):
        if label:
            family_by_group[group].add(label)
    excluded_classes = {}
    retained = set()
    for label in sorted(set(labels) - {""}):
        mask = labels == label
        n_groups = sum(len(family_by_group[group]) == 1 for group in set(groups[mask]))
        if n_groups >= args.minimum_groups:
            retained.add(label)
        else:
            excluded_classes[label] = {"name": rank_summary["family"]["distribution"][label]["name"],
                                       "rows": int(mask.sum()), "groups": n_groups}
    mask = np.isin(labels, list(retained))
    with (args.output / "population.txt").open("w", encoding="utf-8") as stream:
        stream.writelines(f"{r.sample_id}\n" for r, eligible in zip(records, mask) if eligible)

    length = np.asarray([len(s) for s in sequences])
    audit = dict(fingerprints=hashes, rows=len(records), unique_accessions=len(seen),
                 lengths=np.percentile(length, [0, 25, 50, 75, 100]).tolist(), mean_length=float(length.mean()),
                 observed_features=int(len(np.unique(X.indices))), theoretical_features=X.shape[1], nonzero=X.nnz,
                 sparse_matrix_bytes=X.data.nbytes + X.indices.nbytes + X.indptr.nbytes,
                 complete=sum(all(r.names.values()) for r in records), exact=repeated(sequences),
                 reverse_complement=repeated(reverse), count_vectors=repeated(vectors), identity=repeated(identity),
                 shared_specimen_keys=sum(n > 1 for n in Counter(x for ids in specimens for x in set(ids)).values()),
                 rows_with_specimens=sum(map(bool, specimens)), shared_source_accessions=sum(
                     n > 1 for n in Counter(x for ids in upstream for x in set(ids)).values()),
                 genus_guarded_groups=repeated(groups), ranks=rank_summary, family_subset=dict(
                     mixed_family_groups=sum(len(values) > 1 for values in family_by_group.values()),
                     minimum_groups=args.minimum_groups, rows=int(mask.sum()), classes=len(retained),
                     missing_family=int((labels == "").sum()), excluded_classes=excluded_classes,
                     observed_features=int(len(np.unique(X[mask].indices)))))
    for name, selection in (("full_family", np.ones(len(labels), dtype=bool)), ("subset", mask)):
        try:
            plan = group_aware_splits(X[selection], labels[selection], identity_groups=groups[selection],
                                      sample_ids=np.asarray([r.sample_id for r in records])[selection],
                                      strategy="class_coverage")
            audit[name] = {"protocol": plan.audit, "folds": [fold.audit for fold in plan.folds]}
        except ValueError as exc:
            audit[name] = {"blocked": str(exc)}
    (args.output / "audit.json").write_text(json.dumps(audit, indent=2) + "\n", encoding="utf-8")
    print({k: audit[k] for k in ("rows", "observed_features", "nonzero", "complete")})
    print({k: v for k, v in audit["family_subset"].items() if k != "excluded_classes"})
    print({k: audit[k].get("blocked", "passed") for k in ("full_family", "subset")})


if __name__ == "__main__":
    main()
