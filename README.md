# DroidGate

Code and experiment notebooks for the manuscript

> **DroidGate: Real-Time Multi-Modal Android Malware Pre-Filtering Beyond Offline Benchmarks**
> Muhammet Tan, Halit Bakır. Department of Computer Engineering, Sivas University of Science and Technology.
> Manuscript under review.

DroidGate is a server-side service that screens Android APK files as they
arrive. Each APK is scored by two models: a static model on 97,366 binary
features taken from `AndroidManifest.xml`, and a convolutional model on an
image built from the raw bytes of the whole APK. The two probabilities are
fused with equal weights, and the decision is fixed before any external
lookup. After the decision the service queries VirusTotal, archives the file
and writes a record to PostgreSQL, which a web dashboard reads.

The service code lives in `kangal/` (Kangal is the internal name of the
implementation). The paper calls it DroidGate.

## Repository layout

```
DroidGate/
├── kangal/                        the DroidGate service (Section 3 of the paper)
│   ├── kangal.py                  entry point: `run` (service) and `predict` (single APKs)
│   ├── config.py                  settings, read from kangal/.env
│   ├── .env.example               template for kangal/.env
│   ├── schema.sql                 PostgreSQL tables: scanned, antivirus_results
│   ├── requirements.txt
│   ├── core/
│   │   ├── visual.py              APK bytes -> 128x128 RGB image -> p_v
│   │   ├── static.py              apktool -> manifest -> 97,366 binary features -> p_s
│   │   ├── fusion.py              p_e = 0.5 p_s + 0.5 p_v, malware if p_e >= 0.5
│   │   ├── virustotal.py          SHA-256 and VirusTotal v3 file report
│   │   └── storage.py             archive copy and PostgreSQL logging
│   ├── models/                    model files (not included, see models/README.md)
│   │   └── static/                feature order and manifest vocabularies (included)
│   ├── web/                       Django dashboard (read-only view of the log)
│   └── deploy/kangal.service      systemd unit
└── experiments/                   notebooks behind the results of the paper
    ├── realtime/                  four-day deployment analysis (Section 4.2)
    └── offline_visualization/     visualization branch on eight public datasets (Section 4.3.1)
```

The scripts that extract the manifest features and build the five feature
lists of the static branch are in a separate repository:
<https://github.com/muhammettan28/Android_Static_Analysis_>.

## Architecture

```mermaid
flowchart LR
    A[Intake directory] --> M[Directory monitor<br/>skips APKs already logged]
    M --> V[Visualization branch<br/>APK bytes -> grayscale -> 128x128 RGB<br/>CNN -> p_v]
    M --> S[Static branch<br/>apktool -> AndroidManifest.xml<br/>97,366 binary features -> MLP -> p_s]
    V --> F[Late fusion<br/>p_e = 0.5 p_s + 0.5 p_v<br/>malware if p_e >= 0.5]
    S --> F
    F --> H[SHA-256]
    H --> VT[VirusTotal v3<br/>file report]
    VT --> AR[Archive<br/>archive/malware or archive/benign]
    VT --> DB[(PostgreSQL<br/>scanned, antivirus_results)]
    DB --> W[Django dashboard]
```

Processing of one APK, as implemented in `kangal/kangal.py`:

1. **Intake.** The monitor scans the intake directory every 20 s for `*.apk`
   files that are not yet in the `scanned` table.
2. **Inference.** The visualization branch (`core/visual.py`) reads all bytes
   of the APK, arranges them as a square grayscale image, resizes it to
   128 x 128 and repeats it over three channels. The static branch
   (`core/static.py`) decodes the manifest with apktool and matches five
   feature groups (permissions, services, intent actions, intent categories,
   meta-data) against the vocabularies in `models/static/lists/`. If the
   manifest cannot be decoded, the static branch is fail-closed and returns
   p_s = 1.
3. **Decision.** `core/fusion.py` computes p_e = round(0.5 p_s + 0.5 p_v, 4)
   and labels the APK as malware when p_e >= 0.5. The decision does not
   depend on anything that happens afterwards.
4. **Logging.** The service computes the SHA-256, requests the VirusTotal
   file report, copies the APK to `archive/malware/` (at least one VirusTotal
   detection) or `archive/benign/`, and stores the timestamps,
   both branch probabilities, p_e, the decision and the per-engine VirusTotal
   verdicts in PostgreSQL. If VirusTotal has no report yet, the APK is left in
   the intake directory and retried in the next cycle.

The service runs with a nice increment of 10 so that it yields the CPU to
other workloads on the same host.

## Dependencies

| Component | Version used | Needed for |
|---|---|---|
| Python | 3.12 | everything |
| TensorFlow / Keras | 2.18 or later (tested with 2.21) | both branches |
| apktool (with Java 8+) | 2.x | static branch; `aapt2` is used as a fallback |
| PostgreSQL | 14 or later (tested with 16) | `run` only |
| VirusTotal API key | v3 API | `run` only |
| Django | 5.1 or later | dashboard |

Python packages are listed in `kangal/requirements.txt` (service and
dashboard) and `experiments/requirements.txt` (notebooks). The service runs on
the CPU; no GPU is required.

The two trained models are not stored in the repository because of their
size. They are available from the corresponding author on request; see
`kangal/models/README.md` for the expected file names.

## Using the service

### Installation

```bash
git clone https://github.com/muhammettan28/DroidGate.git
cd DroidGate/kangal

python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# apktool, for example on Debian/Ubuntu:
sudo apt install apktool        # or follow https://apktool.org/docs/install

cp .env.example .env            # then edit .env
```

Place the model files under `kangal/models/` (or point `KANGAL_VISUAL_MODEL`
and `KANGAL_STATIC_MODEL` in `.env` to them).

### Scoring single APKs

`predict` runs both branches and the fusion rule. It does not need
PostgreSQL or a VirusTotal key and does not record anything in the database.

```bash
python kangal.py predict app1.apk app2.apk
```

The output lists p_v, p_s, p_e and the decision for each file.

### Running the service

Create the database and tables once:

```bash
sudo -u postgres createuser --pwprompt kangal
sudo -u postgres createdb --owner kangal kangal
psql -h localhost -U kangal -d kangal -f schema.sql
```

Set `DB_*` and `VT_API_KEY` in `.env`, then start the service:

```bash
python kangal.py run            # service and dashboard
python kangal.py run --no-web   # service only
```

Copy APK files into the intake directory (`kangal/intake/` by default). Each
file is scored, looked up on VirusTotal, copied to the archive and recorded in
the database. The service log is written to `kangal/log/kangal.log`.

All settings are read from `kangal/.env`:

| Variable | Default | Meaning |
|---|---|---|
| `KANGAL_WATCH_DIR` | `./intake` | directory monitored for new APKs |
| `KANGAL_ARCHIVE_DIR` | `./archive` | archive root (`malware/`, `benign/`) |
| `KANGAL_POLL_INTERVAL` | `20` | seconds between scans of the intake directory |
| `KANGAL_NICE` | `10` | nice increment applied at start-up |
| `KANGAL_VISUAL_MODEL` | `./models/visual/DL_MODEL.keras` | visualization model |
| `KANGAL_STATIC_MODEL` | `./models/static/malware_model.h5` | static model |
| `KANGAL_APKTOOL` | `apktool` | apktool executable |
| `VT_API_KEY` | (empty) | VirusTotal API v3 key |
| `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` | `localhost`, `5432`, `kangal`, `kangal`, (empty) | PostgreSQL connection |
| `KANGAL_DASHBOARD_ADDR` | `127.0.0.1:7777` | dashboard address |
| `DJANGO_SECRET_KEY`, `DJANGO_DEBUG` | | Django settings |

Relative paths are resolved against the `kangal/` directory.

### Dashboard

`python kangal.py run` also starts the dashboard at
<http://127.0.0.1:7777>. It reads the `scanned` and `antivirus_results`
tables and has four pages:

- **Overview**: totals, malware and benign counts, and the latest decisions.
- **Scans**: every processed APK with p_v, p_s, p_e, the decision, the
  VirusTotal detection count, file size and processing time; the per-engine
  VirusTotal verdicts open below each row. Searchable by SHA-256.
- **Report**: decision distribution, daily volume, and the APKs on which the
  ensemble decision and VirusTotal (detection count >= 3) disagree.
- **Service**: start or stop the systemd unit (requires a sudo rule for
  `systemctl start|stop kangal.service`).

The dashboard can also be started on its own:
`cd web && python manage.py runserver 127.0.0.1:7777`.

### Running as a system service

`kangal/deploy/kangal.service` is a systemd unit. Adjust `User`,
`WorkingDirectory` and `ExecStart` to the installation, then:

```bash
sudo cp deploy/kangal.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now kangal.service
```

## Experiments

The notebooks in `experiments/` are stored with their outputs, so every
number can be checked without running them. Details are in
`experiments/README.md`.

| Notebook | Paper |
|---|---|
| `experiments/realtime/realtime_analysis.ipynb` | Section 4.2: overlap check, Tables 4-9, Figure 4, fusion-weight sweep, error analysis, processing time and throughput |
| `experiments/offline_visualization/01_*.ipynb` ... `08_*.ipynb` | Section 4.3.1: visualization branch on CICAndMal-2017, CICMalDroid-2020, KronoDroid, AndroZoo, AMD, Drebin, Kuafu, DroidAnalytics |

Main results of the real-time evaluation (2,566 APKs that are not in the
static training corpus, VirusTotal detection count >= 3 as the proxy label).
Both branches are the final models of the incremental training; the offline
figure is their validation accuracy at the final stage.

| | Accuracy (%) |
|---|---|
| Static branch (98.98% offline validation accuracy) | 93.14 |
| Visualization branch (98.47% offline validation accuracy) | 83.24 |
| Ensemble, p_e = 0.5 p_s + 0.5 p_v | 94.66 |

The median end-to-end processing time was 3.94 s per APK, including the
VirusTotal request.

## Data availability

The public datasets are available from their original providers (see the
paper for references). The prediction log of the real-time evaluation, the
SHA-256 list of the static training corpus and the trained models are
available from the corresponding author on reasonable request, subject to
malware-sharing and dataset-provider restrictions. APK files are not
redistributed.

## Contact

Muhammet Tan, muhammet.tan@sivas.edu.tr

## Citation

The manuscript is under review. Until it is published, please cite this
repository:

```bibtex
@misc{tan_droidgate,
  author       = {Tan, Muhammet and Bak{\i}r, Halit},
  title        = {{DroidGate}: Real-Time Multi-Modal Android Malware Pre-Filtering Beyond Offline Benchmarks},
  howpublished = {\url{https://github.com/muhammettan28/DroidGate}},
  note         = {Manuscript under review}
}
```
