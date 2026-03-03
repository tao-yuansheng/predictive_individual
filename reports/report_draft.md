# Predicting Road Collision Severity in the United Kingdom: A Multiclass Classification Approach Using STATS19 2024

**Module:** MSIN0097 Predictive Analytics
**Submission deadline:** 3 March 2026

---

## Table of Contents

1. [Introduction](#1-introduction)
2. [Data](#2-data)
3. [Methodology](#3-methodology)
4. [Results](#4-results)
5. [Discussion](#5-discussion)
6. [Limitations](#6-limitations)
7. [Conclusion](#7-conclusion)
8. [References](#references)

---

## 1. Introduction

Road traffic collisions represent a significant cause of preventable mortality in the United Kingdom. Accurate prediction of collision severity has clear operational value: it can inform emergency response prioritisation, infrastructure investment decisions, and evidence-based road safety policy.

This study frames the problem as a multiclass classification task. Given features recorded at or immediately following a collision (road environment, vehicle characteristics, casualty demographics, and temporal context), the goal is to predict whether the outcome is Fatal, Serious, or Slight. The dataset used is the STATS19 2024 Road Safety Release, comprising 100,927 collision records linked across three administrative tables.

Standard accuracy is an unreliable metric under severe class imbalance: Fatal collisions represent only 1.5% of all records, so a classifier predicting Slight for every instance achieves 75% accuracy while identifying zero Fatals. This study therefore adopts macro-averaged F1 as the primary evaluation criterion, which penalises poor performance on any individual class equally. Interpretability was a secondary constraint, addressed through feature importance analysis (§5.1). The analysis pipeline was developed and verified using an AI coding agent (Claude Code); the full decision register is provided in the appendix. Sections 2–7 cover data, methodology, results, discussion, limitations, and conclusions.

---

## 2. Data

### 2.1 Source and Integration

The STATS19 2024 Road Safety Dataset (DfT, 2025) comprises three linked administrative tables: the Collisions table (100,927 records, target variable `collision_severity`), the Vehicles table (one row per involved vehicle), and the Casualties table (one row per injured person), all linked by the unique `collision_index` key. Multiple vehicle and casualty records per collision were aggregated to the collision level using mode for categorical features, mean for numeric features, and logical OR for binary event indicators.

### 2.2 Exclusions

Seven columns were excluded prior to modelling on data integrity grounds. Two post-collision count aggregates (`number_of_casualties`, `number_of_vehicles`) are unavailable at prediction time. Four analytically derived severity indicators are constructed directly from the target variable and constitute label leakage. Finally, `casualty_severity` is reverse-causal: `collision_severity` is assigned as the minimum casualty severity across all parties involved, making it an algebraic proxy for the target. The final feature matrix contained 100,927 rows and 62 features.

### 2.3 Train / Validation / Test Split

A strict chronological split was applied: training January–August 2024, validation September–October 2024, test November–December 2024. Random splitting was excluded as it constitutes temporal leakage. Class distribution was confirmed stable across all three periods, with Fatal rates of approximately 1.5%, ruling out seasonal class-distribution shift (Figure 1).

![](../outputs/eda/eda_split_class_distribution.png)

*Figure 1: Class distribution across chronological splits. Fatal prevalence is stable at approximately 1.5% across all three periods, confirming the chronological split does not introduce class-distribution shift.*

### 2.4 Exploratory Analysis

Three features emerged as primary Fatal discriminators. Speed limit provided the strongest numeric separation: Fatal collisions recorded a median speed limit of 50 mph compared with 30 mph for Serious and Slight collisions (Figure 2). Rural location was strongly associated with Fatal outcomes. Night-time collisions (00:00–05:59) showed a Fatal rate of 3.3%, compared with 1.1% during daytime hours.

![](../outputs/eda/eda_numeric_distributions.png)

*Figure 2: Left panel shows speed limit distributions by severity class, with Fatal collisions concentrated at higher limits. Right panel shows Fatal rate by hour of day; the dashed line marks the hourly mean, with elevated Fatal risk during night hours (shaded bands).*

---

## 3. Methodology

### 3.1 Feature Engineering

Three categories of features were constructed from the merged dataset. Temporal features were extracted from the raw `time` field: `hour_of_day` (integer 0–23) and derived binary flags `is_night` (hours 22–05) and `is_high_speed` (speed limit ≥ 60 mph). Figure 3 quantifies the Fatal-rate uplift for each flag relative to the dataset baseline of 1.49%: high-speed collisions carried a 3.67% Fatal rate (2.5× baseline), night collisions 2.84% (1.9×), and pedestrian-involved collisions 2.22% (1.5×). Eight binary `_is_nan` indicator features were added to encode structural missingness explicitly. The most informative was `cas_age_min_is_nan`, where absence of casualty age corresponded to a 0% Fatal rate in training. Finally, aggregate summary features were derived from the vehicle and casualty tables: counts of pedestrian casualties, flags for any vehicle leaving the carriageway, and means of engine size, driver age, and deprivation decile.

![](../outputs/eda/prep_binary_flags_fatal.png)

*Figure 3: Fatal collision rate for each engineered binary flag relative to the overall baseline (1.49%, dashed line). High-speed and night-time flags show the strongest uplift, directly motivating their inclusion as explicit features.*

### 3.2 Preprocessing

Missing numeric values were imputed using the training-set median to prevent information leakage from validation or test data. Categorical variables were encoded using `OrdinalEncoder`, appropriate for tree-based models that evaluate only inequality split conditions. Class imbalance was addressed through inverse-frequency `sample_weight` vectors supplied to each model's `fit()` call.

### 3.3 Models Evaluated

Six model configurations were trained. Following Grinsztajn et al. (2022), who demonstrated that gradient-boosted trees consistently outperform deep neural networks on tabular data, XGBoost (Chen & Guestrin, 2016) and LightGBM (Ke et al., 2017) were prioritised as primary candidates; Logistic Regression, Random Forest, an MLP neural baseline, and a stratified Dummy classifier were also included for comparison. Macro-F1 was adopted as the primary evaluation criterion following Sokolova & Lapalme (2009), as it symmetrically penalises poor performance on any class.

### 3.4 Hyperparameter Tuning

XGBoost hyperparameters were selected via grid search over tree depth in {4, 6}, learning rate in {0.05, 0.1}, and early stopping patience in {20, 30}, evaluated on the fixed September–October validation macro-F1. The test set was withheld until final evaluation to prevent test-set leakage. A P(Fatal) decision threshold sweep was additionally performed on the validation set to assess whether calibrating the Fatal classification boundary could improve macro-F1 beyond the default argmax rule.

---

## 4. Results

### 4.1 Model Comparison

Table 1 and Figure 4 summarise validation and test macro-F1 scores for all models. XGBoost (depth = 6, learning rate = 0.05, ~2,000 trees via early stopping) achieved the highest validation macro-F1 of 0.4661, a 39% relative improvement over the stratified dummy baseline of 0.3353. Both gradient-boosting models substantially outperformed all other approaches. Notably, Random Forest (500 trees) scored 0.3233, below the dummy baseline: with no mechanism to focus subsequent trees on minority-class errors, class weighting alone is insufficient under 1.5% Fatal prevalence. The MLP's collapse to predicting Slight for all instances (Fatal predictions = 0) illustrates scikit-learn's `MLPClassifier` lack of native `class_weight` support, a failure mode identified during agent-assisted verification and corrected in the pipeline (see appendix).

| Model | Val macro-F1 | Test macro-F1 |
|---|:---:|:---:|
| XGBoost (tuned, depth=6, lr=0.05) | **0.4661** | 0.4565 |
| LightGBM | 0.4614 | — |
| XGBoost (default, depth=5, lr=0.1) | 0.4579 | 0.4671 |
| MLP (128→64, no class weight) | 0.3894 | — |
| Logistic Regression | 0.3575 | — |
| Dummy (stratified) | 0.3353 | — |
| Random Forest (500 trees) | 0.3233 | — |

*Table 1: Model comparison by validation and test macro-F1. Bold marks the model selected on validation performance.*

On the held-out test set, the tuned XGBoost achieved macro-F1 = 0.4565; the untuned default slightly exceeded this at 0.4671, indicating overfitting to the specific September–October validation window, a risk discussed in Section 6.

![](../outputs/models/model_comparison.png)

*Figure 4: Validation macro-F1 scores for all models. The dashed line marks the stratified dummy baseline (0.3353). XGBoost (tuned) achieves the highest validation score and is selected as the primary model.*

### 4.2 Threshold Analysis

Figure 5 presents macro-F1 as a function of the P(Fatal) decision threshold on the validation and test sets. The validation-optimal threshold was identified at 0.46; applying this threshold to the test set yielded macro-F1 = 0.4548, below the default-argmax score of 0.4565. The test macro-F1 peaked at approximately 0.10–0.20, well below the validation optimum, demonstrating that threshold calibration on a fixed window does not generalise and that the default argmax rule was more robust to out-of-period data.

![](../outputs/models/threshold_analysis.png)

*Figure 5: Macro-F1 as a function of P(Fatal) decision threshold on the validation set (blue dashed) and test set (orange). The val-optimal threshold (0.46, grey dashed line) lies well to the right of the test-optimal region (~0.10–0.20), demonstrating that threshold calibration on a fixed window does not generalise.*

### 4.3 Fatal Class Performance and Confusion Analysis

Table 2 presents per-class performance for the tuned XGBoost model on the test set. Fatal recall was 10%: the predominant confusion lay between Serious and Slight, with 48% of Serious collisions misclassified as Slight, reflecting the difficulty of separating intermediate-severity cases on available features.

| Class | Precision | Recall | F1-Score |
|---|:---:|:---:|:---:|
| Fatal | 0.235 | 0.101 | 0.142 |
| Serious | 0.374 | 0.503 | 0.429 |
| Slight | 0.838 | 0.763 | 0.799 |

*Table 2: Per-class precision, recall, and F1-score for the tuned XGBoost model (test set, default argmax threshold).*

![](../outputs/models/confusion_matrix_default.png)

*Figure 6: Row-normalised confusion matrix for XGBoost (tuned) on the test set under default argmax (test macro-F1 = 0.4565). Fatal recall is 10.1%; the dominant error is Serious cases predicted as Slight (48% of Serious).*

Figure 7 plots the predicted P(Fatal) distribution for true Fatal versus non-Fatal cases. True Fatal cases concentrate at low probability values, overlapping heavily with the non-Fatal mass, with almost no true Fatals receiving a probability above 0.46. This reveals that limited feature discriminability, rather than suboptimal threshold selection, is the primary constraint on Fatal detection.

![](../outputs/models/prob_fatal_distribution.png)

*Figure 7: Predicted P(Fatal) for true Fatal cases (red) and non-Fatal cases (grey, Serious and Slight combined) on the test set. True Fatals concentrate near zero alongside non-Fatal cases, demonstrating that limited feature discriminability is the primary constraint on Fatal detection.*

---

## 5. Discussion

### 5.1 Feature Importance and Interpretability

Figure 8 presents the top-10 features ranked by XGBoost total gain and Random Forest mean impurity decrease. XGBoost identified `speed_limit` as the primary driver, followed by `veh_any_left_carriageway`, `cas_has_pedestrian`, and `is_night`, consistent with exploratory analysis findings and road safety literature identifying speed and road departure as leading proximate contributors to fatal outcomes. Random Forest importance rankings placed high-cardinality continuous variables at the top — a known methodological artefact of impurity-based importance. XGBoost gain-based importance is the preferred interpretation for mixed feature types.

![](../outputs/models/feature_importance.png)

*Figure 8: Top-10 feature importance scores. Left: Random Forest mean impurity decrease (biased towards continuous features). Right: XGBoost total gain, the preferred estimate for heterogeneous feature types.*

### 5.2 Error Analysis

Among test-set Fatal cases, the 28 correctly identified collisions had a mean speed limit of 55.7 mph versus 43.2 mph for the 248 missed cases, with correctly identified cases more frequently classified as rural. This suggests the model reliably detects the canonical high-speed, rural Fatal profile but struggles with urban or lower-speed fatalities, which may involve qualitatively different mechanisms such as pedestrian-vehicle impacts at junctions.

### 5.3 Operational Significance

At 10% Fatal recall, a deployed triage system applied to the November–December 2024 test period would fail to flag 248 of the 276 Fatal collisions, routing them into standard-priority queues alongside lower-severity incidents. In operational settings, the precision-recall trade-off would need to be explicitly calibrated against the relative costs of each error type before deployment.

---

## 6. Limitations

Three limitations merit acknowledgement. First, hyperparameter selection relied on a single two-month validation window; the marginal test-set superiority of the untuned XGBoost default (0.4671 vs. 0.4565) provides direct empirical evidence of this single-period overfitting risk. Rolling time-series cross-validation would be methodologically preferable. Second, police-attendance-related features carry a potential reverse-causality confound: more severe incidents attract a police response, meaning such indicators may encode severity rather than predict it. Third, STATS19 captures only police-attended collisions; minor Slight collisions are systematically under-reported, meaning the observed class distribution may not reflect true real-world incidence ratios.

---

## 7. Conclusion

This study demonstrated that gradient-boosted tree ensembles substantially outperform linear and neural baselines for road collision severity classification using the STATS19 2024 dataset. The best-performing model, XGBoost with class-weighted training at tree depth 6 and learning rate 0.05, achieved a test macro-F1 of 0.4565, a 36% relative improvement over the stratified dummy baseline. Three workflow errors were identified and corrected during agent-assisted development: incorrect STATS19 2024 junction-detail encoding that suppressed a categorical predictor; a threshold sweep performed on the test set rather than the validation set, constituting statistical leakage; and a feature ablation targeting a column already excluded from the feature matrix, producing a spurious zero-contribution result. These corrections illustrate the value of reproducible, auditable pipelines with active human verification. Future work should explore cost-sensitive learning, richer geographic features, and rolling cross-validation to address the single-period tuning limitation.

**Model Card — XGBoost Severity Classifier (STATS19 2024)**

| Attribute | Detail |
|---|---|
| **Intended use** | Road safety research; post-hoc severity signal for infrastructure and policy analysis |
| **Not suitable for** | Real-time emergency dispatch triage; causal inference; predicting individual collision risk |
| **Data provenance** | STATS19 2024 (DfT, 2025): 100,927 UK police-reported collisions, January–December 2024 |
| **Key constraints** | Excludes unreported collisions; requires three-table linkage via `collision_index`; 2024 column encodings differ from pre-2024 releases |
| **Best model** | XGBoost (depth=6, lr=0.05, ~2,000 trees via early stopping, `random_state=42`) |
| **Test macro-F1** | 0.4565 (Fatal F1: 0.142, Serious F1: 0.429, Slight F1: 0.799) |
| **Primary caveat** | Fatal recall 10.1% (95% CI: 6.9–14.6%); not fit for operational triage without explicit cost-sensitivity calibration |

---

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

## References

Abdel-Aty, M., & Pande, A. (2005). ATMS implementation of a real-time rear-end crash risk assessment model. *IEEE Transactions on Intelligent Transportation Systems*, 6(1), 78–87.

Al-Bdairi, N. S. S., & Hernandez, S. (2017). Occupant injury severity of rear-end crashes involving large trucks: An investigation of contributing factors. *International Journal of Transportation Science and Technology*, 6(3), 189–197.

Chawla, N. V., Bowyer, K. W., Hall, L. O., & Kegelmeyer, W. P. (2002). SMOTE: Synthetic minority over-sampling technique. *Journal of Artificial Intelligence Research*, 16, 321–357.

Chen, T., & Guestrin, C. (2016). XGBoost: A scalable tree boosting system. In *Proceedings of the 22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining* (pp. 785–794).

Department for Transport. (2024). *Reported road casualties in Great Britain: Annual report 2023*. Her Majesty's Stationery Office.

Department for Transport. (2025). *Road safety data: STATS19 2024 release*. Retrieved from https://www.data.gov.uk/dataset/road-accidents-safety-data

Grinsztajn, L., Oyallon, E., & Varoquaux, G. (2022). Why tree-based models still outperform deep learning on tabular data. In *Advances in Neural Information Processing Systems* (Vol. 35, pp. 507–520).

Ke, G., Meng, Q., Finley, T., Wang, T., Chen, W., Ma, W., Ye, Q., & Liu, T. Y. (2017). LightGBM: A highly efficient gradient boosting decision tree. In *Advances in Neural Information Processing Systems* (Vol. 30, pp. 3146–3154).

Sokolova, M., & Lapalme, G. (2009). A systematic analysis of performance measures for classification tasks. *Information Processing & Management*, 45(4), 427–437.
