# UK Road Collision Severity Prediction
## MSIN0097 Predictive Analytics — Individual Coursework

End-to-end multiclass classification pipeline predicting road collision severity
(Fatal / Serious / Slight) using the UK Government STATS19 2024 dataset.

---

## Project Structure

```
.
├── data_raw/                        # Raw STATS19 2024 CSVs (read-only)
│   ├── dft-road-casualty-statistics-collision-2024.csv
│   ├── dft-road-casualty-statistics-vehicle-2024.csv
│   └── dft-road-casualty-statistics-casualty-2024.csv
├── notebooks/
│   ├── 01_eda.ipynb                 # Exploratory Data Analysis
│   ├── 02_preparation.ipynb         # Merging, feature engineering, train/val/test split
│   └── 03_modelling.ipynb           # Model training, tuning, evaluation
├── outputs/
│   ├── eda/                         # EDA figures (PNG)
│   ├── models/                      # Model figures and confusion matrices (PNG)
│   ├── train.parquet                # Training set (Jan–Aug 2024)
│   ├── val.parquet                  # Validation set (Sep–Oct 2024)
│   └── test.parquet                 # Test set (Nov–Dec 2024)
├── scripts/
│   ├── build_docx.py                # Builds reports/MSIN0097_submission.docx
│   └── regenerate_eda_plots.py      # Regenerates all EDA figures from source data
├── reports/
│   ├── report_draft.md              # Main report source (Markdown)
│   ├── appendix_agent_log.md        # Appendix: agent decision register
│   └── MSIN0097_submission.docx     # Final submission document (auto-generated)
├── logs/
│   └── agent_log.md                 # Full agent interaction log
└── requirements.txt
```

---

## Quickstart

### 0. Prerequisites

Python 3.12 is required. It is recommended to use a virtual environment:

```bash
python3.12 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Run the analysis notebooks (in order)

```bash
jupyter notebook
```

| Notebook | What it does |
|---|---|
| `01_eda.ipynb` | EDA — distributions, missingness, class imbalance, temporal trends |
| `02_preparation.ipynb` | Merge tables, engineer features, split data, export parquets |
| `03_modelling.ipynb` | Train 6 models, grid-search XGBoost, threshold analysis, error analysis |

Each notebook is self-contained and saves all outputs to `outputs/`.

### 3. Rebuild the submission document

```bash
python scripts/build_docx.py
```

Reads `reports/report_draft.md` and `reports/appendix_agent_log.md`, applies Times New Roman 12pt styling, and writes `reports/MSIN0097_submission.docx`. Requires `pypandoc` and `python-docx` (installed automatically if missing).

### 4. Regenerate EDA figures

```bash
python scripts/regenerate_eda_plots.py
```

Reads the raw CSVs directly and overwrites all PNGs in `outputs/eda/`.

---

## Data Provenance

- **Source**: UK Department for Transport — Road Safety Data 2024
  <https://www.data.gov.uk/dataset/cb7ae6f0-4be6-4935-9277-47e5ce24a11f/road-safety-data>
- **Licence**: Open Government Licence v3.0
- Three tables linked by `collision_index`:
  - **Collisions** (100,927 rows) — target column `collision_severity`
  - **Vehicles** (183,514 rows) — one row per vehicle involved
  - **Casualties** (128,272 rows) — one row per person injured/killed

---

## Reproducibility

- All stochastic steps use `random_state=42`.
- Train/val/test split is **chronological** (Jan–Aug / Sep–Oct / Nov–Dec 2024).
- `data_raw/` is never modified.
- Parquet files in `outputs/` are the sole intermediate artefacts consumed by `03_modelling.ipynb`.
