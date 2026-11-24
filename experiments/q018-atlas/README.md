# QCC Circuit Atlas + Verified Refit Toolkit

**Every public circuit of Google's quantum contest, plus refit and analysis tools.** A deduplicated, credited map of the circuits that people have published for the Google Quantum AI
[Verifiable Quantum Circuit Compilation](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation) competition, the readable text (kmx) of every invsqrt and
chemistry circuit whose licence allows it, our own verified public results, and pure-numpy tools (simulator,
diagnosis library, chemistry weight refit, splicing, loader check) that run without the competition's `kickmix`.

## What's new: the whole 31.69054 frontier is inside

Everything the notebook [QCC 28.23162 | Run It + What Failed](https://www.kaggle.com/code/asteriospanoras/qcc-28-23162-what-we-tried-what-failed-and-why)
needs is now in this one dataset, so it is the only dataset input that notebook uses.
(Earlier builds held the 28.23162, 28.2344 and 28.23498 sets; the 28.23498 zip stays in this folder as history. Since 19 November the current set is the 28.23837 one below.)

* **`frontier/qcc_31_69054_submission.zip`**: the `submission.zip` of Almond Labs' **31.69054** public notebook (our submission of exactly these bytes scored **31.69052**): invsqrt `be4ce1be`, DQI `8e0837e5`, chemistry `3f95076d`, built on the circuits of team ThemBones. Other authors' public Apache-2.0 work, credited in `frontier/licenses/`; use the bytes unchanged.
* **`frontier/qcc_31_68159_submission.zip`**: the `submission.zip` of the **31.68159** public board portfolio: team ThemBones' (Danish Ali) invsqrt `c639a045` (39 qubits) and DQI `859ff092` (901 qubits), and almondlabs' chemistry `c0adaff6` (405 qubits). Our own submission of exactly these bytes scored **31.68159** on the board. All of it is other authors' public Apache-2.0 work, credited in `frontier/licenses/`. Use the bytes unchanged.
* **`frontier/qcc_28_23837_submission.zip`** and **`frontier/qcc_28_23498_submission.zip`**: the two previous sets (28.23837 and 28.23498), kept as history.
* **`frontier/receipt.json`**: SHA-256 of every file in the zip and the public run costs (the notebook runs the official verifiers on these bytes).
* **`frontier/licenses/`**: the Apache-2.0 licences and notices of the file set (keep them with any copy).
* **`public_manifest.csv`**: manwithacat's manifest of the public circuits (task, hash, author, notebook, release date, local score, chemistry numbers), with his licence evidence.

## What's new in v2

* **`contributions/`: our own public results**, each with what it is, the exact gain, how it was verified (official
  verifier receipts, exhaustive simulation), the first public notebook version and the credits of the base file:

| Contribution | File | Gain | First public |
|---|---|---|---|
| invsqrt: splice of public 62-qubit circuits | `9c708f7b9abc` | -0.1964 % task cost | [lb-25-367-verified-portfolio-dqi-readout-fix](https://www.kaggle.com/code/asteriospanoras/lb-25-367-verified-portfolio-dqi-readout-fix) v4 |
| invsqrt: dead-write fix (CCX -> HMR + CZ) | `e46d90c36d1b` | -0.0584 % task cost | [qcc-27-30-public-frontier-free-cz-fix-in-invsq](https://www.kaggle.com/code/asteriospanoras/qcc-27-30-public-frontier-free-cz-fix-in-invsq) v5 |
| DQI: readout-window transplant | `245527f68413` | 48 fewer Toffolis per shot | [lb-25-367-verified-portfolio-dqi-readout-fix](https://www.kaggle.com/code/asteriospanoras/lb-25-367-verified-portfolio-dqi-readout-fix) v1 |
| chemistry: W/H2_I refit at fixed words | `2913ca130f71` | lambda_eff -4.24e-04 (-0.00090 % task cost) | [qcc-27-3122-frontier-finer-chemistry-refit](https://www.kaggle.com/code/asteriospanoras/qcc-27-3122-frontier-finer-chemistry-refit) v2 |
| chemistry: W/H2_I refit at fixed words | `54bc3e71807e` | lambda_eff -3.14e-05 (-0.00007 % task cost) | [qcc-27-3122-frontier-finer-chemistry-refit](https://www.kaggle.com/code/asteriospanoras/qcc-27-3122-frontier-finer-chemistry-refit) v4 |
| chemistry: W/H2_I refit at fixed words | `5a75386681c8` | lambda_eff -1.45e-05 (-0.00003 % task cost) | [qcc-27-3122-frontier-finer-chemistry-refit](https://www.kaggle.com/code/asteriospanoras/qcc-27-3122-frontier-finer-chemistry-refit) v5 |

* **`tools/refit/`**: our numpy DF-THC weight refit (generalised reduced gradient, a port of prvsiyan's
  `refit_grg.py`): `python -m refit run --start NPZ --minutes M --out DIR` lowers lambda_eff at fixed angle words.
  It reads the competition verifier from `/kaggle/input` (the verifier is Competition Data and is not included).
* **`tools/qccscope/`**: our circuit diagnosis library (parser, cost models and exchange rates, liveness, motif
  detectors, sampled value scan, markdown report): `python -m qccscope report FILE --task invsqrt`.
* **`tools/atlas_io.py`**: find and read atlas files from any notebook (`A.local_path(sha12)`, `A.contribution(name)`,
  `A.to_kmb(kmx, out)` with the competition's kickmix).
* **121 more public files** (60 included, 26 new factorizations, 29 new families) from public
  notebook outputs published since 12 Nov, found by a hash scan of the downloaded outputs; `contributions/receipts/`
  with the official-verifier receipts of our public notebook versions.
* Every v1 file is still here at the same path; v1 rows keep their values (only source lists and receipts grew).

## At a glance

| Task | Distinct files listed | Included here | What is included |
|---|---:|---:|---|
| invsqrt | 65 circuits | 58 | readable `.kmx` text |
| chemistry (dfthcsos) | 1,417 loaders + 298 factorizations in 367 families | 1,372 + 298 (325 complete families) | `.kmx` text, `.npz` |
| dqi | 60 circuits | 0 | metadata only (each file is very large) |

Collected from 155 public notebooks and 3 public datasets by
12 scan run(s). 19 files or families carry an official-verifier result from our own submissions.

## Use it in a notebook

Add this dataset (and the competition data, for kickmix and the verifiers) to your notebook, then:

```python
import glob, os, sys, numpy as np
ATLAS = next(os.path.dirname(p) for p in glob.glob("/kaggle/input/**/circuits.csv", recursive=True)
             if os.path.isdir(os.path.join(os.path.dirname(p), "tools", "refit")))
sys.path.insert(0, os.path.join(ATLAS, "tools"))
import atlas_io as A, kmsim                       # file lookup + exact invsqrt simulator
from refit import chemeval                        # chemistry metrics with the verifier's math
inv = A.local_path("e46d90c36d1b")                # invsqrt with our dead-write fix (kmx text)
print(kmsim.check(inv, np.arange(1, 4097, dtype=np.int64))[0])
A.to_kmb(inv, "/kaggle/working/invsqrt.kmb")      # kmx -> kmb with the competition's kickmix
chemeval.setup(); print(chemeval.evaluate_npz(A.local_path("5a75386681c8"))["lambda_eff"])
```

Refit a chemistry table for 20 minutes (writes `submission.npz` and `refit_report.json`), then verify officially:

```python
import subprocess
subprocess.run([sys.executable, "-m", "refit", "run", "--start", A.local_path("5a75386681c8"), "--minutes", "20",
                "--out", "/kaggle/working/refit"], cwd=os.path.join(ATLAS, "tools"), check=True)
```

## Why this dataset

* **One table of the public landscape.** Who published which circuit, how many notebooks re-use it, its qubits and
  static Toffoli count: filter, sort and plot the frontier in two lines of pandas.
* **Circuits you can read.** The competition's `.kmb` files are binary. The `.kmx` text here is the same circuit,
  one op per line (`CCX q3 q7 q12`), ready for `grep`, diffing, and your own analysis.
* **Tools that run anywhere.** `tools/kmsim.py` simulates the invsqrt task exactly with numpy; on circuit
  `9c708f7b9abc` its worst error over tolerance (0.9993237694056958) equals the official verifier's.
* **Verified results you can build on.** Our public gains with recipes, receipts and the code that made them.
* **Credit where it is due.** Every row names a public source and its author and lists every other source that holds
  the identical bytes.

## Files

| Path | What it is |
|---|---|
| `circuits.csv` | One row per distinct file (circuit or chemistry factorization) found in public sources, deduplicated by SHA-256 prefix. 1,840 rows. |
| `families.csv` | One row per distinct chemistry family (a set of angle_k loaders plus its factorization). 367 rows. |
| `sources.csv` | One row per scanned public notebook, dataset or competition data folder, with its licence. 158 rows. |
| `kmx/invsqrt/<sha12>.kmx` | invsqrt circuits as kickmix text. 58 files, 32.6 MB. |
| `kmx/chemistry/loaders/<sha12>.kmx` | Chemistry angle loaders as kickmix text, each stored once. 1,372 files, 82.7 MB. |
| `factorizations/<sha12>.npz` | Chemistry factorizations (`submission.npz`), byte for byte. 298 files, 388.0 MB. |
| `contributions/` | Our own public results: `README.md` (overview), `index.json` (the same as data), `invsqrt/` (splice `9c708f7b9abc`, dead-write fix `e46d90c36d1b`: README + JSON recipe), `dqi/` (readout-window transplant `245527f68413`: README + JSON recipe), `chemistry_refits/` (README + `refits.csv` with lambda_eff, error_1, error_2, E_gap of our three refits), `receipts/` (official-verifier receipts of our public notebook versions + `receipts.csv`). 116 kB. |
| `tools/` | Apache-2.0 Python tools and their tests; see `tools/README.md`. |
| `tools/refit/` | Chemistry weight refit toolkit (chemeval, model, grg, grg2, al, CLI, tests, README). |
| `tools/qccscope/` | Circuit diagnosis library and CLI (kmx, cost, liveness, structure, values, motifs, report, tests, README). |
| `tools/atlas_io.py` | Find and read atlas files from a notebook; kmx -> kmb with the competition's kickmix. |
| `tools/build/` | The scripts that built this dataset (`build_atlas.py`, `atlas_docs.py`, `build_contrib.py`, `scan_local.py`, `kmxstats.py`). |
| `frontier/` | `qcc_28_23837_submission.zip` (the 28.23837 public board file set, 50 MB) and `qcc_28_23498_submission.zip` (the previous set), `receipt.json` (hashes + official verifier results), `licenses/` (Apache-2.0 notices of the file set). |
| `public_manifest.csv` | One row per public circuit (444 rows): task, sha256, qubits, author, source notebook, release date, local score, chemistry lambda_eff / T / Q, licence evidence. |
| `cover.png` | Cover image: qubits against static Toffoli count of every measured public circuit. |

Chemistry loaders are shared between many families, so they are stored once, by hash. To get the folder of one
family (angle_k_*.kmx plus submission.npz), run `python tools/atlas_family.py FAMILY_ID OUTDIR`.

## More quick starts

**1. Load the table and look at the invsqrt frontier**

```python
import pandas as pd
c = pd.read_csv(f"{ATLAS}/circuits.csv")
inv = c[(c.task == "invsqrt") & c.qubits.notna()]
print(inv.sort_values(["toffoli_static", "qubits"])[["sha12", "qubits", "toffoli_static", "author", "n_sources"]].head(10))
print(c.groupby(["task", "file_type"]).included.agg(["size", "sum"]))
```

**2. Simulate an invsqrt circuit with kmsim (no kickmix needed)**

```python
report, sim = kmsim.check(f"{ATLAS}/kmx/invsqrt/6c6a734dbcb6.kmx", np.arange(1, 4097, dtype=np.int64))
print(report)   # worst_ratio < 1 on these x, restored input, clean scratch, mean Toffolis
```

or from a shell: `python tools/kmsim.py kmx/invsqrt/6c6a734dbcb6.kmx --xmax 4096` (use `--xmax 3133452` for every input; minutes).

**3. Rebuild and check one chemistry family**

```python
import subprocess
fam = pd.read_csv(f"{ATLAS}/families.csv")
print(fam[fam.complete_in_atlas].sort_values("toffoli_static_sum").head())
subprocess.run([sys.executable, f"{ATLAS}/tools/atlas_family.py", "alexchilton__24-94-lb-verified-three-task-portfolio__e9cffb841c4b", "/kaggle/working/fam"], check=True)
subprocess.run([sys.executable, f"{ATLAS}/tools/loader_check.py", "/kaggle/working/fam"], check=True)
```

`loader_check.py` emulates the chemistry loader contract locally (clean workspace, unchanged selection, no phase,
forward and reverse word blocks); a PASS is a local check, not an official score.

**4. Diagnose a circuit with qccscope**

```python
from qccscope import report
print(report.render(report.analyse(f"{ATLAS}/kmx/invsqrt/6c6a734dbcb6.kmx", "invsqrt", lanes=256)))
```

## Column dictionary

### circuits.csv

| Column | Type | Meaning |
|---|---|---|
| `task` | string | Competition task: invsqrt, dqi or chemistry (the dfthcsos task). |
| `file_type` | string | circuit (a kickmix .kmb circuit) or factorization (a chemistry family's submission.npz). |
| `file_name` | string | File name in the source, e.g. invsqrt.kmb, dqi.kmb, angle_k_3.kmb or submission.npz. |
| `angle_k` | integer | Chemistry loaders only: the k of angle_k_<k>.kmb (loader position in its family). Empty otherwise. |
| `sha12` | string | First 12 hex characters of the SHA-256 of the file bytes as published (the row key; files are deduplicated by it). |
| `sha256` | string | Full SHA-256 when known (from our official-verifier receipts, or computed from factorization bytes). Empty when unknown. |
| `qubits` | integer | Number of qubits of the circuit, read by kickmix in the scan. Empty when not measured. |
| `toffoli_static` | integer | Static count of Toffoli-like ops (CCX, CCZ, CSWAP) in the file, from kickmix operation statistics in the scan. Not the verifier's expected count. Empty when not measured. |
| `ops` | integer | Number of operations in the circuit, from the scan. Empty when not measured. |
| `metrics_status` | string | ok (from kickmix in a Kaggle scan), ok (counted from the kmx text) for files added in v2, not a circuit (factorizations), or why qubits/toffoli_static/ops are empty. |
| `family_ids` | string | Chemistry only: the family_id(s) in families.csv that contain this file (one file can be shared by several families), separated by ';'. |
| `first_source_type` | string | notebook, dataset or competition: the kind of the first source (see first_source_ref). |
| `first_source_ref` | string | Kaggle owner/slug of one public source that holds the file (the competition if it is official data, else a notebook, else a dataset; the first in scan order). Read it as 'found in': it is not necessarily the author or the first publication (see credits and contributions/). |
| `first_source_url` | string | Kaggle URL of first_source_ref. |
| `first_source_path` | string | Where the file sits inside that source's output (archive:member for zip files). |
| `author` | string | Kaggle user name of the owner of first_source_ref. |
| `author_url` | string | Kaggle profile URL of author. |
| `credited_notebook_url` | string | When the first source is the aggregator dataset manwithacat/vqcc-apache-public-circuits: the original notebook it credits for this circuit or family. Empty otherwise. |
| `credited_author` | string | Display name of the author that manwithacat/vqcc-apache-public-circuits credits (see credited_notebook_url). |
| `n_sources` | integer | Number of distinct public sources (notebooks, datasets) whose output holds the identical file. |
| `all_sources` | string | All those sources as owner/slug, separated by ';', first source first. |
| `first_seen_scan` | string | Our scan run that first recorded the file: a Kaggle scan notebook (v1, with kickmix) or atlas-v2-output-scan-<date> (v2 hash scan of downloaded public outputs, no kickmix). |
| `first_seen_date` | string | UTC date of that scan run's output (v2: the date the public outputs were downloaded). |
| `licence` | string | Licence of the source we redistribute the file under (licence_source), lower-case Kaggle licence name; competition-data for official files. |
| `licence_basis` | string | How the licence was established (dataset metadata read with the Kaggle CLI, a recorded notebook footer, or the Kaggle default for public notebooks). |
| `licence_source` | string | The source whose licence applies to the copy in this dataset (normally first_source_ref). |
| `included` | boolean | True when a copy of the file is in this dataset (at included_path). |
| `included_path` | string | Path of the copy in this dataset: kmx/invsqrt/<sha12>.kmx, kmx/chemistry/loaders/<sha12>.kmx or factorizations/<sha12>.npz. |
| `exclusion_reason` | string | Why the file is metadata only (empty when included). Files found only by the v2 hash scan have no kmx text unless one was exported earlier; their binary is at the source. |
| `verified_status` | string | PASS/FAIL from the official verifier in one of our own submission receipts, when this exact file (by full SHA-256) was scored there. invsqrt and dqi only. |
| `verified_score` | number | Task score from that official verifier run (lower is better). |
| `verified_toffoli_count` | number | Expected Toffoli count reported by that official verifier run. |
| `verified_receipts` | string | Which of our receipts scored this file (receipt id and notebook name), separated by ';'; the receipts are in contributions/receipts/. |

### families.csv

| Column | Type | Meaning |
|---|---|---|
| `family_id` | string | Family key: <owner>__<slug>__<factorization sha12> of the first source holding this exact set of files ('set-<hash>' when there is no single factorization). |
| `first_source_type` | string | notebook, dataset or competition. |
| `first_source_ref` | string | Kaggle owner/slug of the first source of the family (same rule as circuits.csv). |
| `first_source_url` | string | Kaggle URL of first_source_ref. |
| `first_source_path` | string | Folder of the family inside that source's output (or inside its submission archive). |
| `author` | string | Kaggle user name of the owner of first_source_ref. |
| `credited_notebook_url` | string | Original notebook credited by manwithacat/vqcc-apache-public-circuits when that dataset is the first source. |
| `credited_author` | string | Display name credited by manwithacat/vqcc-apache-public-circuits. |
| `npz_sha12` | string | sha12 of the family's factorization (submission.npz). |
| `n_loaders` | integer | Number of angle_k loader circuits in the family. |
| `angle_ks` | string | The loader indices k present, separated by ';'. |
| `loader_sha12s` | string | k:sha12 for every loader, separated by ';' (look the files up in circuits.csv). |
| `qubits_max` | integer | Largest qubit count over the loaders (from the scan). Empty if any loader was not measured. |
| `toffoli_static_sum` | integer | Sum of the loaders' static Toffoli-like counts (from the scan). Not the verifier's cost. Empty if any loader was not measured. |
| `ops_sum` | integer | Sum of the loaders' op counts. Empty if any loader was not measured. |
| `n_sources` | integer | Number of distinct sources holding this exact family. |
| `all_sources` | string | Those sources as owner/slug, separated by ';'. |
| `first_seen_scan` | string | Our scan run that first recorded the family. |
| `loaders_included` | integer | How many of the family's loaders are in this dataset. |
| `factorization_included` | boolean | True when the family's submission.npz is in this dataset. |
| `complete_in_atlas` | boolean | True when every loader and the factorization are in this dataset (tools/atlas_family.py can rebuild the folder). |
| `verified_status` | string | PASS/FAIL of the official chemistry verifier in one of our receipts, when it scored exactly this family. |
| `verified_score` | number | Chemistry task score from that run (lower is better). |
| `verified_toffoli_count` | number | Toffoli count reported by that run. |
| `verified_lambda_eff` | number | lambda_eff reported by that run. |
| `verified_num_qubits` | integer | Qubit count reported by that run. |
| `verified_receipts` | string | Which of our receipts scored this family. |

### sources.csv

| Column | Type | Meaning |
|---|---|---|
| `source_ref` | string | Kaggle owner/slug (competition:<slug> for the competition's own data). |
| `source_type` | string | notebook, dataset or competition. |
| `owner` | string | Kaggle user name of the owner. |
| `slug` | string | Kaggle slug of the notebook or dataset. |
| `url` | string | Kaggle URL. |
| `licence` | string | Licence (lower-case Kaggle name). |
| `licence_basis` | string | How the licence was established. |
| `scans` | string | Our scan runs that read this source, separated by ';'. |
| `distinct_files` | integer | Distinct circuit/factorization files found in this source. |
| `first_source_of` | integer | Rows of circuits.csv credited to this source. |
| `first_source_of_included` | integer | Of those, how many are included in this dataset. |

Empty cells mean "unknown or not applicable", never zero.

## Provenance and collection method

1. **Sources.** The list of public notebooks of the competition that publish circuit files, plus the public datasets
   that hold circuits, was attached read-only as inputs to our private scan notebooks on Kaggle
   (atlas-scan, atlas-scan-2, atlas-scan-3, atlas-scan-4, atlas-scan-5, atlas-scan-6, atlas-scan-7, atlas-scan-8, atlas-v2-output-scan-2026-11-11, atlas-v2-output-scan-2026-11-12, atlas-v2-output-scan-2026-11-13, atlas-v2-output-scan-2026-11-14). Nothing from a source was executed.
2. **Scan.** Each scan walks the attached inputs and opens every `*.kmb`, `*.kmb.xz`, `*.npz` and every `.kmb`/`.npz`
   inside `.zip` archives. A file is classified by name (`invsqrt*`, `dqi*`, `angle_k_*`, `*.npz`), hashed with
   SHA-256, and loaded once per distinct hash with the competition's own `kickmix` (qubits, Toffoli-like count,
   op count); invsqrt and chemistry circuits are written out as `.kmx` text with kickmix.
3. **Merge (this dataset).** `tools/build/build_atlas.py` merges all scan runs, deduplicates by hash, picks the
   first source (competition data, then notebooks, then datasets; ties in scan order), groups chemistry files into
   families (files that sit in one folder or archive of one source, keyed by their exact set of hashes), applies
   the licence rule below and copies the allowed files. It is deterministic and re-run when new scan runs arrive.
4. **v2 hash scan.** Public notebook outputs published after the v1 scans were downloaded with the read-only
   `kaggle kernels output` command (and our own public notebook outputs) and hashed by `tools/build/scan_local.py`
   with the same file rules, without kickmix. Rows found only this way keep the v1 conventions; their
   qubits/toffoli_static/ops come from a kmx text exported earlier with kickmix when we hold one (`kmxstats.py`; it
   reproduces the kickmix counts of 204 v1 circuits exactly), else they are empty. Appended scans never change the
   first source, family id or metrics of a file found in v1. Files under `verifiers/` or `kickmix/` folders, and files
   identical to competition data, are never recorded.
5. **Verification results** come only from the official verifier output in our own receipts
   (`verified_*` columns, `contributions/receipts/`); every other number comes from the scans.
6. **Credits** for files that we found only in the aggregator dataset manwithacat/vqcc-apache-public-circuits are
   copied from its manifest (names and links only).

Scan runs used for this version:

| Scan run | Rows | Output date (UTC) |
|---|---:|---|
| atlas-scan | 5,672 | 2026-11-12 |
| atlas-scan-2 | 316 | 2026-11-12 |
| atlas-scan-3 | 321 | 2026-11-12 |
| atlas-scan-4 | 472 | 2026-11-12 |
| atlas-scan-5 | 368 | 2026-11-12 |
| atlas-scan-6 | 440 | 2026-11-12 |
| atlas-scan-7 | 347 | 2026-11-12 |
| atlas-scan-8 | 307 | 2026-11-12 |
| atlas-v2-output-scan-2026-11-11 | 36 | 2026-11-11 |
| atlas-v2-output-scan-2026-11-12 | 466 | 2026-11-12 |
| atlas-v2-output-scan-2026-11-13 | 245 | 2026-11-13 |
| atlas-v2-output-scan-2026-11-14 | 523 | 2026-11-14 |

## Licences

This dataset is released under **Apache 2.0**. A file is copied here only when a source that holds it allows
redistribution:

| Source type | Licence | Sources |
|---|---|---:|
| dataset | apache-2.0 | 2 |
| dataset | cc0-1.0 | 1 |
| notebook | apache-2.0 | 155 |

* **Public notebooks.** Kaggle releases public notebooks and their outputs under Apache 2.0 by default; we did not
  check each notebook page, so `licence_basis` says so (or names the recorded footer evidence where we have it).
  If you are an author and your notebook uses another licence, tell us and the file will be removed.
* **Datasets.** Licence read with `kaggle datasets metadata` (Apache 2.0 or CC0 for all scanned datasets).
* **Competition data** (the official sample files) is listed for reference but never copied.
* **DQI circuits** are listed but not copied (each is hundreds of MB as text); follow `first_source_url`.

Files that are metadata only, and why:

| Reason | Files |
|---|---:|
| DQI circuits are too large for this dataset: metadata only, binary at the source | 60 |
| no kmx text: found only by a v2 hash scan (no kickmix); the binary is at the source | 52 |

## Credits

Thank you to everyone who published their circuits. Every included file is credited in `circuits.csv`; by author:

| Kaggle user | Source(s) of included files | Included files |
|---|---|---|
| [adilshamim8](https://www.kaggle.com/adilshamim8) | [google-quantum-ai-101](https://www.kaggle.com/code/adilshamim8/google-quantum-ai-101) | 13 |
| [ahmedberatozer](https://www.kaggle.com/ahmedberatozer) | [quantum-ai-df-thc-group-compression](https://www.kaggle.com/code/ahmedberatozer/quantum-ai-df-thc-group-compression) | 17 |
| [ahoirg](https://www.kaggle.com/ahoirg) | [qcc-reproducible-circuit-portfolio](https://www.kaggle.com/code/ahoirg/qcc-reproducible-circuit-portfolio), [qcc-submit-verify-and-package](https://www.kaggle.com/code/ahoirg/qcc-submit-verify-and-package) | 18 |
| [aiokajima](https://www.kaggle.com/aiokajima) | [quantum-syed-own-reproduction-v3-public](https://www.kaggle.com/code/aiokajima/quantum-syed-own-reproduction-v3-public) | 2 |
| [alexahern](https://www.kaggle.com/alexahern) | [vqcc-v45-frontier-25-09-local-21-63-65-22-11-20](https://www.kaggle.com/code/alexahern/vqcc-v45-frontier-25-09-local-21-63-65-22-11-20) | 2 |
| [alexchilton](https://www.kaggle.com/alexchilton) | [24-94-lb-verified-three-task-portfolio](https://www.kaggle.com/code/alexchilton/24-94-lb-verified-three-task-portfolio) | 18 |
| [anazemcev](https://www.kaggle.com/anazemcev) | [quantum-circuits-881q-paired-dqi-r6-df-thc](https://www.kaggle.com/code/anazemcev/quantum-circuits-881q-paired-dqi-r6-df-thc), [quantum-circuits-signed-digit-memory](https://www.kaggle.com/code/anazemcev/quantum-circuits-signed-digit-memory), [quantum-circuits-source-exact-compilation](https://www.kaggle.com/code/anazemcev/quantum-circuits-source-exact-compilation), [quantum-circuits-thc-joint-norm-881q-dqi](https://www.kaggle.com/code/anazemcev/quantum-circuits-thc-joint-norm-881q-dqi) | 81 |
| [anglolodorf](https://www.kaggle.com/anglolodorf) | [qcc-agentic-qwen-sota-portfolio](https://www.kaggle.com/code/anglolodorf/qcc-agentic-qwen-sota-portfolio) | 23 |
| [apihpih](https://www.kaggle.com/apihpih) | [qcc-baseline-copy-of-yoyobar-portfolio-lb-24-94](https://www.kaggle.com/code/apihpih/qcc-baseline-copy-of-yoyobar-portfolio-lb-24-94) | 2 |
| [apogean](https://www.kaggle.com/apogean) | [vqcc-verified-portfolio-reproducible-assembly](https://www.kaggle.com/code/apogean/vqcc-verified-portfolio-reproducible-assembly) | 16 |
| [arizalfirdaus123](https://www.kaggle.com/arizalfirdaus123) | [vqcc-50-688-d-df-thc-valley-refit-audit](https://www.kaggle.com/code/arizalfirdaus123/vqcc-50-688-d-df-thc-valley-refit-audit), [vqcc-circuit-weight-saturation-audit](https://www.kaggle.com/code/arizalfirdaus123/vqcc-circuit-weight-saturation-audit) | 2 |
| [asteriospanoras](https://www.kaggle.com/asteriospanoras) | [qcc-27-30-public-frontier-free-cz-fix-in-invsq](https://www.kaggle.com/code/asteriospanoras/qcc-27-30-public-frontier-free-cz-fix-in-invsq), [qcc-27-3122-frontier-finer-chemistry-refit](https://www.kaggle.com/code/asteriospanoras/qcc-27-3122-frontier-finer-chemistry-refit) | 5 |
| [atakanaldemir](https://www.kaggle.com/atakanaldemir) | [qcc-early-measurement-and-domain-aware-inverse](https://www.kaggle.com/code/atakanaldemir/qcc-early-measurement-and-domain-aware-inverse), [qcc-gap-3-residue-repair-and-c43-native-compiler](https://www.kaggle.com/code/atakanaldemir/qcc-gap-3-residue-repair-and-c43-native-compiler), [qcc-shared-products-and-controlled-refits](https://www.kaggle.com/code/atakanaldemir/qcc-shared-products-and-controlled-refits), [qcc-terminal-readout-and-phase-folds](https://www.kaggle.com/code/atakanaldemir/qcc-terminal-readout-and-phase-folds), [quantum-circuits-iso-gap-dqi-h5](https://www.kaggle.com/code/atakanaldemir/quantum-circuits-iso-gap-dqi-h5) | 48 |
| [auriclee](https://www.kaggle.com/auriclee) | [25-23800-one-small-step](https://www.kaggle.com/code/auriclee/25-23800-one-small-step) | 3 |
| [avazaku](https://www.kaggle.com/avazaku) | [c60-gauge-descent-full-xor-qrom](https://www.kaggle.com/code/avazaku/c60-gauge-descent-full-xor-qrom), [epigraph-rank-scales-889-qubit-dqi](https://www.kaggle.com/code/avazaku/epigraph-rank-scales-889-qubit-dqi), [free-gap-sqp-889-qubit-dqi](https://www.kaggle.com/code/avazaku/free-gap-sqp-889-qubit-dqi), [probe-ranked-jacobi-889-qubit-dqi](https://www.kaggle.com/code/avazaku/probe-ranked-jacobi-889-qubit-dqi), [quantum-circuits-7-bit-bounds](https://www.kaggle.com/code/avazaku/quantum-circuits-7-bit-bounds) | 51 |
| [ayodejiibrahimlateef](https://www.kaggle.com/ayodejiibrahimlateef) | [vqcc-24-56308-local](https://www.kaggle.com/code/ayodejiibrahimlateef/vqcc-24-56308-local) | 17 |
| [busyaprime](https://www.kaggle.com/busyaprime) | [lb-25-33133-grimoire-33-every-gate-a-pixel](https://www.kaggle.com/code/busyaprime/lb-25-33133-grimoire-33-every-gate-a-pixel) | 1 |
| [chetanamachireddy](https://www.kaggle.com/chetanamachireddy) | [quantum-circuit-compilation-from-source](https://www.kaggle.com/code/chetanamachireddy/quantum-circuit-compilation-from-source) | 2 |
| [clarelaurent](https://www.kaggle.com/clarelaurent) | [observatory-three-audited-circuit-studies](https://www.kaggle.com/code/clarelaurent/observatory-three-audited-circuit-studies) | 15 |
| [dedquoc](https://www.kaggle.com/dedquoc) | [quantum-circuit-synthesis-loop](https://www.kaggle.com/code/dedquoc/quantum-circuit-synthesis-loop) | 1 |
| [dmitriigluzdov](https://www.kaggle.com/dmitriigluzdov) | [quantum-circuit-compilation-from-source](https://www.kaggle.com/code/dmitriigluzdov/quantum-circuit-compilation-from-source) | 1 |
| [dmitrybatow](https://www.kaggle.com/dmitrybatow) | [qcc-v27-frontier-live-assembly](https://www.kaggle.com/code/dmitrybatow/qcc-v27-frontier-live-assembly) | 1 |
| [farhanazahra](https://www.kaggle.com/farhanazahra) | [quantum-quake-chemistry-gauge](https://www.kaggle.com/code/farhanazahra/quantum-quake-chemistry-gauge) | 1 |
| [gengsr](https://www.kaggle.com/gengsr) | [lb-25-2268-shifter-46-own-chemistry-loaders](https://www.kaggle.com/code/gengsr/lb-25-2268-shifter-46-own-chemistry-loaders) | 16 |
| [guruprasaathas111](https://www.kaggle.com/guruprasaathas111) | [quantum-circuit-visualizer-diagnostic-guide-0](https://www.kaggle.com/code/guruprasaathas111/quantum-circuit-visualizer-diagnostic-guide-0) | 2 |
| [heliosli](https://www.kaggle.com/heliosli) | [quantum-ai-v1](https://www.kaggle.com/code/heliosli/quantum-ai-v1), [the-dataset-is-public-now-enjoy](https://www.kaggle.com/code/heliosli/the-dataset-is-public-now-enjoy) | 15 |
| [hypery11](https://www.kaggle.com/hypery11) | [invsqrt-prototype-packaged-submission](https://www.kaggle.com/code/hypery11/invsqrt-prototype-packaged-submission) | 1 |
| [ibillxia](https://www.kaggle.com/ibillxia) | [qcc-25-23789-v104-invsqrt-dqi-marculera-chem](https://www.kaggle.com/code/ibillxia/qcc-25-23789-v104-invsqrt-dqi-marculera-chem) | 1 |
| [isabe11am00re](https://www.kaggle.com/isabe11am00re) | [qcc-v47-submission](https://www.kaggle.com/code/isabe11am00re/qcc-v47-submission), [qcc-v49-submission](https://www.kaggle.com/code/isabe11am00re/qcc-v49-submission), [qcc-v58x-submission](https://www.kaggle.com/code/isabe11am00re/qcc-v58x-submission), [qcc-v65wqq-submission](https://www.kaggle.com/code/isabe11am00re/qcc-v65wqq-submission), [qcc-v66s33w-submission](https://www.kaggle.com/code/isabe11am00re/qcc-v66s33w-submission) | 52 |
| [jakomina](https://www.kaggle.com/jakomina) | [kickmix-v1](https://www.kaggle.com/code/jakomina/kickmix-v1) | 1 |
| [kamalkadakara](https://www.kaggle.com/kamalkadakara) | [gq26-q2-public-25137](https://www.kaggle.com/code/kamalkadakara/gq26-q2-public-25137) | 2 |
| [kawh1111](https://www.kaggle.com/kawh1111) | [qcomp-harvest-2729](https://www.kaggle.com/code/kawh1111/qcomp-harvest-2729) | 1 |
| [kirderf](https://www.kaggle.com/kirderf) | [vqcc-portfolio-2711-reproduced](https://www.kaggle.com/code/kirderf/vqcc-portfolio-2711-reproduced) | 1 |
| [kirilltym](https://www.kaggle.com/kirilltym) | [quantum-circuits-conditional-uncompute-audit](https://www.kaggle.com/code/kirilltym/quantum-circuits-conditional-uncompute-audit), [quantum-circuits-exact-gauge-5-word-qrom](https://www.kaggle.com/code/kirilltym/quantum-circuits-exact-gauge-5-word-qrom), [quantum-circuits-four-loaders-eight-toffolis](https://www.kaggle.com/code/kirilltym/quantum-circuits-four-loaders-eight-toffolis) | 11 |
| [koushikkumardinda](https://www.kaggle.com/koushikkumardinda) | [verifiable-quantum-circuit-compilation](https://www.kaggle.com/code/koushikkumardinda/verifiable-quantum-circuit-compilation) | 1 |
| [kozykappa](https://www.kaggle.com/kozykappa) | [google-quantum-ai-verifiable-quantum-circuit-comp](https://www.kaggle.com/code/kozykappa/google-quantum-ai-verifiable-quantum-circuit-comp), [quantum-ai-reproducible-verified-portfolio](https://www.kaggle.com/code/kozykappa/quantum-ai-reproducible-verified-portfolio), [quantum-circuits-sparse-sos-factors-and-circuit](https://www.kaggle.com/code/kozykappa/quantum-circuits-sparse-sos-factors-and-circuit) | 52 |
| [leotang09](https://www.kaggle.com/leotang09) | [vqcc-t7421-submission](https://www.kaggle.com/code/leotang09/vqcc-t7421-submission) | 1 |
| [lightningv08](https://www.kaggle.com/lightningv08) | [bezout-schur-5-word-qrom](https://www.kaggle.com/code/lightningv08/bezout-schur-5-word-qrom) | 17 |
| [liuzewen123](https://www.kaggle.com/liuzewen123) | [qcc-three-task-portfolio-v1](https://www.kaggle.com/code/liuzewen123/qcc-three-task-portfolio-v1) | 1 |
| [magmacot](https://www.kaggle.com/magmacot) | [quantum-circuits-clean-workspace-reuse](https://www.kaggle.com/code/magmacot/quantum-circuits-clean-workspace-reuse) | 17 |
| [malavika2003nair](https://www.kaggle.com/malavika2003nair) | [quantum-7](https://www.kaggle.com/code/malavika2003nair/quantum-7) | 1 |
| [manwithacat](https://www.kaggle.com/manwithacat) | [vqcc-apache-public-circuits](https://www.kaggle.com/datasets/manwithacat/vqcc-apache-public-circuits), [vqcc-hedge-wizardry-notebook](https://www.kaggle.com/code/manwithacat/vqcc-hedge-wizardry-notebook), [vqcc-quantum-voodoo](https://www.kaggle.com/code/manwithacat/vqcc-quantum-voodoo) | 793 |
| [maoxin123](https://www.kaggle.com/maoxin123) | [lb-24-798-pi-gauge-loaders-refit-chem-weights](https://www.kaggle.com/code/maoxin123/lb-24-798-pi-gauge-loaders-refit-chem-weights), [lb-24-94-chem-weight-refit-on-syed-loaders](https://www.kaggle.com/code/maoxin123/lb-24-94-chem-weight-refit-on-syed-loaders), [lb-25-303-combined-invsqrt-refit-chem](https://www.kaggle.com/code/maoxin123/lb-25-303-combined-invsqrt-refit-chem), [qcc-v25-coded-word-chemistry](https://www.kaggle.com/code/maoxin123/qcc-v25-coded-word-chemistry), [qcc-v27-4038-toffoli-coded-word-chemistry](https://www.kaggle.com/code/maoxin123/qcc-v27-4038-toffoli-coded-word-chemistry) | 37 |
| [marculera](https://www.kaggle.com/marculera) | [df-thc-10x-compact-groups-from-the-hamiltonian](https://www.kaggle.com/code/marculera/df-thc-10x-compact-groups-from-the-hamiltonian), [df-thc-merge-groups-before-dropping-them](https://www.kaggle.com/code/marculera/df-thc-merge-groups-before-dropping-them) | 91 |
| [masonbradleygilhool](https://www.kaggle.com/masonbradleygilhool) | [qcc-floor-portfolio-verified-three-task-submissi](https://www.kaggle.com/code/masonbradleygilhool/qcc-floor-portfolio-verified-three-task-submissi) | 2 |
| [michaelrustad](https://www.kaggle.com/michaelrustad) | [vqcc-r10-merged-group-chemistry-12-87-lb](https://www.kaggle.com/code/michaelrustad/vqcc-r10-merged-group-chemistry-12-87-lb) | 12 |
| [mizeroluckygall](https://www.kaggle.com/mizeroluckygall) | [quantum-circuits-rotation-calibration](https://www.kaggle.com/code/mizeroluckygall/quantum-circuits-rotation-calibration), [quantum-circuits-rotation-calibration-39-char](https://www.kaggle.com/code/mizeroluckygall/quantum-circuits-rotation-calibration-39-char), [quantum-circuits-rotation-margin-calibration](https://www.kaggle.com/code/mizeroluckygall/quantum-circuits-rotation-margin-calibration) | 32 |
| [mos3santos](https://www.kaggle.com/mos3santos) | [quantum-circuits](https://www.kaggle.com/code/mos3santos/quantum-circuits) | 16 |
| [mrmeows](https://www.kaggle.com/mrmeows) | [21-0-circuits-let-s-all-reach-the-plateau](https://www.kaggle.com/code/mrmeows/21-0-circuits-let-s-all-reach-the-plateau), [qcc-14-50-everything-i-learned-open-circuits](https://www.kaggle.com/code/mrmeows/qcc-14-50-everything-i-learned-open-circuits) | 23 |
| [ndaedzomukhuba](https://www.kaggle.com/ndaedzomukhuba) | [quantum-chem-refit](https://www.kaggle.com/code/ndaedzomukhuba/quantum-chem-refit) | 7 |
| [nicks037](https://www.kaggle.com/nicks037) | [submission-zip](https://www.kaggle.com/code/nicks037/submission-zip) | 1 |
| [nursrijan](https://www.kaggle.com/nursrijan) | [qcc-25-2268-verified-sota-portfolio](https://www.kaggle.com/code/nursrijan/qcc-25-2268-verified-sota-portfolio) | 16 |
| [pablodiegoo](https://www.kaggle.com/pablodiegoo) | [google-quantum-compilation-starter-notebook](https://www.kaggle.com/code/pablodiegoo/google-quantum-compilation-starter-notebook) | 1 |
| [phucthaiv02](https://www.kaggle.com/phucthaiv02) | [qcc-verified-portfolio-df-thc-retraining-study](https://www.kaggle.com/code/phucthaiv02/qcc-verified-portfolio-df-thc-retraining-study) | 27 |
| [pramitdas](https://www.kaggle.com/pramitdas) | [qcc-public-frontier-submission-25-218](https://www.kaggle.com/code/pramitdas/qcc-public-frontier-submission-25-218) | 3 |
| [prvsiyan](https://www.kaggle.com/prvsiyan) | [verifier-guided-quantum-circuit-optimization](https://www.kaggle.com/code/prvsiyan/verifier-guided-quantum-circuit-optimization) | 1 |
| [qiuqiuh](https://www.kaggle.com/qiuqiuh) | [qcc-refresh-v65w-sx-sy7-inverse](https://www.kaggle.com/code/qiuqiuh/qcc-refresh-v65w-sx-sy7-inverse) | 17 |
| [ranjeet258](https://www.kaggle.com/ranjeet258) | [qcc-verified-portfolio-improvement](https://www.kaggle.com/code/ranjeet258/qcc-verified-portfolio-improvement) | 12 |
| [rdaccel](https://www.kaggle.com/rdaccel) | [qcc-25-29657-reproduction-busyaprime](https://www.kaggle.com/code/rdaccel/qcc-25-29657-reproduction-busyaprime), [qcc-v58-c40b-reproduction-lb-23-73311-heliosli](https://www.kaggle.com/code/rdaccel/qcc-v58-c40b-reproduction-lb-23-73311-heliosli) | 4 |
| [rudrabhaskar](https://www.kaggle.com/rudrabhaskar) | [highest-public-score-direct-polynomial-phasing](https://www.kaggle.com/code/rudrabhaskar/highest-public-score-direct-polynomial-phasing) | 10 |
| [saddamaditya](https://www.kaggle.com/saddamaditya) | [narrowed-877q-dqi-and-progressive-r10-chemistry](https://www.kaggle.com/code/saddamaditya/narrowed-877q-dqi-and-progressive-r10-chemistry) | 16 |
| [seshurajup](https://www.kaggle.com/seshurajup) | [quantum-circuits-3-tasks-lb-27-2900](https://www.kaggle.com/code/seshurajup/quantum-circuits-3-tasks-lb-27-2900) | 1 |
| [seyitkaangunes](https://www.kaggle.com/seyitkaangunes) | [verified-circuit-quick-wins](https://www.kaggle.com/code/seyitkaangunes/verified-circuit-quick-wins), [verified-portfolio-best-public-circuit-per-task](https://www.kaggle.com/code/seyitkaangunes/verified-portfolio-best-public-circuit-per-task) | 17 |
| [sigmaborov](https://www.kaggle.com/sigmaborov) | [22-85569-lb-exact-gauge-search](https://www.kaggle.com/code/sigmaborov/22-85569-lb-exact-gauge-search) | 2 |
| [somejoint](https://www.kaggle.com/somejoint) | [quantum-circuits-24-65-local-gm-chem-refit](https://www.kaggle.com/code/somejoint/quantum-circuits-24-65-local-gm-chem-refit) | 16 |
| [soukeaizenz](https://www.kaggle.com/soukeaizenz) | [vqcc-from-source-gf2-banked-chemistry](https://www.kaggle.com/code/soukeaizenz/vqcc-from-source-gf2-banked-chemistry) | 2 |
| [syed3000](https://www.kaggle.com/syed3000) | [vqcc-24-43-portfolio](https://www.kaggle.com/code/syed3000/vqcc-24-43-portfolio), [vqcc-own-circuit-portfolio-notebook](https://www.kaggle.com/code/syed3000/vqcc-own-circuit-portfolio-notebook) | 19 |
| [tuannm3812](https://www.kaggle.com/tuannm3812) | [verifiable-quantum-circuit-compilation-portfolio](https://www.kaggle.com/code/tuannm3812/verifiable-quantum-circuit-compilation-portfolio) | 1 |
| [zongaobian](https://www.kaggle.com/zongaobian) | [quantum-circuits-signed-digits-bm-psi-qrom](https://www.kaggle.com/code/zongaobian/quantum-circuits-signed-digits-bm-psi-qrom) | 16 |

Files taken from the aggregator dataset [manwithacat/vqcc-apache-public-circuits](https://www.kaggle.com/datasets/manwithacat/vqcc-apache-public-circuits) are credited there to these original notebooks (also in the `credited_*` columns):

| Author (as credited there) | Original notebook |
|---|---|
| Aamod06 | [the-dataset-is-public-now-enjoy](https://www.kaggle.com/code/aamod06/the-dataset-is-public-now-enjoy) |
| Agniv Banerjee | [quantum-circuits-22-44-local-gm-our-chemistry](https://www.kaggle.com/code/somejoint/quantum-circuits-22-44-local-gm-our-chemistry) |
| Agniv Banerjee | [quantum-circuits-22-67-local-gm-full-xor-chem](https://www.kaggle.com/code/somejoint/quantum-circuits-22-67-local-gm-full-xor-chem) |
| Agniv Banerjee | [quantum-circuits-23-46-local-gm-900-qubit-dqi](https://www.kaggle.com/code/somejoint/quantum-circuits-23-46-local-gm-900-qubit-dqi) |
| Agniv Banerjee | [quantum-circuits-23-65-local-gm-898-qubit-dqi](https://www.kaggle.com/code/somejoint/quantum-circuits-23-65-local-gm-898-qubit-dqi) |
| Agniv Banerjee | [quantum-circuits-23-85-local-gm-892-qubit-dqi](https://www.kaggle.com/code/somejoint/quantum-circuits-23-85-local-gm-892-qubit-dqi) |
| Agniv Banerjee | [qcc-ladder-parts](https://www.kaggle.com/datasets/somejoint/qcc-ladder-parts) |
| Ahmed Berat Özer | [quantum-ai-df-thc-group-compression](https://www.kaggle.com/code/ahmedberatozer/quantum-ai-df-thc-group-compression) |
| Akmal Xodarev (Busya PRIME) | [23-910-local-gm-exact-dqi-rewrites-892-qubits](https://www.kaggle.com/code/busyaprime/23-910-local-gm-exact-dqi-rewrites-892-qubits) |
| Akmal Xodarev (Busya PRIME) | [lb-22-86841-22x-cheaper-than-google-s-circuits](https://www.kaggle.com/code/busyaprime/lb-22-86841-22x-cheaper-than-google-s-circuits) |
| Akmal Xodarev (Busya PRIME) | [lb-24-73387-top-30-qcc-notebooks-re-verified](https://www.kaggle.com/code/busyaprime/lb-24-73387-top-30-qcc-notebooks-re-verified) |
| AlekseiProvorov | [but-some-q-squared-width-lab](https://www.kaggle.com/code/leoprovorov/but-some-q-squared-width-lab) |
| AlekseiProvorov | [full-xor-chemistry-no-borrowed-bits](https://www.kaggle.com/code/leoprovorov/full-xor-chemistry-no-borrowed-bits) |
| AlekseiProvorov | [the-unbearable-lightness-of-quantum-circuits](https://www.kaggle.com/code/leoprovorov/the-unbearable-lightness-of-quantum-circuits) |
| Alex Ahern | [vqcc-v36-portfolio-23-37-local-20-65-61-36-10-07](https://www.kaggle.com/code/alexahern/vqcc-v36-portfolio-23-37-local-20-65-61-36-10-07) |
| alex chilton | [22-57-lb-verified-three-task-portfolio](https://www.kaggle.com/code/alexchilton/22-57-lb-verified-three-task-portfolio) |
| alex chilton | [23-87-lb-verified-three-task-portfolio](https://www.kaggle.com/code/alexchilton/23-87-lb-verified-three-task-portfolio) |
| alex chilton | [24-79-lb-verified-three-task-portfolio](https://www.kaggle.com/code/alexchilton/24-79-lb-verified-three-task-portfolio) |
| Andrew Oscar | [qcc-24-86-fork](https://www.kaggle.com/code/andrewoscar/qcc-24-86-fork) |
| ANGOUAH | [quantum-ai-frontier-v10](https://www.kaggle.com/code/anglolodorf/quantum-ai-frontier-v10) |
| Atakan Aldemir | [qcc-17-product-dqi-reuse-at-892-qubits](https://www.kaggle.com/code/atakanaldemir/qcc-17-product-dqi-reuse-at-892-qubits) |
| Atakan Aldemir | [qcc-gap-3-residue-repair-and-c43-native-compiler](https://www.kaggle.com/code/atakanaldemir/qcc-gap-3-residue-repair-and-c43-native-compiler) |
| Atakan Aldemir | [quantum-circuits-iso-gap-dqi-h5](https://www.kaggle.com/code/atakanaldemir/quantum-circuits-iso-gap-dqi-h5) |
| avazaku | [active-face-sqp-895-qubit-dqi](https://www.kaggle.com/code/avazaku/active-face-sqp-895-qubit-dqi) |
| avazaku | [gauge-prox-sign-copy-qrom](https://www.kaggle.com/code/avazaku/gauge-prox-sign-copy-qrom) |
| avazaku | [google-quantum-ai-r8-block-gauge-5-word-qrom](https://www.kaggle.com/code/avazaku/google-quantum-ai-r8-block-gauge-5-word-qrom) |
| avazaku | [slack-homotopy-897-qubit-dqi](https://www.kaggle.com/code/avazaku/slack-homotopy-897-qubit-dqi) |
| Baidalin Adilzhan [dsmlkz] | [quantumai-improved-public-oct29](https://www.kaggle.com/code/baidalinadilzhan/quantumai-improved-public-oct29) |
| Den Pugovkin | [twelve-bits-fails](https://www.kaggle.com/code/denpugovkin/twelve-bits-fails) |
| Dmitrii Gluzdov | [quantum-circuit-compilation-from-source](https://www.kaggle.com/code/dmitriigluzdov/quantum-circuit-compilation-from-source) |
| Dmitry Abulkhanov | [vqcc-cand-0040-bit-identical-submission-rebuild](https://www.kaggle.com/code/dmitriyab/vqcc-cand-0040-bit-identical-submission-rebuild) |
| Dmitry Abulkhanov | [vqcc-cand-0044-bit-identical-submission-rebuild](https://www.kaggle.com/code/dmitriyab/vqcc-cand-0044-bit-identical-submission-rebuild) |
| Heliosli | [the-dataset-is-now-public-now-enjoy](https://www.kaggle.com/code/heliosli/the-dataset-is-now-public-now-enjoy) |
| Heliosli | [the-dataset-is-public-now-enjoy](https://www.kaggle.com/code/heliosli/the-dataset-is-public-now-enjoy) |
| i want to run gemma 9b | [vqcc-dfthc-soft-word-loaders](https://www.kaggle.com/datasets/iwanttorungemma9b/vqcc-dfthc-soft-word-loaders) |
| i want to run gemma 9b | [vqcc-team-experiments-condensed](https://www.kaggle.com/datasets/iwanttorungemma9b/vqcc-team-experiments-condensed) |
| Isabe11aM00re | [qcc-v47-submission](https://www.kaggle.com/code/isabe11am00re/qcc-v47-submission) |
| Isabe11aM00re | [qcc-v49-submission](https://www.kaggle.com/code/isabe11am00re/qcc-v49-submission) |
| Isabe11aM00re | [qcc-v58x-submission](https://www.kaggle.com/code/isabe11am00re/qcc-v58x-submission) |
| Isabe11aM00re | [qcc-v65wqq-submission](https://www.kaggle.com/code/isabe11am00re/qcc-v65wqq-submission) |
| Isabe11aM00re | [qcc-v66s33w-submission](https://www.kaggle.com/code/isabe11am00re/qcc-v66s33w-submission) |
| Kaliden Aiarys | [quantum-circuit-compilation-public-lb-24-59425](https://www.kaggle.com/code/kalidenaiarys/quantum-circuit-compilation-public-lb-24-59425) |
| kawh1111 | [qcomp-harvest-v32](https://www.kaggle.com/code/kawh1111/qcomp-harvest-v32) |
| Kirill Tymchishin | [quantum-circuits-exact-gauge-5-word-qrom](https://www.kaggle.com/code/kirilltym/quantum-circuits-exact-gauge-5-word-qrom) |
| Kirill Tymchishin | [quantum-circuits-four-loaders-eight-toffolis](https://www.kaggle.com/code/kirilltym/quantum-circuits-four-loaders-eight-toffolis) |
| Kirill Tymchishin | [quantum-circuits-retained-product-audit](https://www.kaggle.com/code/kirilltym/quantum-circuits-retained-product-audit) |
| Kirill Tymchishin | [quantum-compilation-19](https://www.kaggle.com/code/kirilltym/quantum-compilation-19) |
| Kozykorpesh | [lb-21-38884-quantum-ai-q-circuits](https://www.kaggle.com/code/kozykappa/lb-21-38884-quantum-ai-q-circuits) |
| Leo Tang | [vqcc-t7421-submission](https://www.kaggle.com/code/leotang09/vqcc-t7421-submission) |
| Lera | [df-thc-10x-compact-groups-from-the-hamiltonian](https://www.kaggle.com/code/marculera/df-thc-10x-compact-groups-from-the-hamiltonian) |
| Magmucot | [qcc-76q-881q-dqi-verified-blend](https://www.kaggle.com/code/magmacot/qcc-76q-881q-dqi-verified-blend) |
| MAIDANG | [lb-24-94096-c44-and-exact-dqi-product-reuse](https://www.kaggle.com/code/daifanhao/lb-24-94096-c44-and-exact-dqi-product-reuse) |
| manwithacat | [vqcc-hedge-wizardry-notebook](https://www.kaggle.com/code/manwithacat/vqcc-hedge-wizardry-notebook) |
| manwithacat (friends composite assembly) | [the-real-150k-was-the-friends-we-made](https://www.kaggle.com/code/manwithacat/the-real-150k-was-the-friends-we-made) |
| manwithacat (Hedge Wizardry HW-15) | [vqcc-hedge-wizardry-notebook](https://www.kaggle.com/code/manwithacat/vqcc-hedge-wizardry-notebook) |
| maoxin123 | [lb-24-786-pi-gauge-loaders-transferred-weights](https://www.kaggle.com/code/maoxin123/lb-24-786-pi-gauge-loaders-transferred-weights) |
| maoxin123 | [lb-24-94-chem-weight-refit-on-syed-loaders](https://www.kaggle.com/code/maoxin123/lb-24-94-chem-weight-refit-on-syed-loaders) |
| maoxin123 | [lb-25-283-combined-invsqrt-refit-chem](https://www.kaggle.com/code/maoxin123/lb-25-283-combined-invsqrt-refit-chem) |
| matousakura | [best-of-public-portfolio-vqcc-24-0x-class](https://www.kaggle.com/code/matousakura/best-of-public-portfolio-vqcc-24-0x-class) |
| Michael Rustad | [vqcc-r10-c46-four-word-chemistry-21-41-lb](https://www.kaggle.com/code/michaelrustad/vqcc-r10-c46-four-word-chemistry-21-41-lb) |
| milos | [qcc-24-80-best-per-task-where-the-cost-goes](https://www.kaggle.com/code/milosg/qcc-24-80-best-per-task-where-the-cost-goes) |
| mrmeows | [qcc-1375-open-circuits](https://www.kaggle.com/datasets/mrmeows/qcc-1375-open-circuits) |
| Nilanjan_Saha123 | [21-87-fused-dqi-c46-chemistry-gold](https://www.kaggle.com/code/nilanjansaha123/21-87-fused-dqi-c46-chemistry-gold) |
| Nilanjan_Saha123 | [auto-assemble-the-best-qcc-portfolio-22-70](https://www.kaggle.com/code/nilanjansaha123/auto-assemble-the-best-qcc-portfolio-22-70) |
| Nilanjan_Saha123 | [auto-portfolio-drop-in-best-of-all-circuits](https://www.kaggle.com/code/nilanjansaha123/auto-portfolio-drop-in-best-of-all-circuits) |
| Nilanjan_Saha123 | [auto-updating-verified-quantum-portfolio-picker](https://www.kaggle.com/code/nilanjansaha123/auto-updating-verified-quantum-portfolio-picker) |
| Or4k2! | [quantum-circuit-compilation-pipeline](https://www.kaggle.com/code/orecord/quantum-circuit-compilation-pipeline) |
| Pablo Diego Pereira | [google-quantum-compilation-starter-notebook](https://www.kaggle.com/code/pablodiegoo/google-quantum-compilation-starter-notebook) |
| Pizzaboi | [task-iii-xor-contract-minimal-reproducer](https://www.kaggle.com/code/asimandia/task-iii-xor-contract-minimal-reproducer) |
| prvsiyan | [verifier-guided-quantum-circuit-optimization](https://www.kaggle.com/code/prvsiyan/verifier-guided-quantum-circuit-optimization) |
| prvsiyan | [vqcc-hw12-chemistry-circuits-snapshot](https://www.kaggle.com/datasets/prvsiyan/vqcc-hw12-chemistry-circuits-snapshot) |
| qiuqiu | [qcc-refresh-v70z-k5-ay3-bound-dqi](https://www.kaggle.com/code/qiuqiuh/qcc-refresh-v70z-k5-ay3-bound-dqi) |
| qwertykeypadapple | [qcc-kernel-search-24-65](https://www.kaggle.com/code/qwertykeypadapple/qcc-kernel-search-24-65) |
| Rishabh Bafna | [quantum-circuit-compilation-3-task-portfolio](https://www.kaggle.com/code/rishabhbafnaiiitd/quantum-circuit-compilation-3-task-portfolio) |
| Sargis Khachatryan | [column-epigraph-889-qubit-dqi](https://www.kaggle.com/code/avazaku/column-epigraph-889-qubit-dqi) |
| Sargis Khachatryan | [gauge-amplitude-cycle-888-qubit-dqi](https://www.kaggle.com/code/avazaku/gauge-amplitude-cycle-888-qubit-dqi) |
| SeshuRaju 🧘‍♂️ | [quantum-circuits-3-tasks-lb-19-2629](https://www.kaggle.com/code/seshurajup/quantum-circuits-3-tasks-lb-19-2629) |
| SeshuRaju 🧘‍♂️ | [quantum-circuits-3-tasks-lb-23-9062](https://www.kaggle.com/code/seshurajup/quantum-circuits-3-tasks-lb-23-9062) |
| sigmaborov | [22-85569-lb-exact-gauge-search](https://www.kaggle.com/code/sigmaborov/22-85569-lb-exact-gauge-search) |
| Syed Asad Ali | [vqcc-24-43-portfolio](https://www.kaggle.com/code/syed3000/vqcc-24-43-portfolio) |
| Syed Asad Ali | [vqcc-own-circuit-portfolio-notebook](https://www.kaggle.com/code/syed3000/vqcc-own-circuit-portfolio-notebook) |
| tiraJoon | [qcc-portfolio-assembly](https://www.kaggle.com/code/junmiaotiao/qcc-portfolio-assembly) |
| Vyas Senthilkumar | [verified-assembly-of-public-qcc-circuits](https://www.kaggle.com/code/vyassenthilkumar/verified-assembly-of-public-qcc-circuits) |
| yoyobar | [lb-22-99-invsqrt-101-62-qubits](https://www.kaggle.com/code/yoyobar/lb-22-99-invsqrt-101-62-qubits) |
| yoyobar | [qcc-local-sota-20261031](https://www.kaggle.com/datasets/yoyobar/qcc-local-sota-20261031) |
| Zongao Bian | [quantum-circuits-signed-digits-bm-psi-qrom](https://www.kaggle.com/code/zongaobian/quantum-circuits-signed-digits-bm-psi-qrom) |
| Дворкин Евгений Владимирович | [google-quantum-ai-deep-eda-with-analogies](https://www.kaggle.com/code/evgendvorkin/google-quantum-ai-deep-eda-with-analogies) |

The [VQCC public circuits](https://www.kaggle.com/datasets/manwithacat/vqcc-apache-public-circuits) dataset by
manwithacat, with its own manifest and verifier runs, is a complementary collection of the original `.kmb` files;
use it when you need binaries, and this atlas when you want text, tools and one table across all sources.

Tools: `tools/refit/grg.py` is a numpy port of prvsiyan's `refit_grg.py`
([prvsiyan/vqcc-verified-best-of-circuits-1106a](https://www.kaggle.com/datasets/prvsiyan/vqcc-verified-best-of-circuits-1106a),
Apache-2.0); the refit's error_2 expansion and augmented-Lagrangian variant follow Lera (marculera)'s public DF-THC
refit code and gauge ideas (Apache-2.0). Our contributions build on files by Atakan Aldemir, maoxin123, Syed Asad Ali,
Ali Haydar Özdağ, WCao24, Thomas Gamet, Heliosli, the team *i want to run gemma 9b* and the authors they credit
(details in each `contributions/*/README.md`).
The circuit language, verifiers and tasks are by the competition organisers (Google Quantum AI, Qualtran). The
verifiers, kickmix and the FCIDUMP are Competition Data and are not included: attach the competition data.

**AI assistance.** The scan, the builder, the tools and this README were written with the help of an AI coding
assistant (Anthropic's Claude), under the direction of and reviewed by the dataset owner. Every number comes from
the scan runs or official verifier receipts, not from the assistant.

## Update policy

Updated when new scan runs or new public circuits appear, until the competition ends: re-running the builder over
all scan outputs gives the next version; rows are never renamed (the key is `sha12`), new rows are appended.
Expected update frequency: weekly during the competition, then never.

## Limitations

* `toffoli_static` is a static count of Toffoli-like ops in the file, not the verifier's expected (average)
  Toffoli count or the task score.
* Some circuits come from research or candidate folders of a notebook and were never that notebook's submission.
* A notebook can change after we read it; the hash identifies exactly which bytes are described.
* Rows with `metrics_status` "not measured" were recorded in a scan run in which kickmix could not be loaded, or only
  by the v2 hash scan (no kickmix); they are listed with hash and source only.
* `first_source_ref` is one public source that holds the file (the first in scan order), not proof of authorship or
  of first publication; `contributions/` gives the first public version of our own results.
* No claim about who designed a circuit is made beyond its first public source.

Not affiliated with Google, Qualtran or Kaggle.
