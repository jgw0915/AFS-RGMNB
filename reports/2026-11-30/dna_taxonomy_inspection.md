# Seven-rank DNA source audit

Retrieved 2026-11-30 Asia/Taipei. All three acquisitions contain nucleotide marker sequences and are distinct from the senior's precomputed count matrices and functional DNA tasks. The standardized schema stores sample ID, accession, TaxID where available, seven rank names, ranked IDs where supplied, original lineage and mapping provenance. Missing or unresolved ranks remain empty and never form a class. All labels are single-rank multiclass targets.

## Official releases and access

| Source | Exact acquisition | Distribution |
|---|---|---|
| NCBI RefSeq Fungal 28S LSU, PRJNA51803 | Targeted-loci FASTA and GenBank both last modified 2026-11-24 13:00:09 UTC. NCBI taxonomy dump last modified 2026-11-29 17:30:04 UTC. Snapshot identity is the timestamp and the actual file SHA-256. | Public HTTPS, FASTA gzip, GenBank gzip and NCBI taxonomy tar.gz. [BioProject](https://www.ncbi.nlm.nih.gov/bioproject/PRJNA51803/) · [Targeted loci](https://www.ncbi.nlm.nih.gov/refseq/targetedloci/) · [FASTA](https://ftp.ncbi.nlm.nih.gov/refseq/TargetedLoci/Fungi/fungi.28SrRNA.fna.gz) · [GenBank](https://ftp.ncbi.nlm.nih.gov/refseq/TargetedLoci/Fungi/fungi.28SrRNA.gbff.gz) · [Taxdump](https://ftp.ncbi.nlm.nih.gov/pub/taxonomy/taxdump.tar.gz) · [Taxonomy documentation](https://www.ncbi.nlm.nih.gov/datasets/docs/v2/data-processing/taxonomy-processing/taxonomy/) · [Ribovore](https://doi.org/10.1186/s12859-021-04316-z) |
| UNITE general FASTA for Fungi 10.2, 2026-11-20 | DOI 10.15156/BIO/3671841. The archive selects one dynamic RepS or RefS per represented species hypothesis. Audited the public FASTA member `sh_general_release_dynamic_20.11.2026.fasta`. | CC BY 4.0. Official FASTA tar.gz, with source accession, SH, role and explicit rank metadata in pipe-delimited headers. The alternate `_dev` member is outside this inventory. [Repository](https://unite.ut.ee/repository.php) · [Version DOI](https://doi.org/10.15156/BIO/3671841) · [Public metadata](https://api.plutof.ut.ee/v1/public/dois/?identifier=10.15156%2FBIO%2F3671841) · [Download](https://s3.hpc.ut.ee/plutof-public/original/510d9d0c-d035-4f6f-a561-937728e25fdd.tgz) · [UNITE paper](https://doi.org/10.1093/nar/gkad1039) |
| MIDORI2 GB274 COI NUC LONGEST | Version DOI 10.5281/zenodo.24122066. Downloaded only `RAW/longest/MIDORI2_LONGEST_NUC_GB274_CO1_RAW.fasta.gz` and its companion `RAW/longest/MIDORI2_LONGEST_NUC_GB274_CO1.list.gz` via ZIP byte ranges. Official file SHA-256 matched both retrieved members. | CC BY 4.0 for MIDORI2 with original GenBank accessions. RAW FASTA includes accession.version with nucleotide coordinates and explicit ranked TaxID lineage. The companion gzip list links LONGEST representatives to other UNIQ sequences. [Version DOI](https://doi.org/10.5281/zenodo.24122066) · [Archive](https://zenodo.org/api/records/24122066/files/MIDORI2_GB274_RAW.zip/content) · [Release README](https://zenodo.org/api/records/24122066/files/README.md/content) · [Provider](https://www.reference-midori.info/download.html) · [Leray et al.](https://doi.org/10.1002/edn3.303) |

The UNITE repository lists 91,821 sequences for this release. The selected FASTA contains **113,201** records, explicitly marked as 91,821 `reps`, 17,362 `refs` and 4,018 `refs_singleton`. The role counts explain the numerical difference in this local file. No full UNITE+INSD archive or mixed-gene MIDORI classifier input was used.

### Source SHA-256

- NCBI FASTA `eb0ebac765daf27416b051b7600338a14768c62d94005a12c6975671f0c458a3`
- NCBI GenBank `0b8889e08d08256cf7783ab8dd3d063d088f6d8c2bb3f240c3967599449cea3c`
- NCBI taxdump `22f7c5c202c97fb14bb9452ea88449924bae2ed86259fce6f6be080f53f8326a`
- UNITE tar.gz `53c813b4780dfdbacb7302118b5588d755fcc58cec504c0350e162473e4767e7`
- UNITE audited FASTA `91dae6cc27ff43efc98715e8e343e1830621395a64d96b2e767b9d6a9ab8a2c1`
- MIDORI COI FASTA gzip `42d1cffd9b268a22ddd33097f89a4018b9879a6bab854f666bad527457b41bed`
- MIDORI COI companion list gzip `f1871ef77b59f49393532864a2b783475ba4cca053f28ae2ae33bb868789b109`

## Measured sequence and feature inventory

| Source | Rows / unique accessions | Unique sequences | Length min / Q1 / median / Q3 / max (nt) | Mean (nt) | Observed 8-mers | Nonzeros | Sparsity across 65,536 columns | All seven labels present |
|---|---:|---:|---|---:|---:|---:|---:|---:|
| NCBI LSU | 12,887 / 12,887 | 12,722 | 427 / 815 / 872 / 929 / 5,276 | 958.55 | 65,218 | 12,088,441 | 98.57% | 12,064 (93.61%) |
| UNITE ITS | 113,201 / 113,201 | 113,201 | 140 / 480 / 527 / 589 / 3,173 | 539.22 | 65,536 | 59,538,106 | 99.20% | 41,936 (37.05%) |
| MIDORI2 COI | 244,322 / 244,322 | 241,900 | 100 / 655 / 658 / 840 / 2,298 | 835.45 | 65,532 | 194,064,092 | 98.79% | 234,286 (95.89%) |

Eight-base windows overlap with stride one. Each valid window adds a nonnegative integer count. U maps to T, other ambiguous bases break windows, and reverse complements retain separate feature coordinates. Reverse-complement comparison is used only for grouping. Sparsity is one minus nonzeros divided by rows × 65,536. Across the full sources, 65,536 is the possible feature space. The observed columns vary by source and fold. The LSU experiment subset has 64,066 observed coordinates before the Dfit-only column mask.

| Resource | NCBI LSU | UNITE ITS | MIDORI2 COI |
|---|---:|---:|---:|
| Retrieved sequence archive or member | 2.26 MB | 35.34 MB | 42.85 MB |
| Additional official metadata downloaded | 6.57 MB GenBank + 80.56 MB taxdump | Embedded in the FASTA | 8.45 MB companion list |
| Local standardized taxonomy TSV | 16.63 MB | 34.88 MB | 268.50 MB |
| CSR for counts and indexes as int32 | 96.76 MB measured | 476.76 MB estimated | 1,553.49 MB estimated |
| Streamed extraction and split audit | Full CSR built | 52.75 s, 528.4 MiB peak | 150.58 s, 779.9 MiB peak |

CSR estimates use 8 bytes per nonzero for count and column index, plus 4 bytes per row pointer. Fit statistics, training slices and particle state allocate more memory. A float64 class-by-feature array over 65,536 columns alone would occupy roughly 204 MB for the 390-Family UNITE candidate and 982 MB for 1,873 MIDORI2 families. Full experiments on those two sources require a fresh resource estimate. The audit streams their feature counts and does not construct their full matrices. The actual two classification runs used below 1 GiB peak process memory each.

## Rank mapping, completeness and group feasibility

**NCBI LSU.** Each RefSeq accession.version joined one-to-one to the GenBank VERSION and the parsed sequence matched exactly. The single GenBank source feature supplies `db_xref=taxon`. Taxdump parent pointers and explicit rank codes supply names and rank TaxIDs. Both the original GenBank lineage and the full typed snapshot path are retained. Domain, clade and other ranks are omitted from the seven fields. The original full Family target is infeasible because 620 Family labels are missing and only 370 of 711 named families have five base identity groups. The provisional experiment applies the stronger genus-guarded, class-pure group criterion.

**UNITE.** The `k__` through `s__` rank markers determine the seven fields. The accession and SH identifier are separate fields. For ranks without identifiers, labels use the full standardized ancestry key. The audit found 113,201 distinct SHs. Of those records, 43,797 have a source-reported species name after excluding placeholders and one-word names, across 32,628 distinct species keys. Such names are treated as reported names, with no separate nomenclatural validation. The other 69,404 records remain species-unresolved, including species hypotheses carrying placeholder labels. No header matched the explicit environmental/unidentified marker scan at the raw-name or species position. The release has no consistent collection-environment field in these headers, so its unresolved SHs cannot be subdivided reliably by specimen environment.

**MIDORI2.** The source-supplied header has explicit rank, scientific name and TaxID components. The parser reads the rank from the start and the numeric identifier from the end of each component, preserving embedded punctuation. It retains the full typed original lineage and uses rank TaxIDs as class keys. The 5,462 records without an explicit kingdom are left empty even when Domain is known. The 244,321 resolved species TaxIDs each appear once. No species has the five groups needed for the design. The measured suitability is at coarser ranks.

The table records named classes, missing rows and classes with at least five base identity groups. For UNITE and MIDORI2, the final column for each cell gives the number that passed allocation by reserving five class-pure groups in the proposed subset. Family uses genus links and Genus uses species links as additional guards. The full sources fail at ranks with missing or rare labels. NCBI's verified experiment allocation is at Family.

| Rank | NCBI named / missing (%) / ≥5 | UNITE named / missing (%) / ≥5 / allocation | MIDORI2 named / missing (%) / ≥5 / allocation |
|---|---|---|---|
| Kingdom 界 | 1 / 0 (0.00%) / 1 | 1 / 0 (0.00%) / 1 / single class | 3 / 5,462 (2.24%) / 3 / 3 |
| Phylum 門 | 15 / 1 (0.01%) / 9 | 22 / 2,005 (1.77%) / 19 / 19 | 64 / 913 (0.37%) / 50 / 50 |
| Class 綱 | 61 / 47 (0.36%) / 35 | 93 / 8,227 (7.27%) / 73 / 73 | 227 / 1,389 (0.57%) / 163 / 163 |
| Order 目 | 216 / 371 (2.88%) / 132 | 309 / 11,470 (10.13%) / 240 / 240 | 995 / 3,147 (1.29%) / 655 / 654 |
| Family 科 | 711 / 620 (4.81%) / 370 | 953 / 25,082 (22.16%) / 674 / 390 | 6,358 / 421 (0.17%) / 3,352 / 1,873 |
| Genus 屬 | 3,368 / 20 (0.16%) / 643 | 5,715 / 34,901 (30.83%) / 2,055 / 1,865 | 58,790 / 45 (0.02%) / 11,094 / 11,067 |
| Species 種 | 12,846 / 0 (0.00%) / 0 | 32,628 / 69,404 (61.31%) / 579 / 579 | 244,321 / 1 (<0.01%) / 0 / infeasible |

Rank-by-class distributions with row and group counts are in the ignored `data/extracted/2026-11-30/ncbi-family/audit.json` and the `class_distribution.tsv` files under `unite-final` and `midori-final`. These are derived from the downloaded files. The other two Family allocations cover 81,622 UNITE records and 218,928 MIDORI2 records. Their Genus allocations cover 70,480 and 165,941 respectively. The UNITE species allocation covers only the 4,606 eligible named records and biological independence remains unconfirmed.

## Duplicate and dependence checks

| Full source | Exact sequence duplicate groups / excess records | RC duplicate groups / excess records | Equal-count groups / excess records | Conflicting Family groups before genus links |
|---|---:|---:|---:|---:|
| NCBI LSU | 113 / 165 | 113 / 165 | 113 / 165 | 1 |
| UNITE ITS | 0 / 0 | 0 / 0 | 0 / 0 | 0 |
| MIDORI2 COI | 1,630 / 2,422 | 1,630 / 2,422 | 1,631 / 2,423 | 72 |

NCBI had no shared unversioned RefSeq accession or repeated qualifying original accession link. Qualified culture-collection or voucher IDs were present for 12,873 of 12,887 records. Nine normalized qualified IDs repeat. A transitive union combined accession links, qualified IDs, exact/reverse-complement matches and equal 8-mer vectors. This produced 12,702 base groups. Merging same-genus records, with species as fallback where Genus is absent, yielded 3,373 groups. Identifiers from multiple collections can appear together via the union. Unqualified strain descriptions are retained for review. Known linked records stay together even when their Family annotations conflict.

NCBI was the first eligible source and Family was the prespecified preferred rank. The qualifying population contains 9,103 records across 169 Family TaxIDs with at least five class-pure groups. All eligible rows retain their natural class proportions. The 3,784 excluded rows comprise 620 missing Family labels and 3,164 rows in 542 below-threshold families. [Complete class exclusion inventory](ncbi_family_exclusions.csv). Per-row exclusion membership is recoverable from the ignored full metadata and the versioned population digest. The subset covers 70.64% of the entire source and is provisional pending advisor review. Every test fold, Dfit and Dsearch retained all 169 classes. All row and group overlaps were zero. Fold sizes are reported in [experiment validation](experiment_validation.md).

UNITE and MIDORI2 group the exposed accession or representative identifier, exact/reverse-complement matches and equal-count vectors transitively. MIDORI2 has 374 Genus and 1,631 Species groups with conflicting labels under this identity rule. These conflicts are retained as grouped records. Neither compact export provides a full specimen or submitting-study bridge in the audited FASTA. For Family projections, all records in a known Genus stay together. For Genus projections, all records in a known Species stay together. These guards address potential within-taxon dependence. Cross-genus near-similarity, overlapping fragments, unavailable vouchers and cross-study biological dependence have not been exhaustively resolved.

## Status as of delivery

| Source | Source verified | Downloaded | Taxonomy verified | Feature dimensions verified | Split feasibility verified | Experiment |
|---|---|---|---|---|---|---|
| NCBI LSU | Yes | Yes | Ranked join and accession reconciliation | Full and Dfit | Provisional Family subset | Completed, 5/5 |
| UNITE ITS | Yes | Yes | Explicit rank markers and stable SHs | Full | Provisional Family and Genus, among other indicated ranks | Unscheduled |
| MIDORI2 COI | Yes | Yes | Official rank keys and TaxIDs | Full | Provisional Family and Genus, among other indicated ranks | Unscheduled. Species-level split blocked by one-record-per-species release |

No replacement was needed. Conditional qualification applies to defined target ranks and qualifying cohorts.
