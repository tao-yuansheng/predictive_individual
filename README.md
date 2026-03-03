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
│   ├── full_pipeline.ipynb          # Full pipeline (Steps 1–6) — run this
│   ├── 01_eda.ipynb                 # Step 2: Exploratory Data Analysis
│   ├── 02_preparation.ipynb         # Step 3: Data Preparation
│   └── 03_modelling.ipynb           # Steps 4–6: Modelling and Evaluation
├── outputs/
│   ├── eda/                         # EDA figures (PNG)
│   ├── models/                      # Model figures and confusion matrices (PNG)
│   ├── train.parquet                # Training set (Jan–Aug 2024)
│   ├── val.parquet                  # Validation set (Sep–Oct 2024)
│   └── test.parquet                 # Test set (Nov–Dec 2024)
├── scripts/
│   ├── merge_notebooks.py           # Regenerates full_pipeline.ipynb from the three source notebooks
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

### 1. Run the full pipeline

Open `notebooks/full_pipeline.ipynb` and run all cells top-to-bottom. This is a single notebook covering all six steps of the coursework brief:

| Step | Content |
|---|---|
| Step 1 | Problem framing — dataset, target variable, success metrics, assumptions |
| Step 2 | EDA — distributions, missingness, class imbalance, temporal trends |
| Step 3 | Data preparation — merge tables, engineer features, split data, export parquets |
| Step 4 | Model exploration — baselines, Random Forest, XGBoost, LightGBM, MLP |
| Step 5 | Fine-tuning and evaluation — hyperparameter search, test-set evaluation, error analysis |
| Step 6 | Final solution — model comparison summary and selection rationale |

All outputs are saved to `outputs/` automatically.

### 2. Rebuild the submission document

```bash
python scripts/build_docx.py
```

Reads `reports/report_draft.md` and `reports/appendix_agent_log.md`, applies Times New Roman 12pt styling, and writes `reports/MSIN0097_submission.docx`.

### 3. Regenerate EDA figures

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
- Parquet files in `outputs/` are the sole intermediate artefacts consumed by Steps 4–6.
