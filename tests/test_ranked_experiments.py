import csv
from dataclasses import asdict
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from scipy import sparse

from afs_rgmnb.data.splitting import GroupSplit, group_aware_splits, merge_identity_groups
from afs_rgmnb.data.taxonomy import STANDARD_RANKS, load_ranked_metadata, parse_ranked_lineage
from afs_rgmnb.experiments.datasets import file_sha256, join_fasta, load_dataset
from afs_rgmnb.experiments.runner import evaluate_fold, run_cv
from afs_rgmnb.features.dna_kmer import count_kmers
from afs_rgmnb.methods.adaptive_search import AdaptiveConfig
from afs_rgmnb.methods.pso import PSOConfig
from afs_rgmnb.methods import pso as pso_module


class RankedExperimentTests(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.root = Path(workspace.name)
        self.fasta = self.root / "barcode.fasta"
        self.meta = self.root / "taxonomy.tsv"
        fields = ["sample_id", "accession", "taxid", *STANDARD_RANKS,
                  "rank_ids", "original_lineage", "mapping_source", "group_id"]
        with self.fasta.open("w", encoding="utf8") as fasta, self.meta.open(
                "w", newline="", encoding="utf8") as metadata:
            writer = csv.DictWriter(metadata, fields, delimiter="\t")
            writer.writeheader()
            for i in range(20):
                accession = f"DNA{i}.1"
                family = "FamilyA" if i < 10 else "FamilyB"
                record = dict(sample_id=f"row{i}", accession=accession, taxid=str(i + 100),
                              family=family, rank_ids=json.dumps({"family": str(1 + (i >= 10))}),
                              original_lineage=f"f__{family}", mapping_source="synthetic",
                              group_id=f"group{i}")
                writer.writerow(record)
                fasta.write(f">{accession} description\n" + ("A" if i < 10 else "C") * (20 + i) + "AGCT\n")
        self.settings = dict(
            dataset="synthetic_ranked_fasta", source_format="ranked_fasta", taxonomy_rank="family",
            metadata_path=str(self.meta), fingerprints={"source": file_sha256(self.fasta),
                                                       "metadata": file_sha256(self.meta)})

    def test_explicit_rank_mapping_retains_blanks_and_ignores_domain_and_clade(self):
        names = parse_ranked_lineage("d__Eukaryota;k__Fungi;clade__Dikarya;p__Ascomycota;"
                                    "f__Exampleaceae;g__;s__Example_sp.")
        self.assertEqual(tuple(names), STANDARD_RANKS)
        self.assertEqual(names["kingdom"], "Fungi")
        self.assertEqual(names["class"], "")
        self.assertEqual(names["family"], "Exampleaceae")
        self.assertEqual(names["species"], "")
        self.assertEqual(parse_ranked_lineage("d__Eukaryota")["kingdom"], "")
        with self.assertRaisesRegex(ValueError, "Repeated"):
            parse_ranked_lineage("f__A;f__B")
        with self.assertRaisesRegex(ValueError, "Untyped"):
            parse_ranked_lineage("Fungi;Ascomycota")

    def test_accession_join_and_fingerprint_fail_closed(self):
        records = load_ranked_metadata(self.meta)
        self.assertEqual(list(join_fasta(self.fasta, records))[0][0].label("family"), "1")
        records.pop("DNA0.1")
        with self.assertRaisesRegex(ValueError, "unmatched"):
            list(join_fasta(self.fasta, records))
        with self.fasta.open("a", encoding="utf8") as stream:
            stream.write(">unverified\nACGT\n")
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            load_dataset(self.settings, self.fasta, root=self.root)

    def test_count_conventions(self):
        self.assertEqual(count_kmers("AAAAAAAAA N UUUUUUUU", 8), {0: 2, 65535: 1})
        dataset = load_dataset(self.settings, self.fasta, root=self.root)
        self.assertEqual(dataset.X.shape, (20, 65536))
        self.assertEqual(dataset.X.dtype.kind, "i")
        # The A at the start of the appended AGCT extends the leading run to 21.
        self.assertEqual(dataset.X[0, 0], 14)

    def test_transitive_group_links_and_class_coverage(self):
        groups = merge_identity_groups(["a", "a", "b", "c"], [None, ["x", "y"], "y", None])
        self.assertEqual(len(set(groups[:3])), 1)
        self.assertNotEqual(groups[2], groups[3])
        dataset = load_dataset(self.settings, self.fasta, root=self.root)
        externally_linked = ["merged"] * 2 + dataset.identity_groups[2:]
        plan = group_aware_splits(dataset.X, dataset.y, identity_groups=externally_linked,
                                  strategy="class_coverage")
        self.assertEqual(plan.groups[0], plan.groups[1])
        self.assertTrue(all(not any(f.audit["group_overlaps"].values()) for f in plan.folds))
        self.assertTrue(all(f.audit["all_classes_present"] for f in plan.folds))
        with self.assertRaisesRegex(ValueError, "fewer than 5"):
            group_aware_splits(dataset.X, dataset.y, identity_groups=["merged"] * 10 + externally_linked[10:],
                               strategy="class_coverage")

    def test_sparse_metadata_and_feature_axis(self):
        X, meta, feature_path = (self.root / file for file in ("X.npz", "rows.tsv", "features.npy"))
        sparse.save_npz(X, sparse.csr_matrix([[1, 0], [0, 2]]))
        meta.write_text("sample_id\tlabel\tgroup_id\na\tx\tg1\nb\ty\tg2\n", encoding="utf8")
        np.save(feature_path, np.array([20, 21]))
        settings = dict(source_format="sparse_counts", metadata_path=meta.name, feature_ids_path=feature_path.name,
                        fingerprints={k: file_sha256(p) for k, p in
                                      (("source", X), ("metadata", meta), ("features", feature_path))})
        result = load_dataset(settings, X, root=self.root)
        self.assertEqual(result.y.tolist(), ["x", "y"])
        self.assertEqual(result.identity_groups, ["g1", "g2"])
        self.assertEqual(result.feature_ids.tolist(), [20, 21])

    def test_direct_cli_dna_controls_and_replay(self):
        adaptive = AdaptiveConfig(3, 2, 2, 1., .05, 1., .01, 2, 3)
        pso = PSOConfig(3, 2, 1.4, 1.4, .0001)
        cv = dict(n_splits=5, search_fraction=.2, seed=42, folds=[0], split_strategy="class_coverage")
        config = self.root / "config.json"
        config.write_text(json.dumps(dict(self.settings, adaptive=asdict(adaptive), pso=asdict(pso),
                                          cv=cv, controls=True)), encoding="utf8")
        output = self.root / "cli"
        repo = Path(__file__).resolve().parents[1]
        env = os.environ.copy()
        env.update(dict.fromkeys(("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"), "1"))
        subprocess.run([sys.executable, str(repo / "scripts/run_revised_cv.py"), "--dataset-path", str(self.fasta),
                        "--config", str(config), "--output", str(output)], check=True,
                       capture_output=True, env=env, cwd=repo)
        archived = json.loads((output / "fold_00" / "metrics.json").read_text(encoding="utf8"))
        dataset = load_dataset(self.settings, self.fasta, root=self.root)
        result = run_cv(dataset.X, dataset.y, adaptive=adaptive, pso=pso, sample_ids=dataset.sample_ids,
                        source_feature_ids=dataset.feature_ids, identity_groups=dataset.identity_groups,
                        controls=True, random_control=True, **cv)
        fresh = result["folds"][0]
        self.assertEqual(archived["test_metrics"], fresh["test_metrics"])
        self.assertEqual(archived["final_source_feature_ids"], fresh["final_source_feature_ids"])
        self.assertEqual(fresh["independent_searches"], 3)
        self.assertEqual(fresh["ensemble_members"], 3)
        self.assertFalse(result["complete_cv"])

    def test_dna_holdout_mutation_leaves_feature_and_swarm_stages_unchanged(self):
        dataset = load_dataset(self.settings, self.fasta, root=self.root)
        plan = group_aware_splits(dataset.X, dataset.y, identity_groups=dataset.identity_groups,
                                  strategy="class_coverage")
        fold = plan.folds[0]
        split = GroupSplit(fold.fit_indices, fold.search_indices, fold.test_indices)
        options = dict(adaptive=AdaptiveConfig(3, 2, 2, 1., .05, 1., .01, 2, 3),
                       pso=PSOConfig(3, 2, 1.4, 1.4, .0001), seed=42, fold_index=0,
                       source_feature_ids=dataset.feature_ids)
        before = evaluate_fold(dataset.X, dataset.y, split, **options)
        changed = dataset.X.tolil()
        changed[split.test_indices, -1] = 100
        y = dataset.y.copy()
        y[split.test_indices] = y[split.test_indices][::-1]
        with patch.object(pso_module, "optimize_mnb", wraps=pso_module.optimize_mnb) as optimize:
            after = evaluate_fold(changed.tocsr(), y, split, **options)
        self.assertEqual(optimize.call_count, 3)
        self.assertEqual(before["weight_history"], after["weight_history"])
        self.assertEqual(before["final_source_feature_ids"], after["final_source_feature_ids"])
        self.assertEqual([p["history"] for p in before["pso"]], [p["history"] for p in after["pso"]])


if __name__ == "__main__":
    unittest.main()
