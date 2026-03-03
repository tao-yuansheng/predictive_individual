"""
Merge the three analysis notebooks into a single full-pipeline notebook
organised around the six steps from the MSIN0097 coursework brief.

    Step 1 — Obtain a dataset and frame the predictive problem  (markdown only)
    Step 2 — Explore the data to gain insights                  (01_eda.ipynb)
    Step 3 — Prepare the data                                   (02_preparation.ipynb)
    Step 4 — Explore different models and shortlist the best    (03_modelling §1–5)
    Step 5 — Fine-tune and evaluate                             (03_modelling §6–9)
    Step 6 — Present the final solution                         (03_modelling §10)

    Output : notebooks/full_pipeline.ipynb

Usage:
    python scripts/merge_notebooks.py
"""

import json
import re
import uuid
from pathlib import Path

ROOT   = Path(__file__).parent.parent
NB_DIR = ROOT / "notebooks"


def fresh_id() -> str:
    return uuid.uuid4().hex[:8]


def make_md_cell(source: str) -> dict:
    return {
        "cell_type": "markdown",
        "id": fresh_id(),
        "metadata": {},
        "source": source,
    }


def shift_headings(source: str) -> str:
    """Bump all ATX heading levels down by one (## → ###, ### → ####, etc.).

    Applied to content cells from source notebooks so they sit one level below
    the Step banners (which use ##).
    """
    return re.sub(r"^(#{1,5}) ", r"#\1 ", source, flags=re.MULTILINE)


def nb_cells(nb_path: Path, start: int = 1, end=None):
    """Load a slice of cells from a notebook, assigning fresh IDs.

    Markdown cells have their heading levels shifted down by one so they nest
    correctly under the ## Step banners in the merged notebook.
    """
    nb = json.loads(nb_path.read_text(encoding="utf-8"))
    cells = nb["cells"][start:end]
    out = []
    for cell in cells:
        cell = dict(cell)
        cell["id"] = fresh_id()
        if cell["cell_type"] == "markdown":
            cell["source"] = shift_headings("".join(cell["source"]))
        out.append(cell)
    return out, nb["metadata"]


# ── Six-step transition banners ───────────────────────────────────────────────

STEP_1 = (
    "---\n\n"
    "## Step 1: Obtain a Dataset and Frame the Predictive Problem\n\n"
    "### Dataset\n\n"
    "**Source**: UK Department for Transport — STATS19 Road Safety Data 2024  \n"
    "**Licence**: Open Government Licence v3.0  \n"
    "Three tables joined on `collision_index`:\n\n"
    "| Table | Rows | Description |\n"
    "|---|---|---|\n"
    "| Collisions | 100,927 | One row per police-reported collision; contains target |\n"
    "| Vehicles | 183,514 | One row per vehicle involved; aggregated to collision level |\n"
    "| Casualties | 128,272 | One row per person injured/killed; aggregated to collision level |\n\n"
    "### Predictive Problem\n\n"
    "**Target variable**: `collision_severity` (Collisions table only)  \n"
    "**Prediction type**: 3-class classification — **Fatal (1) / Serious (2) / Slight (3)**\n\n"
    "### Success Metrics and Constraints\n\n"
    "| Metric | Rationale |\n"
    "|---|---|\n"
    "| Macro F1 (primary) | Averages F1 equally across all three classes; penalises neglect of Fatal |\n"
    "| Fatal recall (secondary) | Missing a fatal collision is the most consequential error |\n"
    "| Accuracy (reference) | Reported for context; misleading under severe imbalance |\n\n"
    "**Constraints**: chronological train/val/test split (no look-ahead); "
    "no leakage from post-collision derived columns.\n\n"
    "### Assumptions and Limitations\n\n"
    "- Collision patterns in 2024 are sufficiently stationary for chronological generalisation.\n"
    "- STATS19 reporting quality is assumed uniform across police forces.\n"
    "- The model predicts *reported* severity, not counterfactual injury outcome.\n"
    "- Fatal class is severely imbalanced (≈ 1%); accuracy alone is not a valid metric.\n\n"
    "### Agent Tooling Plan\n\n"
    "Claude Code (claude-sonnet-4-5) is used as a coding collaborator throughout.  \n"
    "Workflow per step: **plan → delegate → verify → revise**.  \n"
    "All agent outputs are reviewed before acceptance; see Appendix for the decision register."
)

STEP_2 = (
    "---\n\n"
    "## Step 2: Explore the Data to Gain Insights\n\n"
    "*Source: `01_eda.ipynb` — Raw table inspection, missing value analysis, "
    "class imbalance, temporal collision trends, and feature distributions "
    "across the three STATS19 2024 tables.*"
)

STEP_3 = (
    "---\n\n"
    "## Step 3: Prepare the Data\n\n"
    "*Source: `02_preparation.ipynb` — Table merging, leakage exclusions, "
    "feature engineering, chronological train/val/test split, and parquet export.*"
)

STEP_4 = (
    "---\n\n"
    "## Step 4: Explore Different Models and Shortlist the Best Ones\n\n"
    "*Source: `03_modelling.ipynb` §1–5 — Preprocessing pipeline, "
    "Dummy and Logistic Regression baselines, Random Forest, XGBoost, "
    "LightGBM, and MLP neural network.  \n"
    "All models evaluated on the validation set (Sep–Oct 2024) by macro F1.*"
)

STEP_5 = (
    "---\n\n"
    "## Step 5: Fine-Tune and Evaluate\n\n"
    "*Source: `03_modelling.ipynb` §6–9 — Hyperparameter tuning (manual grid search "
    "on val set), feature importance, final held-out test-set evaluation, "
    "threshold calibration, confusion matrix analysis, and error analysis "
    "of Fatal misclassifications.*"
)

STEP_6 = (
    "---\n\n"
    "## Step 6: Present the Final Solution\n\n"
    "*Source: `03_modelling.ipynb` §10 — Model comparison summary across all trained "
    "models, final model selection rationale, and performance overview.*"
)


# ── Cell split indices for 03_modelling.ipynb ─────────────────────────────────
# (0-indexed; cell 0 is the title and is always skipped)
#
#  Step 4 →  cells [1 : 19]   imports + setup + preprocessing + baselines
#                              + RF + XGBoost + LightGBM + MLP
#  Step 5 →  cells [19 : 33]  hyperparameter tuning + feature importance
#                              + test evaluation + threshold + error analysis
#  Step 6 →  cells [33 : ]    model comparison summary
MODELLING_STEP4_END = 19
MODELLING_STEP5_END = 33


def main() -> None:
    # Opening title cell
    merged_cells = [
        make_md_cell(
            "# MSIN0097 — Full Analysis Pipeline\n\n"
            "Complete end-to-end pipeline following the six steps of the coursework brief.  \n"
            "Run cells top-to-bottom to reproduce all results."
        )
    ]

    base_metadata = None

    # ── Step 1: problem framing (markdown only, no code cells) ───────────────
    merged_cells.append(make_md_cell(STEP_1))
    print("  Step 1: 0 code cells (markdown only)")

    # ── Step 2: EDA (01_eda.ipynb, skip title cell) ──────────────────────────
    eda_cells, meta = nb_cells(NB_DIR / "01_eda.ipynb", start=1)
    if base_metadata is None:
        base_metadata = meta
    merged_cells.append(make_md_cell(STEP_2))
    merged_cells.extend(eda_cells)
    print(f"  Step 2: {len(eda_cells)} cells appended  (01_eda.ipynb)")

    # ── Step 3: Data Preparation (02_preparation.ipynb) ──────────────────────
    prep_cells, _ = nb_cells(NB_DIR / "02_preparation.ipynb", start=1)
    merged_cells.append(make_md_cell(STEP_3))
    merged_cells.extend(prep_cells)
    print(f"  Step 3: {len(prep_cells)} cells appended  (02_preparation.ipynb)")

    # ── Steps 4–6: Modelling (03_modelling.ipynb, split into three) ──────────
    step4_cells, _ = nb_cells(
        NB_DIR / "03_modelling.ipynb", start=1, end=MODELLING_STEP4_END
    )
    merged_cells.append(make_md_cell(STEP_4))
    merged_cells.extend(step4_cells)
    print(f"  Step 4: {len(step4_cells)} cells appended  (03_modelling §1–5)")

    step5_cells, _ = nb_cells(
        NB_DIR / "03_modelling.ipynb", start=MODELLING_STEP4_END, end=MODELLING_STEP5_END
    )
    merged_cells.append(make_md_cell(STEP_5))
    merged_cells.extend(step5_cells)
    print(f"  Step 5: {len(step5_cells)} cells appended  (03_modelling §6–9)")

    step6_cells, _ = nb_cells(
        NB_DIR / "03_modelling.ipynb", start=MODELLING_STEP5_END
    )
    merged_cells.append(make_md_cell(STEP_6))
    merged_cells.extend(step6_cells)
    print(f"  Step 6: {len(step6_cells)} cells appended  (03_modelling §10)")

    # ── Write output ──────────────────────────────────────────────────────────
    out = {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": base_metadata,
        "cells": merged_cells,
    }

    out_path = NB_DIR / "full_pipeline.ipynb"
    out_path.write_text(
        json.dumps(out, indent=1, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"\nWritten: {out_path}")
    print(f"Total cells: {len(merged_cells)}")


if __name__ == "__main__":
    main()
