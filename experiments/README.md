# Experiments

| Folder | Content | Paper |
|---|---|---|
| `realtime/` | Analysis of the four-day deployment log | Section 4.2, Tables 4-9, Figure 4, fusion-weight sweep, error analysis |
| `offline_visualization/` | One notebook per public dataset for the visualization branch | Section 4.3.1, Tables 11-13 |

Install the packages with `pip install -r requirements.txt`.

## Real-time evaluation (`realtime/`)

`realtime_analysis.ipynb` recomputes every real-time result of the paper from
the prediction log of the deployed service: the overlap check against the
static training corpus, the VirusTotal threshold analysis, the ablation, the
offline-to-deployment comparison, the post-hoc fusion-weight sweep, branch
agreement, the score-margin triage, the error analysis, end-to-end processing
time and throughput. The notebook is stored with its
outputs, so the results can be read without running it.

To run it, place two files in `realtime/data/`:

- `realtime_log.csv`: the `scanned` table of the service, exported with
  `export_log.py` (one row per processed APK: SHA-256, timestamps, file size,
  branch and ensemble probabilities, decision, VirusTotal detection count).
- `static_training_sha256.txt`: the SHA-256 hashes of the static training
  corpus, one per line.

Both files are available from the corresponding author on request, as stated
in the data availability section of the paper.

## Visualization branch (`offline_visualization/`)

Eight notebooks, one per dataset, in the order of Table 2 of the paper:

| Notebook | Dataset | Validation accuracy |
|---|---|---|
| `01_CICAndMal2017.ipynb` | CICAndMal-2017 | 0.9603 |
| `02_CICMalDroid2020.ipynb` | CICMalDroid-2020 | 0.9780 |
| `03_KronoDroid.ipynb` | KronoDroid | 0.8870 |
| `04_AndroZoo.ipynb` | AndroZoo | 0.8905 |
| `05_AMD.ipynb` | AMD | 0.9203 |
| `06_Drebin.ipynb` | Drebin | 0.9509 |
| `07_Kuafu.ipynb` | Kuafu | 0.9750 |
| `08_DroidAnalytics.ipynb` | DroidAnalytics | 0.9714 |

Each notebook trains the seven-backbone model of Section 3.4.2 on the byte
images of one dataset (Adam, learning rate 1e-5, batch size 32, 20 epochs,
80/20 split) and reports the classification report and confusion matrix. The
notebooks were run with Python 3.12 and TensorFlow 2.18 on an RTX 4070 GPU and
are stored with their outputs.

The input images are produced from the APKs with the conversion in
`kangal/core/visual.py` (`apk_to_image`) and stored in one sub-folder per
class (`Benign/`, `Malware/`) next to the notebook. The APKs themselves come
from the public datasets cited in the paper and are not redistributed here.
