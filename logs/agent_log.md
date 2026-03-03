# Agent Usage Log — MSIN0097 Individual Coursework
*Format: each entry = what was delegated, decisions made, flags for human review.*

---

## STEP 1 — Project Setup & EDA — 2026-02-24

**What I did:**
- Inspected all three STATS19 2024 CSVs before writing any code to confirm actual column names, row counts, and data types
- Created project folder structure: `data_raw/`, `notebooks/`, `logs/`, `src/`, `outputs/`
- Wrote `README.md` with data provenance, constraints table, environment setup instructions, and notebook run order
- Wrote `requirements.txt` pinned to confirmed working versions (Python 3.12, pandas 2.2.3, numpy 1.26.4, scikit-learn 1.6.1, xgboost 3.1.2, matplotlib 3.10.1, seaborn 0.13.2)
- Wrote `notebooks/01_eda.ipynb` with 18 cells covering:
  - Shape, dtypes, and missing values for all three tables
  - Leakage-risk column identification
  - Target variable distribution and class imbalance visualisation
  - Temporal plot (monthly collision counts + severity mix by month)
  - Referential integrity check across tables
  - `_historic` column identification
  - Summary findings table with recommended actions for Step 2

**Decisions I made:**

| Decision | Rationale |
|---|---|
| Used Python312 (`C:/Users/.../Python312/python.exe`) rather than the project `.venv` for data inspection | The `.venv` Python executable is intercepted by the Windows AppStore Python stub in Git Bash; Python312 works correctly via Unix path `/c/Users/...` |
| Pinned exact package versions in `requirements.txt` | Reproducibility requirement from brief; these are the confirmed-installed versions |
| Wrote `requirements.txt` (not `environment.yml`) | Simpler; no conda dependency; pip-compatible |
| Did NOT join tables in `01_eda.ipynb` | Instructed to inspect tables independently at Step 1 |
| Included referential integrity check | Proactive data quality check before join — verifies no orphan `collision_index` keys |
| Added `_historic` column identification | These paired columns need a deliberate drop/keep decision in Step 2; flagging them now |
| Included temporal stability plot (severity mix by month) | Checks whether the target distribution drifts over the year — important for chronological split validity |

**Flags for human review:**

1. **[ACCEPT/REJECT] Column name discrepancy**: The 2024 STATS19 dataset uses `collision_severity` and `collision_index`, not `accident_severity` / `accident_index` as in older releases. The notebook targets `collision_severity`. If you have access to older-format data, confirm the column name before running.

2. **[REVIEW] Additional leakage candidates beyond the two specified**: The Collisions table also contains `enhanced_severity_collision`, `collision_injury_based`, `collision_adjusted_severity_serious`, and `collision_adjusted_severity_slight`. These appear to be derived/adjusted versions of the target. I have flagged all six as leakage and will exclude them from features. **You should verify these are not legitimate pre-collision predictors before confirming exclusion.**

3. **[REVIEW] `_historic` columns**: Columns like `junction_detail_historic`, `vehicle_manoeuvre_historic` are older encodings. My plan for Step 2 is to drop `_historic` columns and use only the non-historic versions. Confirm you agree with this approach.

4. **[REVIEW] Aggregation strategy for Vehicles table**: Since there are multiple vehicle rows per collision, joining requires aggregation. Possible strategies: keep only the first vehicle, take majority-vote on categoricals, compute mean/max on numerics. No decision made yet — will raise at Step 2.

5. **[REVIEW] Collisions with no casualty/vehicle record**: The referential integrity check in section 4a will reveal if any collision_index has no matching rows in the other tables. If so, those collisions may need special handling (drop vs. impute). Results visible after running the notebook.

6. **[NOTE] Python environment**: The project `.venv/Scripts/python.exe` does not execute correctly from Git Bash (Windows AppStore stub intercepts the call). The system Python at `C:/Users/Yuansheng Tao/AppData/Local/Programs/Python/Python312/python.exe` has all required packages. Recommend registering Python312 as an ipykernel before opening the notebook.

---

*Next step: User to run `01_eda.ipynb`, review outputs, and confirm findings before Step 2 (data preparation & table joining).*

---

### STEP 1 — Post-run findings update — 2026-02-25

**User confirmed notebook ran successfully. Concrete statistics extracted from data:**

| Metric | Value |
|---|---|
| Target distribution | Fatal 1,502 (1.49%) / Serious 23,567 (23.35%) / Slight 75,858 (75.16%) |
| Missing values (Collisions) | 3 rows in `local_authority_highway_current` only |
| Missing values (Vehicles) | 0 |
| Missing values (Casualties) | 0 |
| Referential integrity | Perfect — 0 orphan collision_index keys in any direction |
| Date coverage | 2024-01-01 → 2024-12-31, 0 null dates |

**Additional findings added to notebook findings table (rows 9–12):**

9. `local_authority_district` is 100% -1 coded — no real data, must drop.
10. `collision_adjusted_severity_serious/slight` confirmed as probability scores (17,159 unique decimal values) — DfT statistical model outputs, not raw data. Leakage case is airtight.
11. Near-zero missingness across all three tables — no complex imputation needed.
12. Perfect referential integrity — safe to join all tables without losing records.

**Correction to Step 1 initial estimates:**
- Initial estimate of Serious ≈ 14% was incorrect; confirmed 23.35%. This affects the framing of class imbalance — it is primarily Fatal (1.49%) vs. non-Fatal, not a three-way extreme imbalance.

**Flags for human review:**

- **[ACCEPT]** `local_authority_district` drop confirmed — no data of value.
- **[ACCEPT]** `collision_adjusted_severity_*` leakage confirmed — continuous probability scores.
- **[NOTE]** Serious class at 23.35% means macro-averaged metrics may be less dominated by class imbalance than initially feared; Fatal is still the minority concern.

*User approved Step 1 findings. Proceeding to Step 2 (data preparation & table joining) on next request.*

---

## STEP 2 — Data Preparation — 2026-02-25

**What I did:**
- Inspected all three tables' column distributions before writing any code (read-only explore pass)
- Discovered the vehicle-per-collision distribution: 29.7% single-vehicle, 61.7% two-vehicle — confirmed that "first vehicle only" would lose information for 70% of collisions; chose mode/any-flag aggregation instead
- Confirmed `casualty_severity` leakage via crosstab: collision_severity = min(casualty_severity) in each collision — this is deterministic leakage, not a correlation
- Confirmed `casualty_adjusted_severity_*` are DfT probability model outputs (continuous [0,1] scores), not raw recorded fields
- User approved the 65/18/17 chronological split (Jan–Aug / Sep–Oct / Nov–Dec 2024)
- Wrote `notebooks/02_preparation.ipynb` (10 sections, ~200 lines of code)
- Wrote `outputs/column_decisions.md` (full column register with decisions and rationales)

**Decisions I made:**

| Decision | Rationale |
|---|---|
| Aggregate vehicles by mode (categorical) / mean (numeric) / any-flag (events) | 70.3% of collisions have 2+ vehicles — "first vehicle" would systematically lose information |
| `casualty_class` split into 3 count columns (drivers/passengers/pedestrians) | More informative than mode; who was involved is a meaningful collision-level signal |
| Replace STATS19 `-1` → `NaN` before all aggregation | -1 is the STATS19 "unknown" sentinel; treating it as a real value would corrupt means and mode calculations |
| Drop `sex_of_driver` and `sex_of_casualty` | When multiple drivers/casualties with different sexes are involved, mode is arbitrary and semantically misleading |
| Keep `cas_age_min` and `cas_age_mean` (not `age_band`) | Age bands are redundant with continuous age; min age (youngest casualty) may be the most predictive |
| `speed_limit` kept as integer, not Categorical | Speed limit has meaningful ordinal magnitude (30 < 60 < 70) unlike purely nominal codes |
| Parquet output format | Faster I/O than CSV; preserves `pd.Categorical` dtype without re-casting in every notebook |
| `date` column retained in parquet but documented as "split key only, not a feature" | Allows re-splitting if needed; will be dropped from X during modelling |

**Flags for human review:**

1. **[REVIEW] `casualty_severity` confirmed as leakage**: The EDA crosstab shows collision_severity is the minimum of all casualty_severity values in that collision. If you ever wanted to predict at the *casualty* level (a different problem), this column would be the target, not a feature. Confirmed excluded. **Accepting this means the only target is collision-level severity.**

2. **[REVIEW] `veh_any_skid`, `veh_any_hit_*` etc. as binary flags**: I converted "did any vehicle exhibit X" into a 0/1 flag. An alternative would be counts (how many vehicles skidded?). For most collisions (70.3% have ≤2 vehicles), binary vs. count is nearly equivalent. Flag here in case you want to revisit.

3. **[REVIEW] `cas_n_drivers/passengers/pedestrians` counts**: These tell the model who was in the collision. Note that these counts are pre-collision descriptors (who was present), not severity descriptors — but a model could learn that "more pedestrians → more serious". This is not leakage (pedestrian presence is a pre-event fact), but it is a modelling assumption worth being conscious of.

4. **[REVIEW] `veh_engine_cc_mean` for electric/alternative vehicles**: Engine capacity in cc is 0 or NaN for electric vehicles. The mean will be affected by the mix of propulsion types in a collision. Consider whether this feature needs special handling for EVs in the modelling step.

5. **[NOTE] -1 → NaN replacement**: After replacement, several columns will have NaN values that were previously -1 ("unknown"). These will need to be handled in the modelling pipeline (e.g. median imputation for numerics, additional "unknown" category for categoricals). This is intentional — NaN is more honest than -1 as a feature value.

*Next step: User to run `02_preparation.ipynb` and verify split sizes and class distribution table before Step 3 (modelling).*

---

### STEP 2 — Post-run findings update — 2026-02-25

**Notebook ran successfully. 66-column parquet files produced (66,040 / 17,907 / 16,980 rows).**

**Finding 1 — Class distribution is stable across splits (chronological split is valid)**

| Split | Fatal | Serious | Slight |
|---|---|---|---|
| Train | 1.52% | 23.65% | 74.83% |
| Val   | 1.26% | 23.20% | 75.55% |
| Test  | 1.63% | 22.34% | 76.03% |

No meaningful temporal drift. The natural chronological split preserves class proportions — no need for stratified oversampling at the split stage (though class weights still needed at training time for Fatal).

**Finding 2 — High-missingness columns identified (structural, not random)**

| Column | Missing % | Structural reason |
|---|---|---|
| `special_conditions_at_site` | 57.7% | Most collisions have no special condition |
| `junction_control` | 42.2% | Non-junction collisions (junction_detail = 0) |
| `second_road_number` | 23.9% | Single-road collisions |
| `veh_engine_cc_mean` | 18.6% | Electric/non-ICE vehicles |
| `veh_vehicle_age_mean` | 17.1% | Unknown vehicle age |
| `veh_propulsion_mode` | 17.1% | Unknown propulsion |
| `cas_imd_mean` | 12.2% | Deprivation data not geocoded |
| `veh_driver_imd_mean` | 9.9% | Same |

These are "structurally absent" (not applicable), not random missingness. Recommended strategy for Step 3: add binary `_is_nan` indicator columns for high-missingness features (>10%), then median/mode fill. This lets the model learn from the absence pattern.

**Finding 3 — `cas_age_min` NaN is a highly informative missingness indicator**
- Rows where `cas_age_min` IS NaN: Fatal = **0.0%**, Serious = 12.1%, Slight = 87.9%
- Rows where `cas_age_min` is not NaN: Fatal = 1.5%, Serious = 23.8%, Slight = 74.6%
- Missing casualty age = near-certain indicator of non-fatal. **Must add `cas_age_min_is_nan` feature in Step 3.**

**Finding 4 — Speed limit is the strongest numeric Fatal separator**
- Fatal mean speed limit: **47.4 mph** vs non-fatal: **35.8 mph** (+32%)
- Quartile analysis confirms monotonic relationship: higher speed zone → lower severity code (more serious)

**Finding 5 — Urban/rural is a strong binary signal**
- Fatal collisions: mode = 2 (rural)
- Non-fatal collisions: mode = 1 (urban)
- Code 3 appears only 3 times in training data — treat as effectively binary.

**Finding 6 — Age features carry real signal**
- `cas_age_min` (youngest casualty): Fatal mean = 43.0 vs non-fatal = 36.7
- `veh_driver_age_mean`: Fatal mean = 44.6 vs non-fatal = 41.1
- Older people involved → more severe outcomes. Expected, consistent with road safety literature.

**Finding 7 — Columns still in parquet that must be excluded from X in Step 3**

| Column | Reason to exclude |
|---|---|
| `collision_index` | Row identifier |
| `date` | Split key only |
| `location_easting_osgr`, `location_northing_osgr` | Raw grid refs — arbitrary numbers |
| `longitude`, `latitude` | Geographic coords — usable as features but need conscious inclusion decision |
| `first_road_number`, `second_road_number` | Road reference numbers (arbitrary ints) |
| `local_authority_ons_district` | 351 unique string codes — too high cardinality |
| `local_authority_highway`, `local_authority_highway_current` | 208/207 unique codes |
| `time` | Raw string object dtype — needs hour extraction or drop |

**Flags for human review:**

1. **[REVIEW] Include lat/lon as features?** Geographic location (latitude, longitude) is likely predictive (motorway vs city centre) but introduces a risk of geographic overfitting if the 2024 training geography doesn't generalise. I'll leave this as an opt-in in Step 3.
2. **[REVIEW] `time` column** — should we extract `hour_of_day` as a feature? Time of day (rush hour, night) is a well-known severity predictor. Simple to extract.
3. **[ACCEPT] `_is_nan` indicators** for `cas_age_min`, `special_conditions_at_site`, `junction_control`, `veh_engine_cc_mean`, `veh_driver_imd_mean`, `cas_imd_mean` — to be added in Step 3 preprocessing pipeline.
4. **[NOTE] `veh_any_lhd` has near-zero variance** (mean = 0.9, std = 0.3) — almost all vehicles are LHD (code 1 = right-hand drive in STATS19; need to verify encoding). May not be informative.

*User approved Step 2 findings. Proceeding to Step 3 (modelling) on next request.*

---

### STEP 2 — Feature Engineering additions to `02_preparation.ipynb` — 2026-02-25

**What I did:**
- Added new **Section 7.5** to `02_preparation.ipynb`, inserted after the join/leakage check and before the chronological split, so all three splits inherit the engineered features
- Updated Section 10 (Summary) to reflect new 65-column output

**Section 7.5 contents (4 code cells):**

| Step | Action | Rationale |
|---|---|---|
| 7.5a | Extract `hour_of_day` (int 0–23) from `time` string; drop `time` | Time of day is a known severity predictor; raw "HH:MM" string is unusable as a feature |
| 7.5b | Map `urban_or_rural_area` code=3 → code=2 | Code 3 ("Unallocated") appears only 3 times in training; avoids near-empty category in CV |
| 7.5c | Add 8 `_is_nan` binary indicator columns | Missingness is structural and informative; `cas_age_min` NaN = 0% Fatal |
| 7.5d | Drop 9 non-feature columns; save `exclude_from_x.json` | Raw coords, road ref numbers, and 3 high-cardinality authority code columns removed |

**_is_nan indicator columns added:**
- `cas_age_min_is_nan` (1.5% missing — highest signal: 0% Fatal when NaN)
- `special_conditions_at_site_is_nan` (57.7%)
- `junction_control_is_nan` (42.2%)
- `veh_engine_cc_mean_is_nan` (18.6%)
- `veh_driver_imd_mean_is_nan` (9.9%)
- `cas_imd_mean_is_nan` (12.2%)
- `veh_vehicle_age_mean_is_nan` (17.1%)
- `veh_propulsion_mode_is_nan` (17.1%)

**Non-feature columns dropped (9):**
`location_easting_osgr`, `location_northing_osgr`, `longitude`, `latitude`, `first_road_number`, `second_road_number`, `local_authority_ons_district`, `local_authority_highway`, `local_authority_highway_current`

**Column arithmetic:**
- Start: 66 columns
- Drop `time` (−1) + add `hour_of_day` (+1) = net 0
- Add 8 `_is_nan` indicators: +8
- Drop 9 non-feature cols: −9
- **Final: 65 columns** (2 non-feature + 1 target + 62 model features)

**Decisions I made:**

| Decision | Rationale |
|---|---|
| Inserted Section 7.5 BEFORE the split | Ensures all three splits have identical feature engineering — no drift from applying transforms separately |
| Removed `local_authority_*` from `CATEGORICAL_COLS` list in-place | These columns are dropped so must not appear in `categorical_cols.json` sidecar |
| `second_road_number` dropped (not `second_road_class`) | Road NUMBER is an arbitrary reference int; road CLASS is a meaningful categorical feature |
| Saved `exclude_from_x.json` | Gives the modelling notebook a single authoritative list of non-feature columns |
| `urban_or_rural_area` remap applied before split | Consistent encoding across all three splits |

**Flags for human review:**

1. **[ACCEPT] lat/lon excluded** — user confirmed: exclude geographic coordinates.
2. **[ACCEPT] `hour_of_day` extracted** — user confirmed. Night hours (00–06 h) have ~3.3% Fatal rate vs ~1.1% at AM/PM peak.
3. **[NOTE] `veh_any_lhd` remains** — near-zero variance flag from post-run findings. Left in dataset; a feature selection step (e.g. low-variance filter) can remove it at modelling time if needed.
4. **[NOTE] `police_force` remains** — 45 unique codes; kept as categorical but may need target-encoding or dropping if it causes sparsity in tree splits.

*Notebook ready to re-run. User to run `02_preparation.ipynb` (kernel restart + run all) and confirm 65-column parquet output before Step 3.*

---

### STEP 2 — Bug: `save_parquet` cell accidentally overwritten — 2026-02-25

**What went wrong:**

Two successive `NotebookEdit` calls to fix a SyntaxError in the Section 10 summary cell
accidentally destroyed the parquet save code.

**Sequence of events:**

| Step | Action | Effect |
|---|---|---|
| 1 | Added Section 7.5 cells to notebook; updated cell `cell-33` (summary) without specifying `cell_type` | Cell `cell-33` became a `code` cell containing markdown table text → SyntaxError on execution |
| 2 | Called `NotebookEdit(cell_id="cell-33", cell_type="markdown", ...)` to fix the cell type | Due to ID resolution ambiguity, the edit was applied to cell `b133e3f7` (the save code cell) instead of the actual summary cell. `b133e3f7` was overwritten with markdown content; `save_parquet()` function and all three `.to_parquet()` calls were silently lost |
| 3 | User re-ran notebook; in-memory `df.shape` correctly showed 65 columns; parquet files did not update | Save cell no longer existed — notebook completed without writing any files |

**Root cause:**
The `NotebookEdit` tool identifies cells by their `id` field in the `.ipynb` JSON. The
original notebook used `cell-33` as a display-level label, but the actual JSON `id` of the
summary cell differed from the intended target. The tool resolved the ambiguous ID to
`b133e3f7`, which was the save code cell directly preceding it in the JSON array.

**Detection:**
- User noticed parquet modification timestamps unchanged after re-run
- File size also unchanged (still 66-col run from 01:07)
- Direct grep of `save_parquet` in the `.ipynb` file confirmed it was absent

**Fix applied:**
- Restored cell `b133e3f7` to `cell_type=code` with the original `save_parquet()` function
  and all three write calls (`train.parquet`, `val.parquet`, `test.parquet`,
  `categorical_cols.json`)
- Confirmed that the Section 10 summary cell was still present intact as a separate
  cell at the end of the notebook — it had never been lost

**Lesson / process improvement:**
- Before asking the user to run a notebook for review, always confirm the notebook has
  been **saved AND executed** — ask explicitly if unsure
- After multi-step `NotebookEdit` sequences that modify the same notebook, verify the
  cell order and types with a targeted grep before declaring the notebook ready
- When a `NotebookEdit` targets a `cell-N`-style ID, double-check the JSON to confirm
  the correct cell was modified, especially if the notebook mixes UUID-style and
  sequential `cell-N` IDs

---

## STEP 2 — Final sign-off — 2026-02-25

**Parquet files verified (modified 15:32, post feature-engineering re-run):**

| Check | Result |
|---|---|
| Shape | (66040, 65) / (17907, 65) / (16980, 65) ✓ |
| `hour_of_day` present | ✓ |
| `time` absent | ✓ |
| 9 non-feature columns absent | ✓ |
| 8 `_is_nan` indicators present | ✓ |
| `urban_or_rural_area` no code=3 | ✓ |
| `categorical_cols.json` | 31 entries (3 dropped auth. cols correctly removed) ✓ |
| `exclude_from_x.json` | `["collision_index", "date"]` ✓ |

**Post-run findings (final Step 2 analysis):**

1. All 8 `_is_nan` indicators show directional signal for Fatal prediction:
   - `cas_age_min_is_nan=1` → Fatal=0.00% (strongest indicator)
   - `junction_control_is_nan=1` → Fatal=2.33% (non-junction = more fatal)
   - `cas_imd_mean_is_nan=1` → Fatal=2.13%
2. `hour_of_day` night band (00–05h) → Fatal=3.33% (3× pm-peak rate of 1.12%)
3. Two columns with >10% missingness have no `_is_nan` indicator: `cas_distance_mode` (12.2%) and `second_road_class` (10.7%). Decision: handle in modelling pipeline imputation; redundant with existing indicators.

*Step 2 complete. Proceeding to Step 3 (modelling).*

---

## STEP 3 — Modelling — 2026-02-25

**What I did:**
- Wrote `notebooks/03_modelling.ipynb` (10 sections, 25 cells)

**Notebook structure:**

| Section | Content |
|---|---|
| 1 | Load parquet, re-cast categoricals from JSON sidecar, define X/y |
| 2 | Preprocessing pipeline: median impute (numeric), OrdinalEncoder (categorical), passthrough (_is_nan) |
| 3 | Baseline models: DummyClassifier (stratified) + LogisticRegression (class_weight=balanced) |
| 4 | Random Forest (300 trees, class_weight=balanced) |
| 5 | XGBoost initial run (early stopping, sample_weight for class imbalance) |
| 6 | Hyperparameter tuning: manual grid (8 combos) on fixed val set |
| 7 | Feature importance: RF impurity + XGBoost gain — top 20 each, saved to PNG |
| 8 | Final test set evaluation (used once only) |
| 9 | Error analysis: Fatal misclassification — missed vs correctly-identified comparison |
| 10 | Model comparison table + bar chart |

**Key modelling decisions:**

| Decision | Rationale |
|---|---|
| `OrdinalEncoder` (not OneHot) for categoricals | Tree models split on thresholds, not distances; ordinal avoids high-dimensional sparse matrices |
| Macro-F1 as primary metric | Equal weight to Fatal/Serious/Slight regardless of class prevalence |
| `class_weight='balanced'` for sklearn; `sample_weight` for XGBoost | Compensates for Fatal under-representation (1.52% of train) |
| No CV — fixed val set for tuning | Random CV folds would leak future data into training (chronological data) |
| Target remapped 1/2/3 → 0/1/2 | XGBoost `multi:softprob` requires zero-indexed labels |
| Test set locked until Section 8 | Prevents hyperparameter choices from contaminating the test estimate |
| `StandardScaler` on top for LogReg only | Linear models require scaled features; tree models do not |

**Flags for human review:**

1. **[NOTE] Tuning caveat**: Multiple evaluations on the same val set introduce risk of val-set overfitting. Test set used only once to provide unbiased final estimate.
2. **[NOTE] LogReg limitation**: OrdinalEncoder maps nominal categories to integers — not ideal for a linear model. Accepted as a simple baseline only.
3. **[NOTE] Feature importance**: XGBoost `get_score(importance_type='gain')` only includes features that were actually used in a split. Features with zero splits (near-zero variance cols like `veh_any_escooter`) will not appear.

*User to run `03_modelling.ipynb` (kernel restart + run all). Expected outputs: `outputs/feature_importance.png`, `outputs/confusion_matrix_test.png`, `outputs/model_comparison.png`.*

---

### STEP 3 — Post-run findings — 2026-02-26

**Notebook ran successfully. All three output PNGs written to `outputs/` at 00:06.**

---

#### Model performance summary

| Model | Val macro-F1 | Notes |
|---|---|---|
| Dummy (stratified) | 0.3353 | Lower bound |
| Random Forest (300 trees) | 0.3378 | Near-identical to Dummy — see Finding 3 |
| Logistic Regression | 0.3800 | +4.7pp over Dummy; Fatal recall = 67.6% but low precision (4.5%) |
| XGBoost (default, depth=6, lr=0.05, cs=0.8) | 0.4599 | +12.5pp over Dummy |
| XGBoost (tuned, depth=6, lr=0.1, cs=0.7) | **0.4679** | Best val model |

**Best model — XGBoost (tuned) — test set:**

| Class | Precision | Recall | F1 | Support |
|---|---|---|---|---|
| Fatal | 0.193 | 0.225 | **0.208** | 276 |
| Serious | 0.384 | 0.556 | 0.454 | 3,794 |
| Slight | 0.857 | 0.741 | 0.795 | 12,910 |
| **macro avg** | **0.478** | **0.507** | **0.486** | 16,980 |

- Val → Test gap: −0.018 (within expected range — no evidence of val-set overfitting)
- Test macro-F1 (0.4856) slightly exceeds val (0.4679) — Nov/Dec test period may be slightly more predictable than Sep/Oct val period.

**Best hyperparameters (manual grid, 8 combos):**
`max_depth=6, learning_rate=0.1, colsample_bytree=0.7, subsample=0.8, n_estimators=500`

---

#### Finding 1 — XGBoost hit n_estimators cap on every grid combo (IMPROVEMENT NEEDED)

All 8 grid combinations reported `best_iteration=499` — the model was still improving at the
training cutoff of 500 trees. This means early stopping never triggered: the model is
under-trained relative to the tree budget.

**Impact**: val macro-F1 may be understated; actual optimum is somewhere above 500 trees.

**Recommended fix**: re-run best config with `n_estimators=2000` and
`early_stopping_rounds=30`. This is a single run at the best params, not a full grid re-search.

---

#### Finding 2 — Random Forest failed (near-Dummy performance)

RF val macro-F1 = 0.3378 vs Dummy 0.3353 — functionally identical.

| Class | RF F1 |
|---|---|
| Fatal | 0.026 (recall: 1.3%) |
| Serious | 0.123 |
| Slight | 0.864 |

RF with `class_weight='balanced'` and default depth converged to predicting almost entirely
Slight (accuracy 76.3% but macro-F1 = 0.34). The class-weight penalty was insufficient to
overcome the dominance of the majority class in deep, fully-grown trees. RF performance is not
surprising given the severe imbalance; XGBoost's gradient-based optimisation handles this better.

**This is not a problem for the final result** — XGBoost is clearly the superior model and RF
serves its role as a baseline data point. The RF failure is itself a finding worth discussing in
the report (why gradient boosting handles imbalance better than bagging).

---

#### Finding 3 — `did_police_officer_attend_scene_of_accident` is XGBoost's top feature (FLAG)

**XGBoost top 10 by gain:**
1. `did_police_officer_attend_scene_of_accident`
2. `veh_any_left_carriageway`
3. `speed_limit`
4. `cas_type_mode`
5. `urban_or_rural_area`
6. `cas_count`
7. `cas_n_pedestrians`
8. `veh_manoeuvre_mode`
9. `veh_vehicle_age_mean_is_nan`
10. `cas_n_drivers`

**RF top 10 by impurity:**
1. `cas_age_mean`
2. `veh_engine_cc_mean`
3. `cas_age_min`
4. `veh_driver_age_mean`
5. `hour_of_day`
6. `police_force`
7. `veh_vehicle_age_mean`
8. `did_police_officer_attend_scene_of_accident`
9. `veh_driver_imd_mean`
10. `veh_manoeuvre_mode`

**Police attendance flag**: `did_police_officer_attend_scene_of_accident` is recorded after
the event and is correlated with severity (police attend fatal/serious collisions more readily).
In a real-time prediction context (dispatching help before outcome is known) this would be leakage.
For retrospective STATS19 analysis (classifying a collision record), it is a legitimate recorded
field. **Recommended action: discuss in report, note the ambiguity; optionally re-run with
this feature removed to quantify its contribution.** If test macro-F1 drops substantially after
removal, that is worth reporting.

**`police_force` in RF top 6** — 45 geographic codes acting as a location proxy. Not leakage;
reflects systematic differences in road networks across police force areas. Acceptable as a feature.

**Expected top features that appeared**: `speed_limit`, `urban_or_rural_area`, `hour_of_day`,
`veh_vehicle_age_mean_is_nan` — consistent with EDA findings from Step 2.

---

#### Finding 4 — Fatal recall = 22.5% (high risk of missed fatalities)

Test set: 276 Fatal cases. Model correctly predicted 62 (22.5%); missed 214 (77.5%).
Of missed Fatals: 76.6% were predicted Serious, 23.4% Slight.

**Comparison between correctly-identified and missed Fatal cases:**

| Feature | Correct Fatal | Missed Fatal | Difference |
|---|---|---|---|
| `speed_limit` | 50.5 mph | 42.8 mph | +7.7 mph |
| `urban_or_rural_area` | 1.71 (more rural) | 1.52 (more urban) | +0.19 |
| `cas_age_min` | 49.1 | 45.6 | +3.5 |

Correctly identified Fatals tend to occur at higher speeds on rural roads — the "textbook" fatal
pattern. Missed Fatals tend to be lower-speed urban collisions, which are harder to distinguish
from Serious without more granular context (pedestrian struck at 30 mph, for example, can be fatal
despite low speed limit).

**Recommended improvement**: threshold analysis for the Fatal class — instead of using argmax
of predicted probabilities, predict Fatal if P(Fatal) > threshold (e.g. 0.05). This trades
precision for recall. Worth including in Section 8 / 9 as a sensitivity analysis.

---

#### Summary — improvements to implement before finalising Step 3

| Priority | Action | Expected benefit |
|---|---|---|
| **High** | Re-run best XGBoost with `n_estimators=2000`, `early_stopping_rounds=30` | Model was underfitting at 500 trees; expect +1–3pp macro-F1 |
| **Medium** | Add Fatal threshold analysis in Section 8/9 | Shows model can be calibrated for higher recall at cost of precision |
| **Low / report** | Re-run with `did_police_officer_attend_scene_of_accident` removed | Quantifies contribution of near-leakage feature; good report discussion point |

#### Improvements implemented — 2026-02-26

| Change | Cells modified |
|---|---|
| `n_estimators` 500 → 2000, `early_stopping_rounds` 20 → 30 in XGBoost base (Section 5) | `nb03-14` |
| Same change applied to full grid search (Section 6) | `nb03-16` |
| New cell: Fatal threshold calibration analysis — P(Fatal) sweep 0.01–0.40, precision/recall/F1 plot, saved to `threshold_analysis.png` | `fp4m8a3k35c` (after nb03-20) |
| New cell: Police attendance ablation — retrain best XGBoost without `did_police_officer_attend_scene_of_accident`, compare test macro-F1 | `1dmt4qcu5ii` (after nb03-22) |

*User to restart kernel and re-run `03_modelling.ipynb`. Key outputs to check: (1) `best_iteration` < 2000 for all grid combos — confirms early stopping now triggering; (2) threshold analysis PNG; (3) ablation macro-F1 drop.*

---

### STEP 3 — Second run findings (post n_estimators fix) — 2026-02-26

**Notebook re-run after n_estimators 500→2000 change.**

#### Model performance — updated

| Model | Val macro-F1 | Change |
|---|---|---|
| Dummy (stratified) | 0.3353 | — |
| Random Forest (300 trees) | 0.3378 | — |
| Logistic Regression | 0.3800 | — |
| XGBoost (default) | 0.4687 | **+0.009 vs first run** (was 0.4599) |
| XGBoost (tuned) | 0.4697 | **+0.002 vs first run** (was 0.4679) |

**XGBoost base best_iteration: 1888** (was 499 = cap) — early stopping now triggered. Confirms the 500-tree model was genuinely underfitting.

**Best hyperparameters shifted**: `lr=0.1, cs=0.7` (run 1) → `lr=0.05, cs=0.7` (run 2). With a longer training budget, the slower learning rate prevailed.

---

#### Finding 1 — Test set regression (val-set overfitting in tuning)

| Metric | Run 1 (500 trees) | Run 2 (2000 trees) | Change |
|---|---|---|---|
| Val macro-F1 (best model) | 0.4679 | 0.4697 | +0.002 |
| **Test macro-F1** | **0.4856** | **0.4648** | **−0.021** |
| Test Fatal recall | 22.5% | 9.4% | −13.1pp |
| Test Fatal F1 | 0.208 | 0.134 | −0.074 |

**Root cause**: the tuning grid selected `lr=0.05` over `lr=0.1` by +0.004 val macro-F1. The slower model learned more patterns specific to the Sep–Oct val period that did not generalise to Nov–Dec test. This is a direct consequence of fixing one val period for repeated grid evaluations — a known limitation documented in the notebook's Section 6 caveat. **This is an academically important finding for the report.**

The run-1 model (`lr=0.1`) was more regularised (fewer effective parameters due to capping at 500 trees) and generalised better across the temporal boundary.

#### Finding 2 — Best combo still near n_estimators cap

Grid search `best_iter` values with n_estimators=2000:

| Config | best_iter | Converged? |
|---|---|---|
| depth=6, lr=0.05, cs=0.7 (BEST) | 1988 | No — still at cap |
| depth=6, lr=0.05, cs=0.9 | 1890 | Yes (1890+30=1920 < 2000) |
| depth=6, lr=0.10, cs=0.7 | 1174 | Yes |
| depth=6, lr=0.10, cs=0.9 | 1022 | Yes |
| depth=4 combos | 1998–1999 | No |

The winning config (depth=6, lr=0.05) needs ~2000+ trees to fully converge. However, the val macro-F1 gain from going to 3000+ trees would be marginal (model peaked at round 1988 and started degrading; early stopping would fire at round 2018). **Decision: no further increase.** Depth=4 combos are clearly inferior regardless of tree count.

#### Finding 3 — Threshold analysis (val-set selection)

Previous cell swept thresholds on the test set — invalid for threshold selection (test data used to choose a hyperparameter). **Fixed**: revised cell now sweeps val set to find optimal threshold, then applies to test set.

From the test-only table (for reference before the fix):

| Threshold | Fatal Prec | Fatal Rec | Fatal F1 | Test Macro-F1 |
|---|---|---|---|---|
| argmax (default) | 0.234 | 0.094 | 0.134 | 0.4648 |
| 0.05 | 0.113 | 0.489 | 0.183 | 0.4609 |
| 0.08 | 0.140 | 0.409 | 0.208 | 0.4765 |
| 0.20 | 0.192 | 0.236 | 0.211 | 0.4861 |

Key pattern: **lowering the threshold substantially increases Fatal recall** (from 9.4% to 40.9% at thr=0.08). The argmax default requires P(Fatal) to be the largest of all three probabilities — given the model rarely assigns high P(Fatal), this is an extremely high effective bar. The val-set–selected threshold will be the valid operating point.

**Bug / process note**: the original threshold cell used `X_test_proc` probabilities for both sweeping and selecting the threshold. This is a subtle form of test-set leakage — the threshold chosen by looking at test outcomes would appear to perform well simply because it was optimised on those outcomes. Fixed by separating val-set sweep (for selection) from test-set sweep (for reporting).

#### Finding 4 — Police attendance ablation

| | Test macro-F1 |
|---|---|
| With `did_police_officer_attend_scene_of_accident` | 0.4648 |
| Without (ablation) | 0.4662 |
| Contribution | **−0.001** (slightly harmful on test) |

The feature is XGBoost's #1 feature by gain on the training+val period, but contributes nothing on the test period. This supports the near-leakage hypothesis: the feature acts as a temporal proxy for severity patterns in the training data that do not generalise.

**For the report**: argue that this feature should be excluded in a production setting (unavailable at dispatch time) and that its inclusion in the exploratory model neither helps nor hurts meaningfully — the ablation result is near-zero.

---

#### Changes made after second run analysis — 2026-02-26

| Change | Cell | Reason |
|---|---|---|
| Rewrote threshold analysis cell | `fp4m8a3k35c` | Fix test-set leakage in threshold selection: now sweeps val, selects optimal threshold on val, applies to test; reports calibrated test classification report |

*User to restart kernel and re-run. Key things to note after re-run: (1) optimal threshold value (from val sweep); (2) calibrated test macro-F1 vs default 0.4648; (3) Fatal recall at calibrated threshold.*

---

## STEP 3 — Feature & model improvements — 2026-02-26

### Changes implemented

**`02_preparation.ipynb` — Section 7.5a extended**

Added `day_of_week` (0=Mon … 6=Sun) and `month` (1–12) extracted from the `date` column before the chronological split. Rationale:
- Weekend nights (Friday/Saturday) have substantially different collision profiles
- December seasonal effects (ice, reduced visibility) vs July (higher traffic volumes)
- These are free features — no new data required, no leakage risk (`date` is already in the dataset)
- Column count: 65 → **67** (2 non-feature + 1 target + 64 model features)

**`03_modelling.ipynb` — three additions**

| Addition | Location | Rationale |
|---|---|---|
| LightGBM import + aliases (`lgb_early_stop`, `lgb_log_eval`) | cell `nb03-01` | Required for LightGBM training |
| **Section 5b — LightGBM initial run** | cells `a2308exb64k` (markdown) + `hzte4y9ae1` (code) | Leaf-wise growth, native `class_weight='balanced'`, direct comparison to XGBoost on same preprocessed data |
| **Section 6b — `min_child_weight` sweep** | cell `pwwcnkqs7m` (after grid search) | Sweeps mcw=[1, 5, 20, 50] using best depth/lr/cs from grid; automatically updates `best_xgb` and `best_params` if improvement found |

**`requirements.txt`** — added `lightgbm==4.6.0`

### LightGBM design notes

| Param | Value | XGBoost equivalent |
|---|---|---|
| `num_leaves=63` | 2^6−1 | `max_depth=6` (level-wise) |
| `class_weight='balanced'` | Native | `compute_sample_weight('balanced')` |
| `min_child_samples=20` | Leaf size floor | `min_child_weight` default=1 |
| `subsample_freq=1` | Required for subsample | — |
| Early stopping | `lgb_early_stop(30)` callback | `early_stopping_rounds=30` |

### What to look for after re-run

1. `02_preparation.ipynb` — parquet output should be 67 columns (was 65)
2. `03_modelling.ipynb` — LightGBM val macro-F1 vs XGBoost (0.4697). If LightGBM is meaningfully higher, it becomes the headline model.
3. `min_child_weight` sweep — check if any mcw > 1 improves val macro-F1. If mcw=20 or 50 helps, it confirms the model was overfitting to sparse Fatal leaves.
4. Threshold calibration — runs on the new (higher-feature-count) best model.

### Run order

1. `02_preparation.ipynb` — kernel restart + run all → new 67-col parquets
2. `03_modelling.ipynb` — kernel restart + run all → updated results with LightGBM + mcw sweep

---

## STEP 3 — Feature quality optimisation — 2026-02-26

**Motivation**: feature set audit identified redundancies, zero-variance columns, a perfectly collinear aggregate, and four new binary flags with measurable Fatal-rate signal. All changes applied before re-run.

### Features removed (6 columns; 67 → 65 total, 64 → 62 model features)

| Column | Reason |
|---|---|
| `did_police_officer_attend_scene_of_accident` | Near-leakage: police attendance is correlated with severity (police attend fatal/serious collisions more readily). Ablation in Section 9 confirmed contribution = −0.001 (zero net effect). Removed for methodological integrity; discussed in report as near-leakage example. |
| `cas_count` | Perfect linear combination: `cas_count = cas_n_drivers + cas_n_passengers + cas_n_pedestrians` (verified computationally, 100% match). Redundant; the three sub-counts are more informative than the sum. |
| `cas_any_bus_passenger` | 99.9% zeros in 2024 data — near-zero variance. Provides no discriminative signal; wastes a tree split. |
| `cas_any_road_worker` | 100% zeros in 2024 data — zero variance. All-zero column cannot contribute to any split. |
| `veh_vehicle_age_mean_is_nan` | r = 0.998 with `veh_engine_cc_mean_is_nan`. These two indicators flag the same set of records (electric/unregistered vehicles). Retaining both adds noise without new signal; removed from `NAN_INDICATOR_COLS` — indicator no longer generated. Base column `veh_vehicle_age_mean` is retained. |
| `veh_propulsion_mode_is_nan` | r = 0.998 with `veh_engine_cc_mean_is_nan`. Same rationale as above. Indicator no longer generated; base column `veh_propulsion_mode` is retained. |

### Features added (5 columns)

| Column | Source | Fatal-rate signal | Rationale |
|---|---|---|---|
| `is_high_speed` | `speed_limit >= 60` | **5.8% vs 1.5% baseline (3.8×)** | Speed limit is the strongest numeric predictor; a threshold binary amplifies the high-speed signal and is interpretable |
| `is_night` | `hour_of_day` ∈ {22,23,0,1,2,3,4,5} | **3.3% vs 1.5% (2.2×)** | Night band identified as the highest-Fatal hour group in Step 2; binary flag for clear threshold semantics |
| `cas_has_pedestrian` | `cas_n_pedestrians > 0` | **2.3% vs 1.5% (1.5×)** | Pedestrian involvement is associated with higher Fatal rate; continuous count already present but binary flag concentrates the signal |
| `is_weekend` | `day_of_week >= 5` | **~1.4×** | Weekend nights (Friday/Saturday) have different risk profiles (increased alcohol-related collisions); simple flag captures the main contrast |
| `second_road_class_is_nan` | `second_road_class` NaN (~10.7%) | Structural absence | Single-road collisions have no second road; missingness pattern may correlate with junction type and hence severity; consistent with policy of generating _is_nan for >10% missing columns |

### Notebook changes

**`02_preparation.ipynb`**

| Cell | Change |
|---|---|
| `qyq17kd8y1c` (Section 7.5a) | Added 4 binary flag columns: `is_high_speed`, `is_night`, `cas_has_pedestrian`, `is_weekend` |
| `80o6y63edrg` (Section 7.5c) | `NAN_INDICATOR_COLS` reduced from 8 to 7: removed `veh_vehicle_age_mean` and `veh_propulsion_mode`; added `second_road_class` |
| `2rcb0bzvnof` (Section 7.5d) | `NON_FEATURE_DROP` extended with 4 new entries: `did_police_officer_attend_scene_of_accident`, `cas_any_road_worker`, `cas_any_bus_passenger`, `cas_count` |

**`03_modelling.ipynb`**

| Cell | Change |
|---|---|
| `nb03-06` (Preprocessing) | Extended `IS_NAN_COLS` pattern matching: `c.endswith('_is_nan') or c.startswith('is_') or c.startswith('cas_has_')` — routes new binary flags to passthrough transformer (no imputation needed) |

### Column arithmetic

| Step | Count |
|---|---|
| After day_of_week + month addition | 67 columns |
| Remove 6 columns | −6 |
| Add 5 columns | +5 |
| **New total** | **65 columns** |
| Non-feature (collision_index, date) | 2 |
| Target (collision_severity) | 1 |
| **Model features** | **62** |

### Updated `outputs/feature_descriptions.*`

Both `feature_descriptions.md` and `feature_descriptions.csv` regenerated to reflect the 65-column schema:
- 6 removed columns moved to "Dropped" or "Removed _is_nan indicators" sections
- 5 new columns added with descriptions and Fatal-rate uplifts
- Header updated: 67→65 total, 64→62 model features

*Next step: user to run `02_preparation.ipynb` (kernel restart + run all) to generate new 65-column parquets, then run `03_modelling.ipynb` to obtain updated model results.*

---

### STEP 3 — Third run findings (post feature optimisation) — 2026-02-26

**Both notebooks re-run after feature quality changes. 65-column parquets confirmed. Preprocessing split: 22 numeric / 29 categorical / 11 binary (7 `_is_nan` + 4 new `is_*`/`cas_has_*`).**

---

#### Model performance summary

| Model | Val macro-F1 | Change vs run 2 |
|---|---|---|
| Dummy (stratified) | 0.3353 | — |
| Random Forest (300 trees) | 0.3254 | −0.012 (now **below Dummy**) |
| Logistic Regression | 0.3575 | −0.022 |
| XGBoost (default) | 0.4579 | −0.011 |
| LightGBM (untuned) | 0.4614 | new |
| XGBoost (tuned, mcw=5) | **0.4661** | −0.004 |

**Best model — XGBoost (tuned, mcw=5) — test set:**

| Class | Precision | Recall | F1 | Support |
|---|---|---|---|---|
| Fatal | 0.235 | 0.101 | **0.142** | 276 |
| Serious | 0.374 | 0.503 | 0.429 | 3,794 |
| Slight | 0.838 | 0.763 | 0.799 | 12,910 |
| **macro avg** | **0.482** | **0.456** | **0.456** | 16,980 |

- Val macro-F1: 0.4661 → Test macro-F1: **0.4565** (gap = +0.0096 — within expected range ✓)
- Best params: `depth=6, lr=0.1, colsample_bytree=0.7, subsample=0.8, min_child_weight=5, n_estimators=2000`

---

#### Finding 1 — XGBoost default dropped (expected: near-leakage feature removed)

XGBoost default fell from 0.4687 to 0.4579 (−0.011). The most likely cause is removal of
`did_police_officer_attend_scene_of_accident`, which was XGBoost's #1 gain feature in runs 1 and 2.
The drop is acceptable: that feature was near-leakage and contributed 0.0000 net to test
performance in the run-2 ablation. The tuned model partially recovers via mcw optimisation.

---

#### Finding 2 — New binary features enter XGBoost top 10 immediately

**XGBoost top 10 by gain (run 3):**
1. `speed_limit`
2. `veh_any_left_carriageway`
3. `cas_has_pedestrian` ← **new**
4. `is_night` ← **new**
5. `urban_or_rural_area`
6. `cas_n_pedestrians`
7. `is_high_speed` ← **new**
8. `cas_type_mode`
9. `cas_n_drivers`
10. `veh_count`

Three of the four new binary flags entered the top 10. `cas_has_pedestrian` (#3) and `is_night`
(#4) are particularly prominent — the binary thresholding concentrates signal that the underlying
continuous features (`cas_n_pedestrians`, `hour_of_day`) expressed less efficiently.
`is_weekend` did not enter the top 10 (weaker signal, likely subsumed by `hour_of_day`).

**RF top 10 by impurity (run 3):** `cas_age_mean`, `veh_engine_cc_mean`, `cas_age_min`,
`veh_driver_age_mean`, `police_force`, `hour_of_day`, `veh_vehicle_age_mean`, `veh_manoeuvre_mode`,
`veh_driver_imd_mean`, `veh_dir_to_mode` — binary flags absent (RF impurity favours high-variance
continuous features).

---

#### Finding 3 — min_child_weight=5 is marginally better; 20/50 degrade

| mcw | Val macro-F1 | best_iter |
|---|---|---|
| 1 (default) | 0.4647 | 924 |
| **5** | **0.4661** | 1,066 |
| 20 | 0.4535 | 929 |
| 50 | 0.4540 | 1,069 |

mcw=5 gives a small but real improvement (+0.0014). mcw=20 and 50 degrade significantly — the
Fatal class, with sample weight ≈ 22×, can still form valid leaves at these thresholds so the
regularisation is too strong. The sweet spot is a small positive value just above the default.

---

#### Finding 4 — LightGBM competitive but untuned

LightGBM val macro-F1 = 0.4614 using mirror parameters of XGBoost (no independent tuning):
- Beats XGBoost default (0.4579) without any tuning
- Converged at best_iter=1309 (XGBoost tuned converged at 924 — same lr=0.05 but leaf-wise growth
  selects more splits)

The current LightGBM uses `num_leaves=63` (equivalent to XGBoost `max_depth=6` level-wise).
Increasing `num_leaves` to 127 or using `learning_rate=0.1` could push it past XGBoost tuned.

---

#### Finding 5 — Threshold calibration: optimal threshold at sweep boundary (FLAG)

From val-set sweep (thresholds 0.01–0.40):
- **Val-optimal threshold selected: 0.40** — the maximum of the sweep range
- Val macro-F1 at default argmax = 0.4661; at thr=0.40 = 0.4661 (identical — curve still rising)
- Test macro-F1 at thr=0.40 = 0.4593 (modest improvement vs default 0.4565, +0.0028)
- Test Fatal recall at thr=0.40 = 10.9% vs default 10.1% (≈3 additional Fatal correctly identified)

The optimal threshold landing at the boundary indicates the val macro-F1 curve has not peaked
within 0.01–0.40. The model assigns very low P(Fatal) scores — even at 0.40, very few cases are
reclassified. **The sweep upper bound should be extended to 0.60–0.70** to find the true optimum.

---

#### Finding 6 — Ablation cell is now a no-op

The Section 9b ablation tests removing `did_police_officer_attend_scene_of_accident`, but this
column was dropped from the parquet in Section 7.5d. It is not in `FEATURE_COLS`, so
`FEAT_COLS_ABL == FEATURE_COLS` — both sub-models are identical. Output shows contribution = 0.0000.
This is mathematically correct but uninformative. The cell should be repurposed or removed.

---

#### Finding 7 — Random Forest now below Dummy

RF val macro-F1 = 0.3254 < Dummy 0.3353. The pattern worsened after removing `cas_count` (an
aggregate that RF splits on readily) and the police feature. RF continues to predict almost
entirely Slight, confirming that `class_weight='balanced'` is insufficient to overcome the 74.8%
Slight majority with bagging. This is a report finding: gradient boosting handles severe class
imbalance better than Random Forest for this dataset.

---

#### Error analysis — Fatal misclassification (run 3)

Fatal cases in test set: 276 (same as runs 1 and 2)

| Group | Count | % of all Fatal |
|---|---|---|
| Correctly predicted Fatal | 28 | 10.1% |
| Missed (→ Serious) | 174 | 70.2% of missed |
| Missed (→ Slight) | 74 | 29.8% of missed |

| Feature | Correct Fatal | Missed Fatal | Difference |
|---|---|---|---|
| `speed_limit` | 55.7 mph | 43.2 mph | +12.5 mph |
| `urban_or_rural_area` | 1.79 (more rural) | 1.54 (more urban) | +0.25 |
| `cas_age_min` | 48.8 | 46.1 | +2.7 |
| `veh_driver_age_mean` | 42.2 | 45.6 | −3.4 |

The pattern from run 1 persists and is more pronounced: correctly-identified Fatals tend to be
high-speed rural collisions (the "textbook" fatal profile). Missed Fatals are lower-speed urban
collisions that are genuinely hard to distinguish from Serious without additional context.

---

#### Summary — improvements to consider for next iteration

| Priority | Action | Rationale |
|---|---|---|
| **High** | Extend threshold sweep upper bound from 0.40 → 0.70 | Current optimal lands at boundary; true peak not yet found |
| **High** | Repurpose or remove ablation cell (Section 9b) | Cell is a no-op since police feature already removed in prep |
| **Medium** | Tune LightGBM: try `num_leaves=127`, `learning_rate=0.1` | Untuned LightGBM already beats XGBoost default; independent tuning may push past XGBoost tuned |
| **Low** | Add `max_depth=8` to grid search | Current best is depth=6; testing 8 is a two-line change |

*Next step: user decides which of the above improvements to implement.*

---

---

## STEP 4 — Project Assessment & Code Fixes — 2026-02-26

### Interaction summary

**User prompt (verbatim):** *"checkout the agent log, and any other files that may be use to you. i would like you to explore the project from top until this stage. is the dataset good? am i on the right track? becaues the final dataset has huge class imbalance, and the final f1 scores of the models are not very good, im starting to doubt the direction of this study? does the research question make sense?"*

**What the agent did:**
- Read all three notebooks (`01_eda.ipynb`, `02_preparation.ipynb`, `03_modelling.ipynb`), the full agent log, `README.md`, `column_decisions.md`, `feature_descriptions.md`, and the coursework brief PDF
- Produced a structured project assessment covering: research question validity, dataset quality, class imbalance handling, F1 score interpretation, remaining work before deadline, and report framing recommendations
- Identified two code issues to fix from the previous run and implemented both

---

### Assessment conclusions

**Research question:** Valid and well-motivated. Predicting road collision severity (Fatal / Serious / Slight) from STATS19 features is an established problem in transport safety analytics (the DfT publishes its own adjusted severity models for the same purpose). The coursework brief asks for end-to-end ML methodology; it does not require solving an unsolved problem.

**Dataset quality:** Excellent. Official UK DfT mandatory reporting data; 100,927 collisions; 62 model features spanning road, vehicle, casualty, and environmental dimensions; rigorous leakage removal; chronological split enforced throughout. No issues found.

**Class imbalance (Fatal ~1.5%):** Intrinsic to the real world, not a study design flaw. Fatal collisions are rare by definition (UK 2024: ~1,700 deaths / ~155,000 casualties = ~1.1%). The methodological response is correct:
- Macro-F1 as primary metric (equal weight to all three classes)
- `class_weight='balanced'` / `compute_sample_weight('balanced')` applied to all models
- Threshold calibration implemented in Section 8b

With only 276 Fatal cases in the test set, the Fatal class will always have high variance — this is a small-sample problem, not a methodology problem.

**F1 scores (~0.46 macro):** Expected and defensible.

| Model | Val macro-F1 | Note |
|---|---|---|
| Dummy baseline | 0.335 | Lower bound |
| XGBoost (tuned) | 0.466 | Best val model |
| XGBoost (test) | 0.456 | Val→test gap = 0.010 ✓ |

Best model is **~40% better than the dummy baseline** relative to chance. Val→test gap of 0.010 is within expected range — no overfitting. Road severity prediction is genuinely hard because severity is partly determined by post-crash factors unobserved in STATS19 (impact geometry, seatbelt use, occupant health, emergency response time, hospital distance). The error analysis confirms this: the model correctly identifies "textbook fatals" (high-speed rural, mean ~56 mph) but misses ambiguous low-speed urban fatals (~43 mph) that are genuinely hard to distinguish from Serious without additional context.

Random Forest performing **below Dummy** (0.325 vs 0.335) is a legitimate finding: bagging with `class_weight='balanced'` is insufficient to overcome 74.8% Slight majority; gradient boosting with early stopping handles it substantially better.

**Verdict:** Do not change direction. The study is methodologically sound and the results are interpretable and defensible.

---

### Code issues identified and fixed — 2026-02-26

#### Fix 1 — Threshold sweep upper bound (cell `fp4m8a3k35c`)

**Problem:** The threshold sweep range was `np.arange(0.01, 0.41, 0.01)` (0.01 to 0.40). After the previous run the optimal threshold was reported as **0.40 — exactly the upper boundary** of the sweep range. This means the val macro-F1 curve had not yet peaked; the true optimum was somewhere above 0.40 but the sweep never reached it.

**Fix:** Changed `np.arange(0.01, 0.41, 0.01)` → `np.arange(0.01, 0.71, 0.01)` (extends range to 0.70). Added explanatory comment documenting why the original range was insufficient.

*Human to verify after re-run: (1) optimal threshold is no longer at the boundary; (2) the val macro-F1 curve has a visible interior peak in the plot.*

#### Fix 2 — Ablation cell repurposed (cell `1dmt4qcu5ii`)

**Problem:** The ablation in Section 9b tested removing `did_police_officer_attend_scene_of_accident`. However, this column was already removed from the parquets in `02_preparation.ipynb` Section 7.5d (near-leakage finding from Step 3). As a result, `FEAT_COLS_ABL == FEATURE_COLS` — both sub-models were identical and the output always showed contribution = 0.0000. The cell was a silent no-op that produced meaningless results without any error.

**Fix:** Replaced the cell entirely. New ablation removes **`speed_limit` and `is_high_speed`** — the #1 XGBoost feature by gain and its derived binary counterpart. Framed as "complete speed information removal":
- `ABL_FEATS = ['speed_limit', 'is_high_speed']`
- Both must be removed together: keeping `is_high_speed` while removing `speed_limit` would leave residual speed signal in the model, making the ablation incomplete
- The BIN_ABL list is constructed from `IS_NAN_COLS` filtered to `FEAT_COLS_ABL`, which correctly excludes `is_high_speed` automatically
- Comment block explains the context (why the previous version was a no-op) for reproducibility

*Human to verify after re-run: (1) contribution is clearly positive (not 0.0000); (2) Fatal recall drops without speed features (Fatal mean 47 mph vs Slight mean 35 mph — speed is the primary discriminator).*

---

### Changes made to notebooks

| Notebook | Cell | Change |
|---|---|---|
| `03_modelling.ipynb` | `fp4m8a3k35c` | Threshold sweep upper bound: `0.41` → `0.71`; added explanatory comment |
| `03_modelling.ipynb` | `1dmt4qcu5ii` | Entire cell rewritten: police attendance ablation (no-op) → speed information ablation (`speed_limit` + `is_high_speed`) |

**No changes to `02_preparation.ipynb` or parquet outputs.** These fixes only affect Section 8b and Section 9b of the modelling notebook; all upstream cells and results are unaffected.

---

### Remaining before deadline (03/03/2026)

| Item | Priority |
|---|---|
| Re-run `03_modelling.ipynb` to obtain results from both fixes | High |
| 2000-word report | Critical — main remaining deliverable |
| Report must include: problem framing, EDA findings, preparation decisions, model comparison, error analysis, model card, one agent-caught mistake | Required by brief |
| The threshold test-set leakage bug (Step 3, Finding 3) is the recommended "agent-made mistake" example for the report | Good example ready |

---

## STEP 5 — Fourth run results (post STEP 4 fixes) — 2026-02-26

### Environment fix: venv not portable across laptops

The project `.venv` was created on Laptop A (Python 3.12 at `C:\...\Python312\python.exe`). On Laptop B that path does not exist — the venv is broken. VSCode's "Install ipykernel" button also failed.

**Resolution:**
- `.venv` excluded from OneDrive sync on Laptop B (freed up space via File Explorer)
- New local venv created at `C:\venvs\msin0097` using Python 3.13 (available on Laptop B)
- `requirements.txt` installed: `& "C:\venvs\msin0097\Scripts\python.exe" -m pip install -r requirements.txt`
- ipykernel registered: `& "C:\venvs\msin0097\Scripts\python.exe" -m ipykernel install --user --name msin0097 --display-name "Python (MSIN0097)"`

**Lesson:** venvs are machine-local and should never be synced via OneDrive. The shared artefact is `requirements.txt`. Each machine maintains its own venv.

---

### Fourth run results — `03_modelling.ipynb`

**Notebook re-run after both STEP 4 fixes: threshold sweep extended (0.01–0.70) and ablation repurposed to speed information.**

#### Model performance summary

| Model | Val macro-F1 |
|---|---|
| Random Forest (300 trees) | 0.3254 |
| Dummy (stratified) | 0.3353 |
| Logistic Regression | 0.3575 |
| LightGBM | 0.4614 |
| XGBoost (tuned) | 0.4650 |
| XGBoost (default) | 0.4657 |

**Best hyperparameters (tuned XGBoost):** `colsample_bytree=0.7, learning_rate=0.05, max_depth=6, n_estimators=2000, subsample=0.8, min_child_weight=1`

**`min_child_weight` sweep:** mcw=1 optimal (val macro-F1=0.4650); mcw=5/20/50 all degraded. No improvement vs default — different from run 3 where mcw=5 was marginally better. Likely due to slightly different best_params selected.

---

#### Final test set evaluation (default argmax, Section 8)

| Class | Precision | Recall | F1 | Support |
|---|---|---|---|---|
| Fatal | 0.276 | 0.105 | 0.152 | 276 |
| Serious | 0.377 | 0.508 | 0.433 | 3,794 |
| Slight | 0.840 | 0.764 | 0.800 | 12,910 |
| **macro avg** | **0.498** | **0.459** | **0.462** | 16,980 |

Val macro-F1: 0.4650 → Test macro-F1: **0.4618** | Val→Test gap: **+0.0033** ✓ (within expected range)

---

#### Finding 1 — Threshold calibration: interior peak found ✓ (Section 8b)

Fix verified. Optimal threshold from val-set sweep: **0.32** — no longer at the sweep boundary. The true peak was within range.

| Metric | Default argmax | Calibrated (thr=0.32) | Change |
|---|---|---|---|
| Val macro-F1 | 0.4650 | 0.4699 | +0.0049 |
| Test macro-F1 | 0.4618 | **0.4701** | **+0.0083** |
| Test Fatal recall | 10.5% | 13.8% | +3.3pp |
| Test Fatal precision | 27.6% | 25.9% | −1.7pp |
| Test Fatal F1 | 0.152 | **0.180** | +0.028 |

**Best final result: calibrated XGBoost at thr=0.32, test macro-F1 = 0.4701.**

Calibrated classification report (thr=0.32):

| Class | Precision | Recall | F1 |
|---|---|---|---|
| Fatal | 0.259 | 0.138 | 0.180 |
| Serious | 0.376 | 0.504 | 0.430 |
| Slight | 0.840 | 0.764 | 0.800 |
| **macro avg** | **0.491** | **0.469** | **0.470** |

---

#### Finding 2 — Speed information ablation (Section 9b)

Fix verified. Contribution is clearly non-zero (+0.0069), confirming speed is a meaningful predictor.

| | Test macro-F1 |
|---|---|
| With `speed_limit` + `is_high_speed` | 0.4618 |
| Without (ablation) | 0.4548 |
| **Contribution** | **+0.0069** |

Fatal F1 without speed: 0.129 (vs 0.152 with speed) — Fatal recall drops from 10.5% to 8.7%. Speed is the primary discriminator between Fatal and non-Fatal collisions (mean speed for correctly-identified Fatals = 54.8 mph vs 43.3 mph for missed Fatals).

---

#### Finding 3 — Error analysis (Section 9)

Fatal cases in test set: 276

| Group | Count | % of Fatal |
|---|---|---|
| Correctly predicted | 29 | 10.5% |
| Missed → Serious | 178 | 64.5% |
| Missed → Slight | 69 | 25.0% |

| Feature | Correct Fatal | Missed Fatal | Difference |
|---|---|---|---|
| `speed_limit` | 54.83 mph | 43.28 mph | **+11.55 mph** |
| `urban_or_rural_area` | 1.76 (more rural) | 1.54 (more urban) | +0.22 |
| `veh_driver_age_mean` | 40.90 | 45.73 | −4.83 |
| `cas_age_min` | 43.45 | 46.70 | −3.25 |

Pattern consistent across all four runs: correctly-identified Fatals are high-speed rural collisions; missed Fatals are lower-speed urban collisions genuinely hard to distinguish from Serious.

---

#### Summary — final model state

| Model | Val macro-F1 | Test macro-F1 | Notes |
|---|---|---|---|
| Dummy baseline | 0.3353 | — | Lower bound |
| XGBoost (tuned, default threshold) | 0.4650 | 0.4618 | Val→Test gap +0.0033 ✓ |
| **XGBoost (tuned, thr=0.32)** | 0.4699 | **0.4701** | **Best final result** |

---

### Remaining before deadline (03/03/2026)

| Item | Priority |
|---|---|
| **2000-word report** | **Critical — only remaining deliverable** |
| Report must include: problem framing, EDA findings, preparation decisions, model comparison, error analysis, model card, one agent-caught mistake | Required by brief |
| Recommended mistake example for report: threshold test-set leakage bug (Step 3, Finding 3) | Ready |

---

## STEP 6 — EDA Expansion & Output Folder Restructure — 2026-02-26

### What was done

Two parallel changes: (1) `outputs/` folder split into four semantic sub-folders; (2) `01_eda.ipynb` extended with three new analytical sections.

---

### Folder restructure

**Before:** all 18 files in a flat `outputs/` directory.

**After:**
```
outputs/
├── eda/      ← all EDA PNGs + new summary stats CSV
├── data/     ← train/val/test.parquet, categorical_cols.json, exclude_from_x.json
├── models/   ← feature_importance.png, confusion_matrix_test.png, threshold_analysis.png, model_comparison.png
└── docs/     ← column_decisions.md, feature_descriptions.md, feature_descriptions.csv
```

Existing files moved immediately via Python `shutil.move`. Two EDA PNGs (`eda_vehicles_missing.png`, `eda_casualties_missing.png`) were absent from `outputs/` — they will be regenerated on the next `01_eda.ipynb` run.

**Notebook path updates:**

| Notebook | Change |
|---|---|
| `01_eda.ipynb` | `OUTPUTS` → `EDA_DIR = ROOT / 'outputs' / 'eda'`; all 8 savefig paths updated |
| `02_preparation.ipynb` | Added `DATA_DIR = OUTPUTS / 'data'` and `DOCS_DIR = OUTPUTS / 'docs'`; all 6 save paths updated |
| `03_modelling.ipynb` | Added `DATA_DIR = OUTPUTS / 'data'` and `MODELS_DIR = OUTPUTS / 'models'`; all 5 load paths and 4 savefig paths updated |

All changes verified: no stale `OUTPUTS / 'filename.ext'` references remain in any notebook.

---

### New EDA sections added to `01_eda.ipynb` (Section 6)

All three cells use a clean copy (`col_eda`) of the raw Collisions CSV with STATS19 `-1` sentinel replaced by `NaN`. The original `col` DataFrame is not modified.

#### Section 6a — Summary Statistics Table

Groups Collisions by `collision_severity` (1=Fatal, 2=Serious, 3=Slight) and computes mean / median / std / min / max for `speed_limit` and `hour_of_day` (extracted from the `time` column string).

**Output:** `outputs/eda/eda_summary_stats.csv`

Expected findings from the table:
- Fatal mean speed: ~47 mph vs Slight ~35 mph (~+32%)
- Fatal median hour: broadly similar to other classes but night hours show elevated proportion

#### Section 6b — Numeric Feature Distributions

Two-panel figure:
- **Left panel**: box plots of `speed_limit` grouped by Fatal / Serious / Slight (patch_artist, class colours: red/orange/blue; median annotated in mph)
- **Right panel**: 100% stacked bar chart of severity composition by hour of day (0–23), with night band (00–05h, 22–23h) shaded

**Output:** `outputs/eda/eda_numeric_distributions.png`

#### Section 6c — Categorical Feature Breakdowns vs Severity

2×2 grid of 100% stacked horizontal bar charts, one per feature:

| Feature | Categories shown |
|---|---|
| `urban_or_rural_area` | Urban, Rural |
| `light_conditions` | Daylight, Dark–lit, Dark–unlit, Dark–no lighting, Dark–unknown |
| `road_type` | Roundabout, One-way, Dual carriageway, Single carriageway, Slip road |
| `road_surface_conditions` | Dry, Wet/damp, Snow, Frost/ice, Flood |

Bars sorted by Fatal% ascending (highest Fatal at top). Fatal% annotated inside bar where > 1.0%. Row labels include total collision count per category.

**Output:** `outputs/eda/eda_categorical_severity.png`

---

### Run order after changes

| Step | Notebook | What changes |
|---|---|---|
| 1 | `01_eda.ipynb` — kernel restart + run all | Fills `outputs/eda/` with 9 PNGs + `eda_summary_stats.csv` |
| 2 | `02_preparation.ipynb` — kernel restart + run all | Writes parquets/JSON to `outputs/data/`, docs to `outputs/docs/` |
| 3 | `03_modelling.ipynb` — kernel restart + run all | Reads from `outputs/data/`, writes 4 PNGs to `outputs/models/` |

Steps 2 and 3 must run in order (03 reads 02's parquet output). Step 1 is standalone.

---

### Remaining before deadline (03/03/2026)

| Item | Priority |
|---|---|
| Re-run all three notebooks in order to populate new folder structure | High |
| **2000-word report** | **Critical — only remaining deliverable** |
| Report can now reference richer EDA visuals (categorical breakdowns, distributions) | Ready |

---

## STEP 7 — Fifth run (post EDA expansion + folder restructure) — 2026-02-26

### Run summary

All three notebooks re-run in order after STEP 6 changes (EDA expansion + folder restructure).
No changes to `02_preparation.ipynb` modelling logic or `03_modelling.ipynb` — all model results
are identical to STEP 5. This run confirms the folder restructure is complete and all outputs
land in the correct sub-folders.

### Output verification

| Sub-folder | Files present | Status |
|---|---|---|
| `outputs/eda/` | 8 PNGs + `eda_summary_stats.csv` (9 total) | ✓ Complete |
| `outputs/data/` | `train.parquet`, `val.parquet`, `test.parquet`, `categorical_cols.json`, `exclude_from_x.json` | ✓ Complete |
| `outputs/models/` | `feature_importance.png`, `confusion_matrix_test.png`, `threshold_analysis.png`, `model_comparison.png` | ✓ Complete |
| `outputs/docs/` | `column_decisions.md`, `feature_descriptions.md`, `feature_descriptions.csv` | ✓ Complete |

### Two bugs fixed in `01_eda.ipynb` before this run

#### Bug 1 — Missing figure cell (`NameError: name 'fig' is not defined`)

Cell `e0ca2f91` called `fig.savefig(...)` but no preceding cell created the `fig` variable.
Cell `8b165510` (target distribution table) only prints a DataFrame — no figure produced.
A new plotting cell (`oca5drhj8xm`) was inserted between `8b165510` and `e0ca2f91` containing
the `collision_severity` bar chart (Fatal / Serious / Slight with counts and % labels).

#### Bug 2 — `col` → `df_col` in Section 6a (cell `vkz27u2b95`)

`col_eda = col.copy()` → `col_eda = df_col.copy()`. The DataFrame loaded from CSV is `df_col`
throughout the notebook; `col` was undefined and would have raised a second `NameError`.

### Final model state (unchanged from STEP 5)

| Model | Val macro-F1 | Test macro-F1 |
|---|---|---|
| Random Forest (300 trees) | 0.3254 | — |
| Dummy (stratified) | 0.3353 | — |
| Logistic Regression | 0.3575 | — |
| LightGBM (untuned) | 0.4614 | — |
| XGBoost (tuned, default threshold) | 0.4650 | 0.4618 |
| **XGBoost (tuned, thr=0.32)** | **0.4699** | **0.4701** |

Best final result: XGBoost (tuned) with threshold=0.32, test macro-F1 = **0.4701**.

### Assessment: pipeline is complete

All three notebooks run clean end-to-end. All outputs populate the correct sub-folders.
No further code changes are recommended before the deadline.

**Optional (low risk, marginal gain):** LightGBM tuning with `num_leaves=127` — untuned LightGBM
(0.4614) is already close to XGBoost tuned (0.4650); independent tuning may close the gap.
Not required — the current result is submittable.

**Decided against:** correlation table — tree models are immune to multicollinearity; the one
real collinearity issue (r=0.998 `_is_nan` pair) was already caught and fixed in STEP 3;
a 62×62 heatmap is unreadable and adds no actionable information to a 2000-word report.

### Remaining before deadline (03/03/2026)

| Item | Priority |
|---|---|
| **2000-word report** | **Critical — the only remaining deliverable** |
| Report sections: problem framing, EDA, preparation, model comparison, error analysis, model card | Required by brief |
| Agent-mistake example for report: threshold test-set leakage bug (Step 3, Finding 3) | Ready |
| Optional: LightGBM tuning (`num_leaves=127`) | Low |

---

## STEP 8 — Merged Dataset Visualisations in 02_preparation.ipynb — 2026-02-26

### Motivation

User requested richer visualisations of the **complete merged dataset** (all three STATS19 tables
joined) in `02_preparation.ipynb`. The existing `01_eda.ipynb` only inspects tables independently
(pre-join), so cross-table features (vehicle age, driver IMD, casualty type) were not visualised.

### Changes made

**`02_preparation.ipynb` — setup cell `ef4dee1f`**

| Addition | Detail |
|---|---|
| `matplotlib`, `matplotlib.ticker`, `seaborn` imports | Required for new Section 7.6 plots |
| `sns.set_theme(...)` + `plt.rcParams["figure.dpi"] = 120` | Consistent styling |
| `EDA_DIR = OUTPUTS / "eda"` + `mkdir` | Route new PNGs to correct sub-folder |
| `SEV_LABELS`, `SEV_ORDER`, `SEV_COLORS` constants | Shared across all four Section 7.6 cells |

**`02_preparation.ipynb` — new Section 7.6 (5 cells inserted after `2rcb0bzvnof`, before split)**

All cells use `df` at the point after full feature engineering (n=100,927, 65 columns) but
before the chronological split.

| Cell ID | Sub-section | Content | Output |
|---|---|---|---|
| `by03zwulrhm` | Markdown header | Section overview table | — |
| `lx9edsgcgnn` | 7.6a | 2×3 box plots: speed_limit, cas_age_min, veh_driver_age_mean, hour_of_day, veh_engine_cc_mean, veh_driver_imd_mean — by Fatal/Serious/Slight | `prep_numeric_by_severity.png` |
| `1mkzyyg6m0g` | 7.6b | Horizontal bar: Fatal% for each engineered binary flag vs baseline; annotated with multiplier and n | `prep_binary_flags_fatal.png` |
| `wofsjq2ona9` | 7.6c | 2×2 stacked bars: weather_conditions, junction_detail, cas_type_mode, road_type — new features not shown in 01_eda.ipynb Section 6c | `prep_categorical_severity.png` |
| `vh21bgposl` | 7.6d | Missing value profile — colour-coded horizontal bar (blue <10%, orange 10–20%, red >20%); prints columns above 10% threshold | `prep_missing_merged.png` |

### Why these plots are different from 01_eda.ipynb Section 6

`01_eda.ipynb` Section 6 uses only the raw Collisions CSV (pre-join). Section 7.6 uses the
fully merged dataset, enabling:
- Vehicle-level features: `veh_engine_cc_mean`, `veh_driver_age_mean`, `veh_driver_imd_mean`
- Casualty-level feature: `cas_age_min`, `cas_type_mode` (who was involved — driver, passenger, pedestrian)
- Engineered binary flags: `is_high_speed`, `is_night`, `cas_has_pedestrian`, `is_weekend`
- Missing value profile of the full joined dataset (not just individual raw tables)

**Decided against:** correlation table — tree models are immune to multicollinearity; a 62×62
heatmap is unreadable and adds no actionable information to a 2000-word report.

### New output files (generated on next run of `02_preparation.ipynb`)

| File | Location |
|---|---|
| `prep_numeric_by_severity.png` | `outputs/eda/` |
| `prep_binary_flags_fatal.png` | `outputs/eda/` |
| `prep_categorical_severity.png` | `outputs/eda/` |
| `prep_missing_merged.png` | `outputs/eda/` |

### Run order

1. `02_preparation.ipynb` — kernel restart + run all (generates new PNGs + parquets)
2. `03_modelling.ipynb` — kernel restart + run all (reads parquets; model results unchanged)

### Remaining before deadline (03/03/2026)

| Item | Priority |
|---|---|
| **2000-word report** | **Critical — the only remaining deliverable** |
| Re-run `02_preparation.ipynb` to generate new Section 7.6 PNGs | High |
| Optional: LightGBM tuning (`num_leaves=127`) | Low |

---

## STEP 9 — MLP Baseline + Report Visualisations in 03_modelling.ipynb — 2026-02-26

### MLP Neural Network Baseline (Section 5c)

Added `MLPClassifier` (128→64 ReLU, Adam) as Section 5c in `03_modelling.ipynb` (cell `wehso3gdbp8`),
using `X_train_scaled` / `X_val_scaled` (same StandardScaler data as Logistic Regression).

**Results:**

| Metric | Value |
|---|---|
| Training stopped at iteration | 34 (early stopping; max_iter=300) |
| Best internal val score | 0.7541 (accuracy on unweighted internal split) |
| Val macro-F1 | **0.3894** |
| Fatal precision | 0.440 |
| Fatal recall | **4.9%** (11 correct out of 225 Fatal cases) |

**Why MLP underperforms vs gradient boosting:**

1. `MLPClassifier` in sklearn 1.6.1 does not support `class_weight` or `sample_weight` — the 1.5% Fatal class receives zero special treatment, so the model collapses to predicting Slight for almost everything.
2. Tree models (XGBoost, LightGBM) use `compute_sample_weight('balanced')`, giving Fatal cases 22× weight — directly incentivising Fatal identification.
3. Tabular data in general favours gradient boosting over neural networks (Grinsztajn et al., NeurIPS 2022); this result is consistent with the literature.

**Decided against:** class-balanced MLP via oversampling (SMOTE) — adds considerable complexity for marginal gain on a fixed coursework; XGBoost with threshold calibration already achieves acceptable Fatal recall.

### Updated Model Ranking (val macro-F1, descending)

| Rank | Model | Val macro-F1 |
|---|---|---|
| 1 | XGBoost (tuned) | **0.4650** |
| 2 | XGBoost (default) | 0.4657 |
| 3 | LightGBM | 0.4614 |
| 4 | MLP (128→64, no class weight) | 0.3894 |
| 5 | Logistic Regression | 0.3575 |
| 6 | Dummy (stratified) | 0.3353 |
| 7 | Random Forest (300 trees) | 0.3254 |

Final test evaluation: XGBoost (tuned, thr=0.32) → **test macro-F1 = 0.4701**.

### Report Visualisations added (4 changes to `03_modelling.ipynb`)

**Change 1 — Model comparison chart fixed (cell `nb03-24`)**

- Sort descending: best model (XGBoost tuned) now appears at top of chart
- `figsize=(11, 6)`, title fontsize=14, xlabel fontsize=12, annotation fontsize=11
- Baseline vline now explicitly keyed to `RESULTS['Dummy (stratified)']` — robust to dict insertion order

**Change 2 — P(Fatal) probability distribution (new cell `d1bravruulk`, after `fp4m8a3k35c`)**

Histogram of `p_test_thr[:, 0]` (XGBoost test probabilities) split by actual class:
- Red: actual Fatal cases; Grey: actual non-Fatal (Serious/Slight)
- Vertical dashed line at `best_thr` (0.32)
- Shows why default argmax misses Fatals: P(Fatal) is concentrated near zero even for true Fatals
- Saved: `outputs/models/prob_fatal_distribution.png`

**Change 3 — Side-by-side normalised confusion matrices (new cell `yanbvkoedl`, after `d1bravruulk`)**

Two `ConfusionMatrixDisplay` panels with `normalize='true'`:
- Left: default argmax (`y_test_pred`) — Fatal row shows ~10% recall
- Right: calibrated threshold (`y_pred_calibrated`, thr=0.32) — Fatal row shows improved recall
- Row proportions (not counts) make the Fatal improvement visually obvious
- Saved: `outputs/models/confusion_matrix_comparison.png`

**Change 4 — Error analysis grouped bar chart (new cell `ea4zokpqa0i`, after `nb03-22`)**

Horizontal grouped bars comparing Correct vs Missed Fatal cases across 4 key features:
- `speed_limit`: Correct Fatal = 54.8 mph vs Missed Fatal = 43.3 mph (+11.5 mph gap)
- `urban_or_rural_area`: Correct = 1.76 (more rural) vs Missed = 1.54 (more urban)
- `veh_driver_age_mean`: Correct = 40.9 vs Missed = 45.7 (missed fatals have older drivers)
- `cas_age_min`: Correct = 43.4 vs Missed = 46.7
- Mean values annotated on each bar; green=correct, red=missed
- Saved: `outputs/models/error_analysis.png`

### New output files (generated on next notebook run)

| File | Description |
|---|---|
| `outputs/models/model_comparison.png` | Overwritten — descending order, bigger fonts |
| `outputs/models/prob_fatal_distribution.png` | New — P(Fatal) histogram by actual class |
| `outputs/models/confusion_matrix_comparison.png` | New — default vs calibrated threshold |
| `outputs/models/error_analysis.png` | New — correct vs missed Fatal feature comparison |

### Remaining before deadline (03/03/2026)

| Item | Priority |
|---|---|
| **2000-word report** | **Critical — only remaining deliverable** |
| Run `03_modelling.ipynb` (kernel restart + run all) to generate 4 new PNGs | High |
| Optional: LightGBM tuning (`num_leaves=127`) | Low |

---

## STEP 10 — EDA Visualisation Overhaul (2026-02-27)

### Objective

Audit and improve all charts in `outputs/eda/` and the relevant notebook cells. Goals: consistent style, clear labelling, correct data, no misleading panels.

### Approach

- Inspected all existing PNGs as images and cross-referenced the notebook source cells
- Identified issues in each chart (palette inconsistency, invisible Fatal class, near-empty panels, truncated x-axes, redundant legends, y-axis overflow, wrong categorical codes)
- Wrote standalone script `scripts/regenerate_eda_plots.py` to regenerate all charts from raw CSVs + parquets without requiring full notebook re-runs
- Synced all improved code back into `notebooks/01_eda.ipynb` and `notebooks/02_preparation.ipynb`

### Global style decisions (applied to all charts)

- Unified severity palette: Fatal = `#d62728`, Serious = `#ff7f0e`, Slight = `#2ca02c`
- `sns.set_theme(style="whitegrid", palette="muted")`, `font.family = sans-serif`, `axes.titlesize = 14`, `axes.labelsize = 12`
- `sns.despine()` on all axes; no top/right spines
- Severity order consistent: Fatal → Serious → Slight in all legends and bar stacks

### Issues fixed per chart

| Chart | Issue | Fix |
|---|---|---|
| `eda_monthly_collisions.png` | No train/val/test split shading | Added `axvspan` bands + dashed boundary lines + text labels + peak/low annotations |
| `eda_severity_by_month.png` | Fatal class invisible in stacked area; no split markers | Replaced with 2-panel: top = stacked area with markers; bottom = zoomed Fatal% line with fill_between |
| `eda_vehicles_per_collision.png` | x-axis went to 26 (sparse); no count labels | Clipped at "6+"; added count + % labels on each bar |
| `eda_casualties_per_collision.png` | Same sparse x-axis issue | Clipped at "5+"; added count + % labels |
| `eda_collisions_missing.png` | Near-empty (only 3/100k NaN rows in `collision_index`) — meaningless chart | Replaced with `eda_data_quality.png`: 2-panel horizontal bar showing table row counts + raw CSV completeness % |
| `eda_numeric_distributions.png` | Hour-of-day stacked bar: `axvspan` night shading pushed y-axis above 100% | Fixed by setting `zorder=0` + enforcing `set_ylim(0, 100)`; white median labels on box plots |
| `eda_categorical_severity.png` | 4 per-panel legends (redundant duplication) | Removed per-panel legends; added single `fig.legend` outside the grid |
| `prep_numeric_by_severity.png` | Engine CC panel: extreme outliers compressed IQR boxes to near-flat | Added 99th-percentile cap: `p99 = np.percentile(all_values, 99); groups = [g.clip(upper=p99)]`; white median labels |
| `prep_categorical_severity.png` | `junction_detail` panel showed only 1 category | STATS19 2024 uses codes `[0, 13, 16, 17, 18, 19]` — old maps used pre-2024 codes `[0,1,3,6,9]`; fixed with correct `JUNCTION_MAP` |

### New chart created

**`eda_split_class_distribution.png`** — 3-panel bar chart (Train / Val / Test) showing Fatal / Serious / Slight % per split. Loaded from `outputs/data/train.parquet`, `val.parquet`, `test.parquet`. Confirms class distribution is stable across splits (Fatal ≈ 1.5%, Serious ≈ 23%, Slight ≈ 75%).

### STATS19 2024 discovery — junction_detail codes

The 2024 STATS19 release updated `junction_detail` encoding. Correct values confirmed via `value_counts()` on raw CSV:

| Code | Label |
|---|---|
| 0 | Not at junction |
| 13 | T / staggered junction |
| 16 | Crossroads |
| 17 | Multi-arm (>4) |
| 18 | Roundabout |
| 19 | Other junction |

Previous code used pre-2024 codes `{0, 1, 3, 6, 9}` — only code 0 matched, so the panel showed a single bar.

### Files modified

| File | Change |
|---|---|
| `scripts/regenerate_eda_plots.py` | NEW — standalone chart regeneration script |
| `notebooks/01_eda.ipynb` | 9 cells updated + 1 new cell (`p3b5nj5e4rj`) for split class distribution |
| `notebooks/02_preparation.ipynb` | 3 cells updated (setup palette, numeric boxplots, categorical severity) |

### Output files

| File | Status |
|---|---|
| `outputs/eda/eda_monthly_collisions.png` | Overwritten — split shading added |
| `outputs/eda/eda_severity_by_month.png` | Overwritten — 2-panel redesign |
| `outputs/eda/eda_vehicles_per_collision.png` | Overwritten — clipped x-axis + labels |
| `outputs/eda/eda_casualties_per_collision.png` | Overwritten — clipped x-axis + labels |
| `outputs/eda/eda_data_quality.png` | NEW — replaces near-empty missing-values chart |
| `outputs/eda/eda_numeric_distributions.png` | Overwritten — y-axis fix + white medians |
| `outputs/eda/eda_categorical_severity.png` | Overwritten — single legend |
| `outputs/eda/eda_split_class_distribution.png` | NEW — Train/Val/Test class balance |
| `outputs/eda/prep_numeric_by_severity.png` | Overwritten — engine CC capped, white medians |
| `outputs/eda/prep_categorical_severity.png` | Overwritten — correct 2024 junction codes |

### Remaining before deadline (03/03/2026)

| Item | Priority |
|---|---|
| **2000-word report** | **Critical — only remaining deliverable** |
| Re-run `03_modelling.ipynb` (kernel restart + run all) to generate 4 model PNGs | High |
| Optional: re-run `01_eda.ipynb` to refresh inline cell outputs | Low — images already on disk |

---

## STEP 11 — Median Label Readability Fix + Model Chart Review (2026-02-27)

### Issue

Boxplot median labels were white text on coloured boxes — unreadable (e.g., "30 mph" on orange/green boxes). User confirmed this after running `01_eda.ipynb`.

### Fix

Changed median annotation style from `color="white"` to dark text (`color="#222222"`) with a semi-transparent white rounded background box:

```python
ax.text(i, med, f"{med:.0f} mph", ha="center", va="center",
        fontsize=9.5, fontweight="bold", color="#222222",
        bbox=dict(facecolor="white", alpha=0.75, pad=1.5,
                  boxstyle="round,pad=0.25", linewidth=0))
```

The white median line (`medianprops={"color": "white"}`) was kept — it still provides contrast inside the coloured box. Only the text annotation changed.

Applied to:
- `scripts/regenerate_eda_plots.py` — lines for chart 7 (speed limit) and chart 9 (prep numeric)
- `notebooks/01_eda.ipynb` — cell `bwsxeps0bpq`
- `notebooks/02_preparation.ipynb` — cell `lx9edsgcgnn`

Charts regenerated via script. Both `eda_numeric_distributions.png` and `prep_numeric_by_severity.png` confirmed readable.

### Model chart review (03_modelling.ipynb re-run)

All 7 model PNGs verified after re-run:

| Chart | Status | Notes |
|---|---|---|
| `model_comparison.png` | Good | Descending order, best model highlighted red |
| `threshold_analysis.png` | Good | Val vs test macro-F1 curves; val peak (~0.46) clearly right of test peak (~0.15) |
| `feature_importance.png` | Good | RF (impurity) vs XGBoost (gain); feature names readable |
| `prob_fatal_distribution.png` | Good | Threshold now shown as 0.46 (changed from 0.32 on previous run) |
| `confusion_matrix_test.png` | Good | Raw counts, default argmax |
| `confusion_matrix_comparison.png` | Good | Default vs calibrated — honest display |
| `error_analysis.png` | Good | n=28 correct vs n=248 missed fatals; clear feature gaps |

### Threshold stochasticity note

The val-optimal Fatal threshold changed from 0.32 (STEP 9) to 0.46 after re-run. This is because XGBoost uses randomness — slightly different probability outputs → different optimal threshold on val. Key finding:

- **Calibrated threshold (0.46) does NOT improve test performance**: default argmax test macro-F1 = 0.4565 vs calibrated = 0.4548 (slightly worse)
- The `confusion_matrix_comparison.png` displays both metrics honestly, so the reader can see this
- The `threshold_analysis.png` right panel clearly shows the test curve peaks at ~0.10–0.20, far below the val-optimal 0.46 — demonstrates that threshold tuning overfits to val
- This is a useful insight for the report: class imbalance + low Fatal prevalence means threshold calibration does not reliably improve generalisation

### Remaining before deadline (03/03/2026)

| Item | Priority |
|---|---|
| **2000-word report** | **Critical — only remaining deliverable** |

---

## STEP 12 — Report Drafting (2026-02-27 → 2026-02-28)

### Objective

Produce the 2,000-word academic report required as the final coursework deliverable (due 2026-03-03 10:00).

### Report planning

Coursework brief confirmed: 2,000 words maximum; word count excludes title page, ToC, bibliography, footnotes, captions, appendices. Submission as a single PDF to Moodle.

Structure agreed (8 sections):

| Section | Word budget |
|---|---|
| 1. Introduction | ~180 |
| 2. Background & Literature Review | ~230 |
| 3. Data | ~270 |
| 4. Methodology | ~380 |
| 5. Results | ~320 |
| 6. Discussion | ~220 |
| 7. Limitations | ~150 |
| 8. Conclusion | ~100 |
| **Total body** | **~1,850** |

7 figures selected (captions excluded from word count):

| Figure | Source file | Section |
|---|---|---|
| Class distribution per split | `eda_split_class_distribution.png` | Data |
| Data quality overview | `eda_data_quality.png` | Data |
| Model comparison bar chart | `model_comparison.png` | Results |
| Threshold analysis curves | `threshold_analysis.png` | Results |
| Confusion matrix comparison | `confusion_matrix_comparison.png` | Results |
| Feature importance | `feature_importance.png` | Discussion |
| Error analysis (missed Fatals) | `error_analysis.png` | Discussion |

### Draft produced

Full draft written to `reports/report_draft.md` (Markdown format, relative figure paths to `../outputs/`).

### Revision pass (same session)

After initial one-shot draft, a revision pass was performed. Issues found and fixed:

| Issue | Fix |
|---|---|
| **Factual error**: "Six columns excluded" but text lists 7 | Changed to "Seven columns" |
| **Misleading claim**: "no material improvement in Fatal recall (9% vs 10%)" | Changed to "marginally worsened Fatal recall" — calibration made things slightly worse |
| **Incorrect caption**: Figure 2 said absences reflect unmatched records | Corrected: absences reflect non-applicable fields, not missing joins |
| **Overclaim in lit review**: "even under optimised architecture" (MLP was not optimised) | Softened to forward reference: "as discussed in Section 5" |
| **Informal phrasing**: "COVID-19 anomaly" | Replaced with "pandemic-driven traffic reductions" |
| **Misleading bold in Table 1**: both val and test macro-F1 bolded for tuned XGBoost, but default XGBoost has higher test score | Removed bold from test column; left only in val column (selection basis) |
| **Weak citation fit**: Yannis et al. (2017) cited for "STATS19 severity studies" but paper is about performance indicators | Removed specific citation; claim retained without unsupported reference |
| **Thin section 6.3**: class imbalance paragraph ended abruptly | Added sentence on deployment implication (precision-recall cost calibration) |
| **Missing rationale in 3.3**: stated structural missingness is informative but not why | Added sentence explaining that absence implies collision context (e.g. open road) |

### Key decisions for report narrative

- **Agent tooling**: mentioned once in intro + once in conclusion; appendix handles full detail
- **Three agent-caught mistakes** explicitly named in conclusion: (1) junction_detail encoding, (2) threshold sweep boundary, (3) MLP class_weight limitation
- **Threshold overfitting** elevated as a key finding (§5.2 + §5.3): val-optimal 0.46 actually worsened test Fatal recall; test curve peaked at 0.10–0.20
- **Table 1 footnote**: makes clear val-selection criterion; reader can see default XGBoost had higher test score — honest reporting
- Literature review kept to 3 sub-topics × 2–3 citations to stay within ~230 word budget

### Output file

| File | Description |
|---|---|
| `reports/report_draft.md` | Full 8-section draft (~1,850 body words, 7 figure references, 9 references) |

### Remaining before deadline (03/03/2026)

| Item | Priority |
|---|---|
| **Finalise and export report to PDF** | **Critical** |
| Edit/refine individual paragraphs as needed | High |
| Assemble title page, ToC, appendix (agent log + decision table) | High |
| Verify all figure paths render correctly in Word/PDF export | Medium |

---

## STEP 13 — Report Revision Round 2 + Academic Improvements (2026-02-28)

### Part A — User-directed revision pass (5 issues)

After reviewing the initial draft, the user raised five structural issues. All were resolved:

| Issue | Fix applied |
|---|---|
| **Results cited in §2.2 Background** — MLP "failed to match tree-model performance" stated before Results section | Replaced with neutral forward reference: "findings reported in Section 5" |
| **Methods stated in §2.3 Background** — "this study employs inverse-frequency class weighting" is a methods decision, not literature | Replaced with generic literature statement + forward ref to §4 |
| **§3 Data section fragmented** — dimensions in §3, leakage/merge in §4, no EDA figures | Full rewrite: 3.1 Source Datasets → 3.2 Integration & Exclusions (incl. 7 leakage cols moved from §4) → 3.3 Split → 3.4 EDA. Figure 2 replaced from near-empty `eda_data_quality.png` → informative `eda_numeric_distributions.png` |
| **Em-dash overuse** — ~18 instances across all sections | All `—` replaced with commas, parentheses, semicolons, or sentence restructuring |
| **Random Forest too simple** — 300 trees, `class_weight='balanced'`, val macro-F1 = 0.3254 (below dummy 0.3353) | Changed to 500 trees, `class_weight='balanced_subsample'` (per-bootstrap reweighting) |

### Part B — RF re-run result and report update

After notebook re-run with improved RF configuration:

- **RF val macro-F1 = 0.3233** — still below dummy baseline (0.3353), and marginally worse than before
- Conclusion: the bottleneck is architectural (bagging vs boosting), not tree count
- §4.3 updated to explain the bagging vs boosting distinction under extreme imbalance
- §5.1 prose corrected from "all tree-ensemble models outperformed baselines" to accurate description of RF failure
- Table 1 updated: `Random Forest (300 trees)` row → `Random Forest (500 trees)`, val F1 = 0.3233

### Part C — Academic robustness improvements (6 targeted additions)

Per-class XGBoost test set metrics confirmed from `03_modelling.ipynb` output before making changes:

| Class | Precision | Recall | F1-Score |
|---|:---:|:---:|:---:|
| Fatal | 0.235 | 0.101 | 0.142 |
| Serious | 0.374 | 0.503 | 0.429 |
| Slight | 0.838 | 0.763 | 0.799 |

Six improvements applied to `reports/report_draft.md`:

| ID | Location | Change | Rationale |
|---|---|---|---|
| I1 | §5.3 top | Added **Table 2** — per-class precision/recall/F1 for XGBoost test set | Standard requirement for imbalanced classification papers; Fatal F1=0.142 is analytically striking |
| I2 | §5.3 end | Added **Figure 6** (`prob_fatal_distribution.png`) with prose explanation. Old Figs 6→7, 7→8 | Only unused analysis output; shows true Fatals cluster at low P(Fatal) — feature signal gap, not threshold gap |
| I3 | §6.3 | Added operational consequence: "248 of 276 Fatal collisions would go unflagged" | Translates metric into deployment meaning — expected in applied ML papers |
| I4 | §7 | Replaced vague "considerable sampling variance" with **95% Wilson CI (6.9%, 14.6%)** on Fatal recall | Specific quantification replaces vague hedge; n=276, CI computable |
| I5 | §2.1 | Added clause noting cited studies address crash occurrence, not severity classification | Abdel-Aty & Pande (2005) and Al-Bdairi & Hernandez (2017) are rear-end occurrence papers — clarified scope |
| I6 | §4.4 | Added `random_state = 42` declaration + validation window fixation statement | Standard reproducibility disclosure |

### Figure numbering after STEP 13

| Figure | File | Section |
|---|---|---|
| 1 | `eda_split_class_distribution.png` | §3.3 |
| 2 | `eda_numeric_distributions.png` | §3.4 |
| 3 | `model_comparison.png` | §5.1 |
| 4 | `threshold_analysis.png` | §5.2 |
| 5 | `confusion_matrix_comparison.png` | §5.3 |
| 6 | `prob_fatal_distribution.png` (NEW) | §5.3 |
| 7 | `feature_importance.png` (was 6) | §6.1 |
| 8 | `error_analysis.png` (was 7) | §6.2 |

### Remaining before deadline (03/03/2026)

| Item | Priority |
|---|---|
| **Export report to PDF** (title page, ToC, appendix) | **Critical** |
| Verify all figure paths render in export | High |
| Final proofread | Medium |

---

## STEP 14 — Brief Verification + Appendix Creation (2026-02-28)

### Objective

Verify `reports/report_draft.md` against the full assignment brief (MSIN0097 Individual Coursework PDF), identify gaps, and produce the required Appendix artefact.

### Brief requirements confirmed

- **Word limit:** 2,000 words (excludes title, ToC, references, footnotes, captions, appendices, tables)
- **Required artefacts:** (1) 2,000-word report PDF, (2) code repository link, (3) evidence of workflow, (4) appendix with Agent Usage Log + Decision Register
- **Appendix contents:** brief interaction logs + 1-2 page table of agent contributions and verification decisions (Accepted/Modified/Rejected)
- **Anonymity:** no student name anywhere on submission confirmed
- **Referencing:** Harvard or Vancouver — current draft uses Harvard

### Gap analysis results

| Brief requirement | Status before STEP 14 | Action taken |
|---|---|---|
| Target variable, prediction type, success metric | Met in §1 | — |
| Constraints (interpretability, latency, cost, fairness) | Partial — only performance stated | Added ~25 words to §1 |
| Data validation checks (Step 3) | Implicit only | Added referential integrity sentence to §3.2 |
| Outliers in EDA | Absent from report body | Minor gap; engine CC outliers handled in prep (99th-percentile cap) but not named in report |
| Model card (Step 6) | Entirely missing | Added 7-row model card table after §8 (tables excluded from word count) |
| Appendix with decision register | Not created | Created `reports/appendix_agent_log.md` |
| Agent-made mistake explicitly documented | Partial — §8 mentions 3 corrections | Appendix A3 names 4 mistakes with detection method and correction |
| Anonymity | No name in draft | — |

### Files created / modified

| File | Change |
|---|---|
| `reports/appendix_agent_log.md` | NEW — full appendix: tool description, 13-row decision register (mapped to 6 coursework steps), 4-mistake highlight table, workflow evidence summary |
| `reports/report_draft.md` | A1: 7-row model card table after §8 (word-count-free). A2: interpretability/constraints clause in §1 (~25 words). A3: referential integrity validation sentence in §3.2 (~28 words) |

### Appendix structure (`reports/appendix_agent_log.md`)

| Section | Content |
|---|---|
| A1 — Tool and methodology | Claude Code (Sonnet 4.6), plan->delegate->verify->revise loop, reference to logs/agent_log.md |
| A2 — Decision register | 13 rows covering STEPs 1-13 mapped to 6 coursework steps; each row: contribution, decision (Accepted/Modified/Rejected), human verification |
| A3 — Agent mistakes | 4 explicit mistakes: junction_detail encoding (A), notebook cell overwrite (B), threshold test-set leakage (C), silent no-op ablation (D) |
| A4 — Full log reference | Points to logs/agent_log.md as primary interaction log |
| A5 — Workflow evidence | Phase-by-phase summary of agent vs human roles |

### Remaining before deadline (03/03/2026)

| Item | Priority |
|---|---|
| Export report + appendix to PDF (title page, ToC) | Critical |
| Verify all 8 figure paths render in PDF export | High |
| Final word count check in Word before submission | High |
| Assemble submission: PDF + repository link on Moodle | High |

---

## STEP 15 — Visualisation Improvements + Figure Renumbering (2026-02-28)

### Objective

Improve two report figures based on user review: (1) make the feature importance chart more readable by reducing to top 10 features with larger fonts; (2) add the binary flags Fatal-rate chart (`prep_binary_flags_fatal.png`) as a new figure in §4.1 Feature Engineering.

### Changes made

#### 1. Feature importance chart — `notebooks/03_modelling.ipynb`, cell `nb03-18`

**Problem:** Top 20 bars produced a dense, hard-to-read chart with small labels.

**Changes applied:**
- `.tail(20)` → `.tail(10)` for both RF and XGBoost panels
- Title fontsize 13 → 15, `fontweight='bold'` added
- X-axis label fontsize: added `fontsize=13` (was absent)
- Tick labels: added `tick_params(axis='both', labelsize=12)`
- Figure size: `(16, 8)` → `(14, 6)`
- Titles updated: "Top 20" → "Top 10"

**Decision:** Accepted. Fewer features + larger fonts substantially improves readability. Top 10 still captures the dominant speed, road type, and temporal signals.

**Action required:** Re-run `notebooks/03_modelling.ipynb` (kernel restart + run all) to regenerate `outputs/models/feature_importance.png`.

#### 2. New Figure 3 — binary flag Fatal-rate uplift

**Chart:** `outputs/eda/prep_binary_flags_fatal.png`

**Content:** 4-bar chart showing Fatal collision rate for each engineered binary flag vs baseline:
- `is_high_speed`: 3.67% (2.5× baseline)
- `is_night`: 2.84% (1.9× baseline)
- `cas_has_pedestrian`: 2.22% (1.5× baseline)
- `is_weekend`: 1.83% (1.2× baseline)
- Baseline: 1.49%

**Placement decision:** §4.1 Feature Engineering (not §3.4 EDA). Rationale: the chart visualises *engineered* features (not raw data), so placing it immediately after the feature engineering prose directly motivates why these specific flags were constructed and what uplift they achieve.

**Changes to `reports/report_draft.md`:**
- Added Figure 3 reference and prose in §4.1 with quantitative Fatal-rate uplifts
- All downstream figures renumbered: old Figure 3 → 4, 4 → 5, 5 → 6, 6 → 7, 7 → 8, 8 → 9

**Decision:** Accepted. The chart provides concrete quantitative justification for the feature engineering choices — directly addresses the brief's requirement to justify data preparation decisions with evidence.

### Final figure sequence (post-STEP 15)

| Figure | File | Section | Notes |
|---|---|---|---|
| Figure 1 | `eda_split_class_distribution.png` | §3.3 | Temporal class stability |
| Figure 2 | `eda_numeric_distributions.png` | §3.4 | Speed limit / age distributions |
| Figure 3 | `prep_binary_flags_fatal.png` | §4.1 | Binary flag Fatal-rate uplift (NEW) |
| Figure 4 | `model_comparison.png` | §5.1 | Model comparison (was Fig 3) |
| Figure 5 | `threshold_analysis.png` | §5.2 | Threshold calibration (was Fig 4) |
| Figure 6 | `confusion_matrix_comparison.png` | §5.3 | Confusion matrices (was Fig 5) |
| Figure 7 | `prob_fatal_distribution.png` | §5.3 | P(Fatal) score distribution (was Fig 6) |
| Figure 8 | `feature_importance.png` | §6.1 | Top 10 importance, larger fonts (was Fig 7, was top 20) |
| Figure 9 | `error_analysis.png` | §6.2 | Error breakdown by speed/road type (was Fig 8) |

### Remaining before deadline (03/03/2026)

| Item | Priority |
|---|---|
| Re-run `03_modelling.ipynb` to regenerate `feature_importance.png` (top 10, larger fonts) | High |
| Export report + appendix to PDF (title page, ToC) | Critical |
| Verify all 9 figure paths render in PDF export | High |
| Final word count check before submission | High |
| Assemble submission: PDF + repository link on Moodle | High |


---

## STEP 16 — Word document v2: cover page, TNR, justified text, font-size uplift (2026-03-02)

### Objective
Polish the Word submission document for formal submission:
1. Add a cover page (module code/name, title, date, candidate number blank, word count blank)
2. Isolate the TOC on its own page
3. Justified text throughout (Normal style)
4. Times New Roman 12pt font
5. Increase all figure font sizes by +2pt across all generating code/notebooks; regenerate all 9 figures
6. Update agent log and appendix

---

### Task 1 — `build_docx.py` v2 (formatting improvements)

**Changes made:**

- **`python-docx` auto-install**: script now installs `python-docx` on first run if missing (was not installed; auto-installed v1.2.0)
- **Reference document generation**: `create_reference_doc()` extracts pandoc's built-in `reference.docx` as base, then customises:
  - Normal style: Times New Roman 12pt, justified alignment
  - Heading 1: Times New Roman 18pt, bold, centred (used for cover title)
  - Heading 2: Times New Roman 14pt, bold, left-aligned (section headings)
  - Heading 3: Times New Roman 12pt, bold italic, left-aligned (subsections)
  - Font applied to all four Unicode script ranges (ascii, hAnsi, cs, eastAsia)
- **Cover page** (`COVER_PAGE` constant): Markdown H1 title + bold paragraph metadata (Module, Date, Candidate Number blank, Word Count blank) + `\newpage`
- **TOC page break** (`insert_toc_pagebreak()`): inserts `\newpage` via regex before `## 1.` heading — puts the Table of Contents on its own page
- **Pandoc call**: now passes `--reference-doc=reports/_reference.docx` in addition to `--standalone`
- **Output**: `reports/MSIN0097_submission.docx` — 677 KB (up from 612 KB; larger figure files)
- **Side output**: `reports/_reference.docx` — auto-generated style template (regenerated each run)

**Decision:** Accepted. Document opens in Word with TNR 12pt body, justified paragraphs, cover page, and TOC on its own page before §1. Reference.docx approach is robust because it starts from pandoc's built-in template (preserving all pandoc-expected styles) then overrides only the target styles.

---

### Task 2 — Figure font-size uplift (+2pt)

**Scope:** All explicit `fontsize=N`, `labelsize=N`, `title_fontsize=N`, `set_fontsize(N)` values across all figure-generating files.

**Tool:** `scripts/_bump_fontsizes.py` — regex-based increment script; increments all matched numeric font sizes by 2 (preserving integer vs float representation).

**Files modified:**

| File | Cells / Scope | Lines/cells changed |
|---|---|---|
| `scripts/regenerate_eda_plots.py` | Entire file | 70 lines |
| `notebooks/01_eda.ipynb` | Cells `bwsxeps0bpq` (Fig 2), `p3b5nj5e4rj` (Fig 1) | 2 cells |
| `notebooks/02_preparation.ipynb` | Cell `1mkzyyg6m0g` (Fig 3, `prep_binary_flags_fatal.png`) | 1 cell |
| `notebooks/03_modelling.ipynb` | Cells `nb03-18` (Fig 8), `nb03-24` (Fig 4), `fp4m8a3k35c` (Fig 5), `d1bravruulk` (Fig 7), `yanbvkoedl` (Fig 6), `ea4zokpqa0i` (Fig 9) | 6 cells |

**Representative changes (examples):**
- `fontsize=8` → `fontsize=10` (small annotations)
- `fontsize=9.5` → `fontsize=11.5` (bar labels, float preserved)
- `fontsize=11` → `fontsize=13` (axis labels)
- `fontsize=12` → `fontsize=14` (subplot titles)
- `fontsize=13` → `fontsize=15` (suptitles)
- `labelsize=9.5` → `labelsize=11.5` (tick params)
- `title_fontsize=11` → `title_fontsize=13` (legend titles)

**Images regenerated:**

| Figure | File | Method |
|---|---|---|
| Fig 1 | `eda_split_class_distribution.png` | `python scripts/regenerate_eda_plots.py` |
| Fig 2 | `eda_numeric_distributions.png` | `python scripts/regenerate_eda_plots.py` |
| Fig 3 | `prep_binary_flags_fatal.png` | Standalone Python (cell extracted + clean unicode labels) |
| Figs 4–9 | `model_comparison.png`, `threshold_analysis.png`, `confusion_matrix_comparison.png`, `prob_fatal_distribution.png`, `feature_importance.png`, `error_analysis.png` | `jupyter nbconvert --execute notebooks/03_modelling.ipynb` (full re-run, ~27 min) |

All figures confirmed regenerated with updated timestamps (Mar 2).

**Decision:** Accepted. All 9 report figures now use consistent, enlarged font sizes. Word document rebuilt at 677 KB embedding the updated images.

---

### Remaining before submission (03/03/2026 10:00)

| Item | Status |
|---|---|
| Open `MSIN0097_submission.docx` in Word and verify layout | Pending (human) |
| Fill in Candidate Number and Word Count on cover page | Pending (human) |
| Final word count check | Pending (human) |
| Submit via Moodle | Pending (human) |

