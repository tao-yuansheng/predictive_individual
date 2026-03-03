# Appendix: Agent Usage Log and Decision Register

*Module: MSIN0097 Predictive Analytics — Individual Coursework*

---

## A1. Agent Tool and Workflow Methodology

**Tool used:** Claude Code (Claude Sonnet 4.6, Anthropic), a terminal-based AI coding agent with direct file system access, notebook editing, and bash execution capabilities.

**Workflow pattern:** The project followed a structured *plan → delegate → verify → revise* loop at each stage. The student (human) defined objectives, reviewed all agent outputs, and made explicit accept/modify/reject decisions before proceeding. No agent output was treated as ground truth without independent verification. The agent was used as a technical collaborator, analogous to a well-equipped junior analyst, but remained under the student's direction at every step.

**Full interaction log:** All 17 project steps are documented in full in `logs/agent_log.md` in the project repository, including code produced, decisions made, corrections applied, and rationale. That file constitutes the primary interaction log. This appendix summarises the key contributions and decisions in table form as required by the brief.

---

## A2. Decision Register Table

The table below maps each major agent contribution to the six coursework steps, with the human verification outcome.

| # | Coursework Step | Agent Contribution | Decision | Human Verification & Notes |
|-----|-----------------|-------------------------------|----------|--------------------------|
| 1 | **Step 1** — Problem framing | Inspected all 3 STATS19 2024 CSVs before writing code; confirmed 2024 column renames (`collision_severity`, `collision_index`); created project folder structure, `README.md`, `requirements.txt` (pinned versions) | **Accepted** | Student confirmed 2024 column naming against DfT STATS19 release notes; confirmed target variable and link key are correct |
| 2 | **Step 1** — Problem framing | Identified 7 leakage columns: 2 post-collision counts, 4 DfT-derived severity indicators, 1 reverse-causal (`casualty_severity`) | **Accepted** | Student verified: `collision_severity = min(casualty_severity)` per STATS19 methodology (deterministic relationship confirmed via crosstab); all 7 exclusions logically sound |
| 3 | **Step 2** — EDA | Generated 18-cell EDA notebook covering distributions, missingness, class imbalance, referential integrity, temporal collision trends, leakage risk identification | **Accepted** | Student ran notebook end-to-end; confirmed 0 orphan records, Fatal ≈ 1.5%, Serious ≈ 23.5%; speed limit identified as primary Fatal discriminator |
| 4 | **Step 2** — EDA — **⚠ Mistake A** | Proposed `junction_detail` categorical encoding using pre-2024 category codes [0, 1, 3, 6, 9]; chart displayed only 1 of 6 expected categories | **Rejected — corrected** | Student inspected raw data values; discovered STATS19 2024 uses updated codes [0, 13, 16, 17, 18, 19] (T-junction=13, crossroads=16, roundabout=18 etc.). Agent applied correction after human identified the gap |
| 5 | **Step 2** — EDA | Redesigned 9 EDA charts (temporal, distributions, categoricals); created standalone regeneration script; added `eda_split_class_distribution.png` confirming temporal class stability | **Accepted with modification** | Student flagged white median labels unreadable on boxplots; agent applied dark text + white background fix across 2 notebooks and the script |
| 6 | **Step 3** — Data preparation | Proposed aggregation strategy (mode for categoricals, mean for numerics, logical-OR for event flags); chronological 65/18/17% split; 8 `_is_nan` binary indicators; STATS19 `-1` → NaN conversion | **Accepted** | Student ran `02_preparation.ipynb`; confirmed split class distribution stable (Fatal 1.5/1.3/1.6% across train/val/test); `cas_age_min_is_nan = 1` → 0% Fatal rate confirmed informative |
| 7 | **Step 3** — Data preparation — **⚠ Mistake B** | `NotebookEdit` tool resolved an ambiguous cell ID to the wrong target cell, silently overwriting the entire `save_parquet()` function and three `.to_parquet()` calls with unrelated content — no error message produced | **Rejected — corrected** | Student noticed parquet file modification timestamps unchanged after notebook re-run; investigation revealed wrong cell was edited. Original code restored. Lesson applied: always verify cell identity before complex notebook edits |
| 8 | **Step 4** — Model exploration | Scaffolded 6 model configurations (Dummy, Logistic Regression, Random Forest, XGBoost, LightGBM, MLP); XGBoost grid search over 8 hyperparameter combinations (depth ∈ {4, 6}, lr ∈ {0.05, 0.1}, patience ∈ {20, 30}) | **Accepted** | Student ran all experiments; confirmed XGBoost (depth=6, lr=0.05) achieved highest val macro-F1 = 0.4661; grid search results tabulated in Table 1 |
| 9 | **Step 4** — Model exploration — **⚠ Mistake C** | Fatal probability threshold sweep performed on the **test set** to identify optimal classification boundary — constitutes test-set leakage into hyperparameter selection | **Rejected — corrected** | Student identified the statistical error during code review: using test data to select a threshold is equivalent to hyperparameter tuning on test set. Revised pipeline: sweep on val only → select → apply to test. Documented in §4.2 and §7 |
| 10 | **Step 4** — Model exploration — **⚠ Mistake D** | Feature ablation cell targeted `did_police_officer_attend_scene_of_accident`; this column was already excluded from parquet outputs in Step 3, making the ablation a silent no-op (both with/without models trained on identical features; contribution = 0.000) | **Rejected — corrected** | Student inspected the implausible zero contribution; confirmed column absent from `FEATURE_COLS`. Replaced with valid speed information ablation (`speed_limit` + `is_high_speed`); confirmed contribution = +0.0069 |
| 11 | **Step 5** — Fine-tuning | Extended XGBoost n_estimators budget 500 → 2,000 with early stopping (convergence at best_iteration ≈ 1,888); added threshold calibration analysis across P(Fatal) 0.01–0.99 on validation set | **Accepted** | Student confirmed convergence; threshold analysis showed val-optimal threshold (0.46) does not improve test performance — kept as honest finding (§5.2) |
| 12 | **Step 5** — Fine-tuning | Random Forest: increased 300 → 500 trees, changed `class_weight` to `'balanced_subsample'` (per-bootstrap reweighting) | **Accepted — result retained as informative** | Student ran experiment; RF still below dummy baseline (0.3233 vs 0.3353). Finding retained as pedagogical evidence of bagging's limitation under extreme class imbalance (1.5% Fatal prevalence), discussed in §4.1 |
| 13 | **Step 6** — Report first draft | Drafted full 8-section academic report (~3,600 words); two structured revision passes covering 8 self-identified corrections, 5 student-directed structural changes, and 6 academic robustness improvements | **Modified** | Student directed: rewrite §3 data section (source/merge/exclusions/split/EDA flow); remove em-dashes from body text; clean §2 Background of forward-looking results; add Table 2 per-class F1; add Figure 6 P(Fatal) distribution; add model card |
| 14 | **Step 6** — Submission document | Wrote `scripts/build_docx.py` (v2): auto-installs `python-docx`, generates `_reference.docx` (TNR 12pt, justified Normal, TNR Heading styles), adds explicit cover page (module code, title, date, candidate number, word count), isolates TOC on its own page via `\newpage` before §1, passes `--reference-doc` to pandoc | **Accepted** | Student confirmed TNR 12pt, justified body, cover page and TOC page layout in Word |
| 15 | **Step 6** — Figure font sizes | Applied `scripts/_bump_fontsizes.py` to increment all explicit font-size values by +2 across `regenerate_eda_plots.py` and four notebook figure cells; regenerated all report figures | **Accepted** | 70 lines changed in script; all notebook figure cells confirmed updated; all PNGs regenerated and embedded in rebuilt .docx |
| 16 | **Step 6** — Report restructuring | Restructured report from 8 to 7 sections by removing §2 Background and Literature Review (~520 words); compressed remaining sections to meet 2,000-word ceiling; renumbered §3–§8 to §2–§7 throughout; updated TOC; replaced Figure 2 right panel (100% stacked bar) with Fatal-rate-by-hour line chart; replaced side-by-side confusion matrix with standalone Figure 6; removed Figure 9 (error analysis) and replaced it with two inline sentences in §5.2 | **Accepted** | Student confirmed final structure and word count; verified all cross-references and figure numbering |
| 17 | **Step 6** — Submission polish | Regenerated standalone `confusion_matrix_default.png` (Figure 6) with correct sizing; adjusted PNG DPI metadata for all 8 report figures to eliminate over-scaling in A4 document; fixed Heading 1 Times New Roman font by clearing theme-font attributes in `_reference.docx`; corrected Appendix A2 row ordering and column widths; added page breaks before References and Appendix; removed duplicate figure labels from image alt text; replaced remaining em-dashes with formal punctuation in body text | **Accepted** | Student reviewed rebuilt .docx; confirmed fonts, layout, and figures |

---

## A3. Agent-Made Mistakes: Summary

The brief requires evidence of at least one explicitly caught agent mistake. Four were identified and corrected during this project:

| # | Project Step | Mistake Description | How Detected | Correction Applied |
|---|---|---|---|---|
| **A** | Step 2 (EDA) | `junction_detail` charted using pre-2024 STATS19 category codes; only 1 of 6 valid categories displayed | Student compared chart output to raw data values; mismatch was immediate | Agent updated encoding to STATS19 2024 codes [0, 13, 16, 17, 18, 19]; chart corrected |
| **B** | Step 3 (Preparation) | Notebook cell editor selected wrong cell by ID, silently overwriting `save_parquet()` and all `.to_parquet()` calls; no error raised | Student noticed parquet file modification timestamp did not update after re-run | Wrong cell content removed; original code restored; cell-ID verification added to workflow |
| **C** | Step 4 (Modelling) | Fatal threshold sweep ran on the test set, constituting statistical leakage (test data used to select a classification hyperparameter) | Student identified during code review of threshold analysis cell | Pipeline restructured: threshold selection on validation set only; single test evaluation at final stage |
| **D** | Step 4 (Modelling) | Feature importance ablation targeted a column (`did_police_officer_attend_scene_of_accident`) already excluded from features in Step 3; result was a silent zero-contribution no-op | Student inspected implausible 0.000 contribution across all metrics | Ablation replaced with speed information (`speed_limit` + `is_high_speed`); contribution = +0.0069 confirmed meaningful |

All four mistakes were caught through active human verification — running notebooks and checking outputs rather than accepting agent-produced code at face value. Mistakes B and C are particularly instructive: B illustrates the importance of verifying file system effects after complex tool calls; C illustrates that statistical validity (train/val/test separation) requires explicit human oversight even when agent-produced code runs without errors.

---

## A4. Full Interaction Log

The complete step-by-step project log, covering all 17 steps from initial data inspection through final submission polish, is maintained in:

```
logs/agent_log.md
```

Each entry records: what was delegated to the agent, decisions made, rationale, corrections applied, and remaining tasks. This file constitutes the detailed interaction record for this project.

---

## A5. Workflow Evidence Summary

| Project phase | Notebooks / scripts produced | Agent role | Human role |
|---|---|---|---|
| Problem framing | `README.md`, `requirements.txt`, project folders | Scaffolded structure; confirmed data schema | Defined research question; approved structure |
| EDA | `notebooks/01_eda.ipynb` (18 cells), `scripts/regenerate_eda_plots.py` | Proposed EDA cells and charts | Ran notebook; validated outputs; flagged 2 issues (encoding, labels) |
| Data preparation | `notebooks/02_preparation.ipynb` | Proposed pipeline; implemented aggregation | Verified split sizes, class distribution, parquet outputs |
| Modelling | `notebooks/03_modelling.ipynb` | Scaffolded 6 models; ran grid search | Reviewed all results; caught 2 mistakes (leakage, no-op ablation); approved final model |
| Fine-tuning | Threshold analysis, error analysis, confusion matrices | Extended experiments; produced 8 output PNGs | Verified charts; confirmed calibration finding; directed honest reporting |
| Report | `reports/report_draft.md`, `reports/appendix_agent_log.md` | Drafted report; applied revisions | Directed 5 structural changes; approved final content |
| Report restructuring | `reports/report_draft.md` (restructured), `scripts/regenerate_eda_plots.py` (Figure 2 updated) | Restructured report from 8 to 7 sections; compressed to 2,000-word ceiling; updated all figures | Directed section cuts and word-count target; reviewed final structure |
| Submission document | `scripts/build_docx.py` (v2), `scripts/_bump_fontsizes.py`, `reports/MSIN0097_submission.docx` | Built Word export pipeline; applied TNR styles, justified text, cover page, and TOC page break; adjusted figure sizes for A4 readability; regenerated all 8 report figures | Directed all 7 formatting requirements; verified figures, fonts, and page layout in Word |

---

## A6. Sample Interaction Screenshot

The screenshot below captures a representative exchange from the Step 5/6 boundary (2026-02-28), illustrating the human-in-the-loop review cycle. The upper panel shows five substantive critique points raised by the student regarding the report draft: (1) results referenced in the background section before they were established; (2) a methodology detail misplaced in the literature review; (3) Figure 2 and the Data section requiring a structural rewrite; (4) overuse of em-dashes throughout the text; and (5) the Random Forest tree budget being too low relative to the dummy baseline. The lower panel shows the agent's visible reasoning (thinking chain) analysing each point and formulating a response plan before producing any output. This pattern — student identifies substantive issues, agent analyses and proposes corrections, student approves or redirects — characterises the project's verification workflow throughout.

![](../screenshots/Screenshot 2026-02-28 162139.png)

*Figure A1: Claude Code interaction log (2026-02-28). Top: five student critique points on the report draft. Bottom: agent reasoning chain diagnosing each issue and planning corrections. All five issues were subsequently resolved in the revised report and updated notebooks.*
