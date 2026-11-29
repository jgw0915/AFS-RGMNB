# Reproduce the November 30 development experiments

This guide reproduces the two frozen five-fold experiments and the three
public-source DNA audits. Run commands from the repository root. The research
results, individual fold counts, controls, timings and fingerprints are in
[experiment validation](../../reports/2026-11-30/experiment_validation.md).
The source counts, seven-rank coverage and excluded LSU families are in the
[taxonomy audit](../../reports/2026-11-30/dna_taxonomy_inspection.md).

## Python and CPU environment

The measurements used 64-bit Python 3.12.7, NumPy 2.4.3, SciPy 1.17.1,
scikit-learn 1.9.0 and NLTK 3.9.2 on Windows 11 Enterprise. The desktop reported
an Intel Core Ultra 5 225 with 10 physical and 10 logical cores and 15.72 GiB
visible RAM. Sequential runs used one thread per numerical library. Sparse
classification and preprocessing run on CPU.

```powershell
git clone --branch experiment/dna-taxonomy-validation-20261130 https://github.com/jgw0915/AFS-RGMNB.git
Set-Location AFS-RGMNB
py -3.12 -m venv .venv
$py = '.\.venv\Scripts\python.exe'
& $py --version
& $py -m pip install numpy==2.4.3 scipy==1.17.1 scikit-learn==1.9.0 nltk==3.9.2
& $py -m pip install -e . --no-deps
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
& $py -m pip check
```

On Linux, create the environment with `python3.12 -m venv .venv` and use
`.venv/bin/python`. Set the same thread variables using `export`. The package
supports Python 3.10 and its CI uses `requirements.txt` in a separate
environment. For local compatibility verification, install with
`python -m pip install -r requirements.txt`, install the editable package
with `--no-deps`, and run `python -m unittest discover -s tests -v`.
Use the measured versions above for historical fold reproduction. In
particular, different scikit-learn versions can change 20News SGKF partitions
with the same seed. Timings vary with machine and execution conditions.

## Transfer runtime inputs

| Purpose | Required local inputs | How to supply them |
|---|---|---|
| Preserved 20News classification | `20newsOutput.txt` | Transfer the single preserved count file privately and pass its path with `--dataset-path`. The default path is recorded in the configuration. SHA-256 `2f18b7b11c294dda1d716988f38a4c1184c0344c1eec73ad0f510d0a887b1528`. |
| LSU classification, prepared input | `data/raw/2026-11-30/ncbi/fungi.28SrRNA.fna.gz` and `data/extracted/2026-11-30/ncbi-family/{taxonomy.tsv,population.txt}` | Transfer the exact three files privately or reconstruct the last two from the frozen NCBI inputs below. |
| LSU preprocessing | `data/raw/2026-11-30/ncbi/{fungi.28SrRNA.fna.gz,fungi.28SrRNA.gbff.gz,taxdump.tar.gz}` | Transfer the three frozen archives or download only if the receipts match. |
| UNITE and MIDORI2 audits | `data/raw/2026-11-30/unite-10.2.tgz` and `data/raw/2026-11-30/MIDORI2_LONGEST_NUC_GB274_CO1_RAW.fasta.gz` | Acquire the pinned releases below. The MIDORI2 companion list retains provenance for the reference records. |
| Restore the historical result evidence | `outputs/2026-11-30/{20news-primary,20news-controls,lsu-fold0,lsu-fold1to4}/` and the three dated audit directories under `data/extracted/2026-11-30/` | Transfer separately when exact historical artifacts are needed. Git holds only the safe derived reports. |

The seniors' programs, binaries, theses and other reference datasets are
scientific references. The two classifiers need only the runtime files listed
above. The optional thesis fingerprint check uses the reviewed
`../Master-Thesis/` checkout through `python tools/check_thesis_spec.py` and
reads it without modification. The classifier works without that sibling checkout.

## Acquire the archived DNA inputs

On Windows use PowerShell with `curl.exe`. The equivalent `curl` commands
work on Linux after creating the same directories.

```powershell
New-Item -ItemType Directory -Force data/raw/2026-11-30/ncbi | Out-Null
$rawDir = 'data/raw/2026-11-30'
curl.exe --fail --location --output "$rawDir/ncbi/fungi.28SrRNA.fna.gz" https://ftp.ncbi.nlm.nih.gov/refseq/TargetedLoci/Fungi/fungi.28SrRNA.fna.gz
curl.exe --fail --location --output "$rawDir/ncbi/fungi.28SrRNA.gbff.gz" https://ftp.ncbi.nlm.nih.gov/refseq/TargetedLoci/Fungi/fungi.28SrRNA.gbff.gz
curl.exe --fail --location --output "$rawDir/ncbi/taxdump.tar.gz" https://ftp.ncbi.nlm.nih.gov/pub/taxonomy/taxdump.tar.gz
curl.exe --fail --location --output "$rawDir/unite-10.2.tgz" https://s3.hpc.ut.ee/plutof-public/original/510d9d0c-d035-4f6f-a561-937728e25fdd.tgz
& $py -m pip install biopython==1.88 remotezip==0.12.6
```

Run downloads in a fresh staging tree if the original archives already exist.
The NCBI links are rolling. Use the privately transferred snapshot if a live
download has a different digest. The November 24 FASTA and GenBank pair use
the November 29 taxonomy dump. UNITE is pinned to the November 20 10.2 release
and the public general FASTA member. [NCBI Targeted Loci](https://www.ncbi.nlm.nih.gov/refseq/targetedloci/) ·
[UNITE version DOI](https://doi.org/10.15156/BIO/3671841).

Download only the two needed nucleotide COI members from the MIDORI2 GB274
RAW ZIP. The command uses HTTP ranges and keeps the member gzip compression.
[MIDORI2 version DOI](https://doi.org/10.5281/zenodo.24122066) ·
[Official release checksums](https://zenodo.org/api/records/24122066/files/release_sha256.txt/content).

```powershell
@'
from hashlib import file_digest
from pathlib import Path
from shutil import copyfileobj
from remotezip import RemoteZip

root = Path("data/raw/2026-11-30")
url = "https://zenodo.org/api/records/24122066/files/MIDORI2_GB274_RAW.zip/content"
digests = {
    "MIDORI2_LONGEST_NUC_GB274_CO1_RAW.fasta.gz": "42d1cffd9b268a22ddd33097f89a4018b9879a6bab854f666bad527457b41bed",
    "MIDORI2_LONGEST_NUC_GB274_CO1.list.gz": "f1871ef77b59f49393532864a2b783475ba4cca053f28ae2ae33bb868789b109",
}
with RemoteZip(url, timeout=90) as archive:
    for name, expected in digests.items():
        target = root / name
        if target.exists():
            raise FileExistsError(target)
        temporary = target.with_name(target.name + ".part")
        with archive.open("RAW/longest/" + name) as source, temporary.open("xb") as stream:
            copyfileobj(source, stream)
        with temporary.open("rb") as stream:
            if file_digest(stream, "sha256").hexdigest() != expected:
                raise ValueError(f"Checksum mismatch: {temporary}")
        temporary.rename(target)
'@ | & $py -
```

The snippets using `hashlib.file_digest` use the Python 3.12 environment
above. On Linux pass their Python bodies to `.venv/bin/python -` using
a shell here-document. Check the DNA source bytes before preprocessing.

```powershell
Get-FileHash -Algorithm SHA256 "$rawDir/ncbi/fungi.28SrRNA.fna.gz","$rawDir/ncbi/fungi.28SrRNA.gbff.gz","$rawDir/ncbi/taxdump.tar.gz","$rawDir/unite-10.2.tgz"
```

| Archive | SHA-256 |
|---|---|
| NCBI LSU FASTA | `eb0ebac765daf27416b051b7600338a14768c62d94005a12c6975671f0c458a3` |
| NCBI LSU GenBank | `0b8889e08d08256cf7783ab8dd3d063d088f6d8c2bb3f240c3967599449cea3c` |
| NCBI taxdump | `22f7c5c202c97fb14bb9452ea88449924bae2ed86259fce6f6be080f53f8326a` |
| UNITE general tarball | `53c813b4780dfdbacb7302118b5588d755fcc58cec504c0350e162473e4767e7` |

## Validate taxonomy and extract 8-mers

```powershell
$extractedDir = 'data/extracted/2026-11-30'
& $py scripts/prepare_refseq_lsu.py --source-dir "$rawDir/ncbi" --output "$extractedDir/ncbi-family"
& $py scripts/audit_barcode_reference.py --dataset unite --input "$rawDir/unite-10.2.tgz" --output "$extractedDir/unite-final"
& $py scripts/audit_barcode_reference.py --dataset midori --input "$rawDir/MIDORI2_LONGEST_NUC_GB274_CO1_RAW.fasta.gz" --output "$extractedDir/midori-final"
```

The scripts require fresh output directories. Their audits retain explicit
Kingdom, Phylum, Class, Order, Family, Genus and Species
(界、門、綱、目、科、屬、種). NCBI joins exact RefSeq accession versions and
sequences to the GenBank TaxID, then walks the ranked taxdump. UNITE reads
explicit rank prefixes and keeps its species hypotheses separate from resolved
names. MIDORI2 reads ranked TaxIDs from its RAW FASTA lineage. Blank and
unresolved labels remain missing. See the
[per-rank coverage and eligibility table](../../reports/2026-11-30/dna_taxonomy_inspection.md#rank-mapping-completeness-and-group-feasibility).

The preparation and audit commands already count overlapping length-8 windows
using the repository extractor. Ambiguous bases reset the window, U maps to
T, and reverse-complement words keep separate lexical columns. The classifier
reuses that extractor for the selected LSU rows in memory, then takes only
columns observed in each Dfit partition. The 65,536 theoretical coordinates,
full-source observed features, eligible cohort dimensions and Dfit dimensions
are separate quantities.

The LSU audit must show 12,887 full-source sequences, 65,218 observed
coordinates, and a group-feasible cohort of 9,103 records and 169 Family
TaxIDs. Verify the generated metadata and population hashes against the
[frozen configuration](../../configs/experiments/ncbi_lsu_family_20261130_v1.json).
The original Windows population file uses CRLF. If regenerating this file on
Linux, convert the line endings of the generated copy to CRLF before checking
its hash.

```bash
.venv/bin/python -c 'from pathlib import Path; p=Path("data/extracted/2026-11-30/ncbi-family/population.txt"); p.write_bytes(p.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))'
```

`taxonomy.tsv` already uses CRLF via the CSV writer. If a fingerprint still
differs, use the archived files and investigate the mismatch before running the
frozen configuration.

## Run all five outer folds

Both configurations use seed 42 and an inner search fraction of 0.2.
The document configuration uses nested SGKF. LSU uses the frozen Family-pure
coverage allocation and enables controls in its configuration. The
`--controls` option below enables fitted MNB and equal-budget independent
random search on the document run.

```powershell
$newsFile = 'D:/private-data/20newsOutput.txt' # Point to the transferred preserved file.
$documentConfig = 'configs/experiments/20news_20261130_v1.json'
$lsuConfig = 'configs/experiments/ncbi_lsu_family_20261130_v1.json'
& $py scripts/run_revised_cv.py --dataset-path $newsFile --config $documentConfig --all-folds --controls --output outputs/replay-20261130/20news
& $py scripts/run_revised_cv.py --config $lsuConfig --all-folds --output outputs/replay-20261130/lsu
```

To reproduce the original two-process LSU layout, use `--folds 0` and
`--folds 1 2 3 4` with two fresh output directories. Only aggregate after
verifying matching input/configuration fingerprints and five distinct folds.
`run.json` contains the aggregate for a single complete invocation.
`fold_NN/metrics.json` holds the per-fold diagnostics. `fold.npz` stores row
indices, fit columns and predictions. `ensemble.npz` stores trained members.
Keep all of these files in ignored output directories. The public report CSV
is a derived summary, with separate rows for each method and fold.

Model build time spans JMH through ensemble construction. It excludes loading,
preprocessing, Dtest prediction and controls. End-to-end time includes data
loading, partitioning, enabled controls and checkpoint writes up to final
result assembly. Fold-mean accuracy weights each fold equally. Pooled accuracy
divides total correct by total classified and is especially relevant because
LSU fold sizes are uneven.

## Windows Server 2012 deployment status

Deployment on Windows Server 2012 is **unverified**. The desktop measurements
and Python 3.10 Linux CI do not establish compatibility with the server.
On the actual host, record the edition, version, build and architecture, then
verify the interpreter, installation of the target numerical wheels, runtime
imports and full unit suite. Before a full research run, verify local file
access and run one agreed integration fold in a fresh output directory.

```powershell
Get-CimInstance Win32_OperatingSystem | Select-Object Caption,Version,BuildNumber,OSArchitecture
python -c "import platform, struct; print(platform.platform(), platform.python_version(), 8*struct.calcsize('P'))"
python -m pip check
python -c "import numpy, scipy, sklearn, nltk; print(numpy.__version__, scipy.__version__, sklearn.__version__, nltk.__version__)"
python -m unittest discover -s tests -v
```

Transfer datasets through approved private storage. Keep the senior archives,
row-level taxonomy, extracted matrices, trained models and run outputs outside
Git. Confirm that the target OS and installed Python can load the required
wheels before transferring the larger optional audit inputs.
