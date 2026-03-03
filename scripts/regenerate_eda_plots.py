"""
regenerate_eda_plots.py
=======================
Regenerates all EDA and prep visualisations with a consistent, publication-quality style.

Run from the project root:
    python scripts/regenerate_eda_plots.py

Inputs:
  - data_raw/   : three STATS19 CSVs  (for EDA charts)
  - outputs/data/: train/val/test.parquet  (for prep charts)

Outputs → outputs/eda/*.png
"""

import warnings
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
import seaborn as sns

warnings.filterwarnings("ignore")

# ─────────────────────────────────────────────────────────────────────────────
# GLOBAL STYLE  (single source of truth for both notebooks)
# ─────────────────────────────────────────────────────────────────────────────
sns.set_theme(style="whitegrid", font_scale=1.05)
plt.rcParams.update({
    "figure.dpi": 120,
    "axes.spines.top":    False,
    "axes.spines.right":  False,
    "grid.alpha":         0.25,
    "grid.linewidth":     0.7,
    "font.family":        "sans-serif",
})

SEV_LABELS      = {1: "Fatal", 2: "Serious", 3: "Slight"}
SEV_ORDER       = ["Fatal", "Serious", "Slight"]
SEV_COLORS      = {"Fatal": "#d62728", "Serious": "#ff7f0e", "Slight": "#2ca02c"}
SEV_COLORS_CODE = {1: "#d62728", 2: "#ff7f0e", 3: "#2ca02c"}

TRAIN_END = pd.Timestamp("2024-09-01")
VAL_END   = pd.Timestamp("2024-11-01")
SPLIT_COLORS = {"Train": "#3498db", "Val": "#e67e22", "Test": "#2ca02c"}

ROOT    = Path(__file__).parent.parent
EDA_DIR = ROOT / "outputs" / "eda"
EDA_DIR.mkdir(parents=True, exist_ok=True)

COLLISION_CSV = ROOT / "data_raw" / "dft-road-casualty-statistics-collision-2024.csv"
VEHICLE_CSV   = ROOT / "data_raw" / "dft-road-casualty-statistics-vehicle-2024.csv"
CASUALTY_CSV  = ROOT / "data_raw" / "dft-road-casualty-statistics-casualty-2024.csv"

TARGET = "collision_severity"


# ─────────────────────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────────────────────
def add_split_spans(ax, x_is_period=False, label_y_frac=0.97):
    """Shade Train / Val / Test regions and add dashed boundary lines."""
    boundaries = [
        (None,      TRAIN_END, SPLIT_COLORS["Train"], "Train (Jan–Aug)"),
        (TRAIN_END, VAL_END,   SPLIT_COLORS["Val"],   "Val (Sep–Oct)"),
        (VAL_END,   None,      SPLIT_COLORS["Test"],  "Test (Nov–Dec)"),
    ]
    ylim = ax.get_ylim()
    y_label = ylim[0] + (ylim[1] - ylim[0]) * label_y_frac
    xlim = ax.get_xlim()

    for start, end, color, label in boundaries:
        x0 = xlim[0] if start is None else mdates_to_num(start)
        x1 = xlim[1] if end is None   else mdates_to_num(end)
        ax.axvspan(x0, x1, color=color, alpha=0.09, zorder=0)
        mid = (x0 + x1) / 2
        ax.text(mid, y_label, label.split()[0],
                ha="center", va="top", fontsize=10, color=color,
                fontweight="bold", alpha=0.85)

    for ts, color in [(TRAIN_END, SPLIT_COLORS["Train"]),
                      (VAL_END,   SPLIT_COLORS["Test"])]:
        ax.axvline(mdates_to_num(ts), color=color, linestyle="--",
                   linewidth=1.3, alpha=0.7, zorder=1)


def mdates_to_num(ts):
    """Convert Timestamp to matplotlib float (days since epoch)."""
    import matplotlib.dates as mdates
    return mdates.date2num(ts)


def save(fig, name):
    fig.savefig(EDA_DIR / name, bbox_inches="tight")
    print(f"  Saved: {name}")
    plt.close(fig)


# ─────────────────────────────────────────────────────────────────────────────
# LOAD RAW CSVs
# ─────────────────────────────────────────────────────────────────────────────
print("Loading raw CSVs...")
df_col = pd.read_csv(COLLISION_CSV, low_memory=False)
df_veh = pd.read_csv(VEHICLE_CSV,   low_memory=False)
df_cas = pd.read_csv(CASUALTY_CSV,  low_memory=False)
df_col["date"] = pd.to_datetime(df_col["date"], dayfirst=True, errors="coerce")
print(f"  Collisions: {df_col.shape}, Vehicles: {df_veh.shape}, Casualties: {df_cas.shape}")

# ── EDA copy with -1 sentinel → NaN and hour_of_day extracted ─────────────────
col_eda = df_col.copy()
num_cols = col_eda.select_dtypes(include="number").columns.tolist()
col_eda[num_cols] = col_eda[num_cols].replace(-1, np.nan)
col_eda["hour_of_day"] = pd.to_numeric(col_eda["time"].astype(str).str[:2], errors="coerce")

# ── Severity counts ────────────────────────────────────────────────────────────
counts = df_col[TARGET].value_counts().sort_index()
pcts   = (counts / counts.sum() * 100).round(2)


# ─────────────────────────────────────────────────────────────────────────────
# CHART 1 — Target class distribution
# ─────────────────────────────────────────────────────────────────────────────
print("\n[1/11] Target class distribution")
fig, ax = plt.subplots(figsize=(7, 4.5))
bar_labels = [SEV_LABELS[i] for i in counts.index]
bar_colors = [SEV_COLORS_CODE[i] for i in counts.index]
bars = ax.bar(bar_labels, counts.values, color=bar_colors, edgecolor="white", width=0.5)
for bar, count, pct in zip(bars, counts.values, pcts.values):
    ax.text(bar.get_x() + bar.get_width() / 2,
            bar.get_height() + counts.max() * 0.012,
            f"{count:,}\n({pct:.1f}%)",
            ha="center", va="bottom", fontsize=12.5, fontweight="bold")
ax.set_ylabel("Number of collisions", fontsize=13)
ax.set_title("Class Distribution: Collision Severity\nSTATS19 2024  |  n = 100,927", fontsize=14, pad=10)
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{int(x):,}"))
ax.set_ylim(0, counts.max() * 1.22)
ax.tick_params(axis="x", labelsize=14)
sns.despine(ax=ax)
plt.tight_layout()
save(fig, "eda_target_imbalance.png")


# ─────────────────────────────────────────────────────────────────────────────
# CHART 2 — Data quality summary (replaces near-empty eda_collisions_missing)
# ─────────────────────────────────────────────────────────────────────────────
print("[2/11] Data quality summary")
q = pd.DataFrame({
    "Table":    ["Collisions", "Vehicles", "Casualties"],
    "Rows":     [df_col.shape[0], df_veh.shape[0], df_cas.shape[0]],
    "Cols":     [df_col.shape[1], df_veh.shape[1], df_cas.shape[1]],
    "NaN_pct":  [df_col.isnull().mean().max() * 100,
                 df_veh.isnull().mean().max() * 100,
                 df_cas.isnull().mean().max() * 100],
})
tbl_colors = ["#3498db", "#e67e22", "#9b59b6"]

fig, axes = plt.subplots(1, 2, figsize=(12, 3.5))

# Left: row counts
axes[0].barh(q["Table"], q["Rows"], color=tbl_colors, edgecolor="white", height=0.5)
for i, (tbl, rows) in enumerate(zip(q["Table"], q["Rows"])):
    axes[0].text(rows + 2000, i, f"{rows:,}", va="center", fontsize=12)
axes[0].set_xlabel("Number of rows", fontsize=12)
axes[0].set_title("Table Sizes", fontsize=13, fontweight="bold")
axes[0].set_xlim(0, q["Rows"].max() * 1.22)
sns.despine(ax=axes[0])

# Right: max NaN% (all near zero — confirms clean raw data)
nan_colors = ["#2ca02c" if v < 1 else "#e67e22" if v < 10 else "#d62728"
              for v in q["NaN_pct"]]
axes[1].barh(q["Table"], q["NaN_pct"], color=nan_colors, edgecolor="white", height=0.5)
for i, pct in enumerate(q["NaN_pct"]):
    axes[1].text(max(pct * 1.05, 0.0005), i, f"{pct:.3f}%", va="center", fontsize=12)
axes[1].set_xlabel("Max column NaN rate (%)", fontsize=12)
axes[1].set_title(
    "Raw CSV Completeness\n(STATS19 uses –1 as unknown sentinel, not NaN)",
    fontsize=13, fontweight="bold")
axes[1].set_xlim(0, max(q["NaN_pct"].max() * 4, 0.05))
sns.despine(ax=axes[1])

plt.suptitle("STATS19 2024 — Raw Data Quality", fontsize=15, fontweight="bold", y=1.02)
plt.tight_layout()
save(fig, "eda_data_quality.png")


# ─────────────────────────────────────────────────────────────────────────────
# CHART 3 — Monthly collision counts with train/val/test shading
# ─────────────────────────────────────────────────────────────────────────────
print("[3/11] Monthly collisions with split shading")
monthly = df_col.groupby(df_col["date"].dt.to_period("M")).size()
monthly.index = monthly.index.to_timestamp()

fig, ax = plt.subplots(figsize=(12, 4.5))

# Split shading (must be added before the line so it's behind)
for start, end, color, label in [
    (monthly.index[0] - pd.offsets.Day(15), TRAIN_END, SPLIT_COLORS["Train"], "Train (Jan–Aug)"),
    (TRAIN_END, VAL_END,                              SPLIT_COLORS["Val"],   "Val (Sep–Oct)"),
    (VAL_END,   monthly.index[-1] + pd.offsets.Day(15), SPLIT_COLORS["Test"], "Test (Nov–Dec)"),
]:
    ax.axvspan(start, end, color=color, alpha=0.09, label=label, zorder=0)

for ts, color in [(TRAIN_END, SPLIT_COLORS["Train"]), (VAL_END, SPLIT_COLORS["Test"])]:
    ax.axvline(ts, color=color, linestyle="--", linewidth=1.3, alpha=0.75, zorder=1)

# Line + markers
ax.plot(monthly.index, monthly.values,
        color="#2c3e50", linewidth=2.2, marker="o", markersize=6, zorder=3)

# Peak and trough annotations
peak_i = monthly.idxmax()
trough_i = monthly.idxmin()
ax.annotate(f"Peak\n{monthly[peak_i]:,}",
            xy=(peak_i, monthly[peak_i]),
            xytext=(peak_i, monthly[peak_i] + 120),
            ha="center", va="bottom", fontsize=10.5, fontweight="bold",
            arrowprops=dict(arrowstyle="-", color="#999", lw=0.8))
ax.annotate(f"Low\n{monthly[trough_i]:,}",
            xy=(trough_i, monthly[trough_i]),
            xytext=(trough_i, monthly[trough_i] - 180),
            ha="center", va="top", fontsize=10.5, fontweight="bold",
            arrowprops=dict(arrowstyle="-", color="#999", lw=0.8))

ax.set_ylabel("Number of collisions", fontsize=13)
ax.set_xlabel("Month (2024)", fontsize=13)
ax.set_title(
    "Monthly Collision Counts — STATS19 2024\n"
    "with chronological Train / Validation / Test split",
    fontsize=14, pad=8)
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{int(x):,}"))
ax.set_xlim(monthly.index[0] - pd.offsets.Day(15),
            monthly.index[-1] + pd.offsets.Day(15))
ax.legend(fontsize=11, loc="lower right")
sns.despine(ax=ax)
plt.tight_layout()
save(fig, "eda_monthly_collisions.png")


# ─────────────────────────────────────────────────────────────────────────────
# CHART 4 — Severity by month (2-panel: stacked area + zoomed Fatal%)
# ─────────────────────────────────────────────────────────────────────────────
print("[4/11] Severity by month — 2-panel")
monthly_sev = (
    df_col.groupby([df_col["date"].dt.to_period("M"), TARGET])
    .size().unstack(fill_value=0)
)
monthly_sev_pct = monthly_sev.div(monthly_sev.sum(axis=1), axis=0) * 100
monthly_sev_pct.columns = [SEV_LABELS.get(c, str(c)) for c in monthly_sev_pct.columns]
monthly_sev_pct.index = monthly_sev_pct.index.to_timestamp()

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 7.5),
                                gridspec_kw={"height_ratios": [3, 1.2]})

# Top: stacked area
cols_ordered = [s for s in SEV_ORDER if s in monthly_sev_pct.columns]
colors_area  = [SEV_COLORS[s] for s in cols_ordered]
monthly_sev_pct[cols_ordered].plot.area(ax=ax1, color=colors_area, alpha=0.75, linewidth=0)

for ts, color in [(TRAIN_END, SPLIT_COLORS["Train"]), (VAL_END, SPLIT_COLORS["Test"])]:
    ax1.axvline(ts, color=color, linestyle="--", linewidth=1.5, alpha=0.75)
ax1.set_ylim(0, 100)
ax1.set_xlim(monthly_sev_pct.index[0], monthly_sev_pct.index[-1])
ax1.set_ylabel("Share of collisions (%)", fontsize=13)
ax1.set_title(
    "Severity Distribution Over Time — Confirming Target Stability\nSTATS19 2024",
    fontsize=14, pad=8)
ax1.legend(title="Severity", loc="upper right", fontsize=11)
ax1.set_xlabel("")

# Split labels on top panel
for ts, color, lbl in [
    (TRAIN_END - pd.Timedelta(days=35), SPLIT_COLORS["Train"], "Train"),
    (TRAIN_END + pd.Timedelta(days=20), SPLIT_COLORS["Val"],   "Val"),
    (VAL_END   + pd.Timedelta(days=20), SPLIT_COLORS["Test"],  "Test"),
]:
    ax1.text(ts, 101.5, lbl, ha="center", va="bottom", fontsize=10.5,
             color=color, fontweight="bold")
sns.despine(ax=ax1)

# Bottom: Fatal % zoomed
fatal_pct = monthly_sev_pct["Fatal"]
ax2.plot(fatal_pct.index, fatal_pct.values, color=SEV_COLORS["Fatal"],
         linewidth=2, marker="o", markersize=5)
ax2.fill_between(fatal_pct.index, fatal_pct.values,
                 color=SEV_COLORS["Fatal"], alpha=0.15)
ax2.axhline(fatal_pct.mean(), color=SEV_COLORS["Fatal"], linestyle=":",
            linewidth=1.3, alpha=0.7,
            label=f"Mean: {fatal_pct.mean():.2f}%")
for ts, color in [(TRAIN_END, SPLIT_COLORS["Train"]), (VAL_END, SPLIT_COLORS["Test"])]:
    ax2.axvline(ts, color=color, linestyle="--", linewidth=1.3, alpha=0.75)
ax2.set_ylim(0, fatal_pct.max() * 2.2)
ax2.set_xlim(monthly_sev_pct.index[0], monthly_sev_pct.index[-1])
ax2.set_ylabel("Fatal %", fontsize=12)
ax2.set_xlabel("Month (2024)", fontsize=13)
ax2.legend(fontsize=11, loc="upper right")
sns.despine(ax=ax2)

plt.tight_layout()
save(fig, "eda_severity_by_month.png")


# ─────────────────────────────────────────────────────────────────────────────
# CHART 5 — Vehicles per collision (capped x-axis + count labels)
# ─────────────────────────────────────────────────────────────────────────────
print("[5/11] Vehicles per collision")
veh_per_col = df_veh.groupby("collision_index").size()
veh_capped  = veh_per_col.clip(upper=6)
veh_counts  = veh_capped.value_counts().sort_index()
tick_labels = [str(i) if i < 6 else "6+" for i in veh_counts.index]

fig, ax = plt.subplots(figsize=(8, 3.8))
bars = ax.bar(range(len(veh_counts)), veh_counts.values,
              color="#3498db", edgecolor="white", width=0.6)
ax.set_xticks(range(len(veh_counts)))
ax.set_xticklabels(tick_labels, fontsize=13)
for bar, val in zip(bars, veh_counts.values):
    pct = val / len(veh_per_col) * 100
    ax.text(bar.get_x() + bar.get_width() / 2,
            bar.get_height() + veh_counts.max() * 0.012,
            f"{val:,}\n({pct:.1f}%)",
            ha="center", va="bottom", fontsize=11)
ax.set_xlabel("Vehicles involved per collision", fontsize=13)
ax.set_ylabel("Number of collisions", fontsize=13)
ax.set_title('Distribution of Vehicles per Collision\n(counts ≥ 6 grouped as "6+")',
             fontsize=14)
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{int(x):,}"))
ax.set_ylim(0, veh_counts.max() * 1.22)
sns.despine(ax=ax)
plt.tight_layout()
save(fig, "eda_vehicles_per_collision.png")


# ─────────────────────────────────────────────────────────────────────────────
# CHART 6 — Casualties per collision (capped x-axis + count labels)
# ─────────────────────────────────────────────────────────────────────────────
print("[6/11] Casualties per collision")
cas_per_col = df_cas.groupby("collision_index").size()
cas_capped  = cas_per_col.clip(upper=5)
cas_counts  = cas_capped.value_counts().sort_index()
tick_labels_c = [str(i) if i < 5 else "5+" for i in cas_counts.index]

fig, ax = plt.subplots(figsize=(8, 3.8))
bars = ax.bar(range(len(cas_counts)), cas_counts.values,
              color="#9b59b6", edgecolor="white", width=0.6)
ax.set_xticks(range(len(cas_counts)))
ax.set_xticklabels(tick_labels_c, fontsize=13)
for bar, val in zip(bars, cas_counts.values):
    pct = val / len(cas_per_col) * 100
    ax.text(bar.get_x() + bar.get_width() / 2,
            bar.get_height() + cas_counts.max() * 0.012,
            f"{val:,}\n({pct:.1f}%)",
            ha="center", va="bottom", fontsize=11)
ax.set_xlabel("Casualties per collision", fontsize=13)
ax.set_ylabel("Number of collisions", fontsize=13)
ax.set_title('Distribution of Casualties per Collision\n(counts ≥ 5 grouped as "5+")',
             fontsize=14)
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{int(x):,}"))
ax.set_ylim(0, cas_counts.max() * 1.22)
sns.despine(ax=ax)
plt.tight_layout()
save(fig, "eda_casualties_per_collision.png")


# ─────────────────────────────────────────────────────────────────────────────
# CHART 7 — Numeric distributions: speed limit boxplots + hour-of-day
# ─────────────────────────────────────────────────────────────────────────────
print("[7/11] Numeric distributions (speed limit + hour of day)")
SEV_ORDER_INT = [1, 2, 3]
sev_data = {code: col_eda[col_eda[TARGET] == code] for code in SEV_ORDER_INT}

fig, axes = plt.subplots(1, 2, figsize=(10, 4.5))

# Left: Speed limit box plots
bp_data   = [sev_data[c]["speed_limit"].dropna() for c in SEV_ORDER_INT]
bp_labels = [f"{SEV_LABELS[c]}\n(n={len(d):,})" for c, d in zip(SEV_ORDER_INT, bp_data)]

bx = axes[0].boxplot(
    bp_data, labels=bp_labels, patch_artist=True,
    medianprops={"color": "white", "linewidth": 2.5},
    flierprops={"marker": "o", "markersize": 2, "alpha": 0.2},
    whiskerprops={"linewidth": 1.2},
    capprops={"linewidth": 1.2},
    widths=0.52,
)
for patch, code in zip(bx["boxes"], SEV_ORDER_INT):
    patch.set_facecolor(SEV_COLORS_CODE[code])
    patch.set_alpha(0.82)
for i, (code, d) in enumerate(zip(SEV_ORDER_INT, bp_data), start=1):
    med = d.median()
    axes[0].text(i, med, f"{med:.0f} mph", ha="center", va="center",
                 fontsize=11.5, fontweight="bold", color="#222222",
                 bbox=dict(facecolor="white", alpha=0.75, pad=1.5,
                           boxstyle="round,pad=0.25", linewidth=0))
axes[0].set_title("Speed Limit by Severity", fontsize=14, fontweight="bold")
axes[0].set_ylabel("Speed Limit (mph)", fontsize=13)
axes[0].grid(axis="y", alpha=0.25)
sns.despine(ax=axes[0])

# Right: Fatal rate by hour (line chart — clearer signal than 100% stacked bar)
hour_counts = (
    col_eda.dropna(subset=["hour_of_day", TARGET])
    .groupby(["hour_of_day", TARGET])
    .size().unstack(fill_value=0)
)
fatal_by_hour = (hour_counts[1] / hour_counts.sum(axis=1) * 100).fillna(0)
axes[1].plot(fatal_by_hour.index, fatal_by_hour.values,
             color=SEV_COLORS["Fatal"], linewidth=2.2, marker="o", markersize=5)
axes[1].fill_between(fatal_by_hour.index, fatal_by_hour.values,
                     color=SEV_COLORS["Fatal"], alpha=0.15)
axes[1].axhline(fatal_by_hour.mean(), color=SEV_COLORS["Fatal"], linestyle=":",
                linewidth=1.3, alpha=0.7,
                label=f"Mean: {fatal_by_hour.mean():.2f}%")
for x0, x1 in [(-0.5, 5.5), (21.5, 23.5)]:
    axes[1].axvspan(x0, x1, color="#2c3e50", alpha=0.08, zorder=0)
night_y = fatal_by_hour.max() * 0.88
axes[1].text(2.5,  night_y, "Night", ha="center", va="top", fontsize=10,
             color="#555", fontstyle="italic")
axes[1].text(22.5, night_y, "Night", ha="center", va="top", fontsize=10,
             color="#555", fontstyle="italic")
axes[1].set_title("Fatal Rate by Hour of Day", fontsize=14, fontweight="bold")
axes[1].set_xlabel("Hour (0 = midnight)", fontsize=13)
axes[1].set_ylabel("Fatal collision rate (%)", fontsize=13)
axes[1].legend(fontsize=11, loc="upper right")
axes[1].set_xticks(range(0, 24, 2))
axes[1].grid(axis="y", alpha=0.25)
sns.despine(ax=axes[1])

plt.suptitle(
    "Key Numeric Features by Collision Severity — Collisions Table",
    fontsize=15, fontweight="bold", y=1.02)
plt.tight_layout()
save(fig, "eda_numeric_distributions.png")


# ─────────────────────────────────────────────────────────────────────────────
# CHART 8 — Categorical breakdown vs severity (shared legend)
# ─────────────────────────────────────────────────────────────────────────────
print("[8/11] Categorical breakdown vs severity")

cat_feature_labels = {
    "urban_or_rural_area": {
        1: "Urban", 2: "Rural",
    },
    "light_conditions": {
        1: "Daylight",
        4: "Dark – lights lit",
        5: "Dark – lights unlit",
        6: "Dark – no lighting",
        7: "Dark – unknown",
    },
    "road_type": {
        1: "Roundabout",
        2: "One-way street",
        3: "Dual carriageway",
        6: "Single carriageway",
        7: "Slip road",
    },
    "road_surface_conditions": {
        1: "Dry",
        2: "Wet / damp",
        3: "Snow",
        4: "Frost / ice",
        5: "Flood (>3 cm)",
    },
}

SEV_CODE_MAP = {1: "Fatal", 2: "Serious", 3: "Slight"}
fig, axes = plt.subplots(2, 2, figsize=(16, 11))
axes = axes.flatten()

for ax, (feat, label_map) in zip(axes, cat_feature_labels.items()):
    df_feat = col_eda[[feat, TARGET]].copy()
    df_feat[feat] = pd.to_numeric(df_feat[feat], errors="coerce")
    df_feat = df_feat[df_feat[feat].isin(label_map.keys())].copy()
    df_feat["sev_name"] = df_feat[TARGET].map(SEV_CODE_MAP)
    df_feat["cat_lbl"]  = df_feat[feat].map(label_map)

    ct = df_feat.groupby(["cat_lbl", "sev_name"]).size().unstack(fill_value=0)
    ct = ct.reindex(columns=SEV_ORDER, fill_value=0)
    ct_pct = ct.div(ct.sum(axis=1), axis=0) * 100
    ct_pct = ct_pct.sort_values("Fatal", ascending=True)

    row_totals = ct.loc[ct_pct.index].sum(axis=1)
    y_labels   = [f"{lbl}  (n={row_totals[lbl]:,})" for lbl in ct_pct.index]

    left = np.zeros(len(ct_pct))
    for sev in SEV_ORDER:
        vals = ct_pct[sev].values
        ax.barh(y_labels, vals, left=left,
                color=SEV_COLORS[sev], alpha=0.88, height=0.6, label=sev)
        if sev == "Fatal":
            for i, (v, l) in enumerate(zip(vals, left)):
                if v > 1.0:
                    ax.text(l + v / 2, i, f"{v:.1f}%",
                            ha="center", va="center", fontsize=10.5,
                            fontweight="bold", color="white")
        left += vals

    ax.set_xlim(0, 100)
    ax.set_xlabel("% of collisions in category", fontsize=12)
    pretty = feat.replace("_", " ").replace("or", "/").title()
    ax.set_title(pretty, fontsize=14, fontweight="bold")
    ax.grid(axis="x", alpha=0.25)
    ax.tick_params(axis="y", labelsize=11.5)
    sns.despine(ax=ax)

# Single shared legend at figure bottom
handles = [plt.Rectangle((0, 0), 1, 1, color=SEV_COLORS[s], alpha=0.88) for s in SEV_ORDER]
fig.legend(handles, SEV_ORDER, loc="lower center", ncol=3, fontsize=13,
           title="Severity", title_fontsize=13,
           bbox_to_anchor=(0.5, -0.03), frameon=True)
plt.suptitle(
    "Severity Breakdown by Key Categorical Features — Collisions Table\n"
    "(red annotation = Fatal %;  rows sorted by Fatal rate, highest at top)",
    fontsize=15, fontweight="bold", y=1.01)
plt.tight_layout()
save(fig, "eda_categorical_severity.png")


# ─────────────────────────────────────────────────────────────────────────────
# LOAD PARQUET FILES (for prep charts)
# ─────────────────────────────────────────────────────────────────────────────
print("\nLoading parquet splits...")
DATA_DIR = ROOT / "outputs" / "data"
df_train = pd.read_parquet(DATA_DIR / "train.parquet")
df_val   = pd.read_parquet(DATA_DIR / "val.parquet")
df_test  = pd.read_parquet(DATA_DIR / "test.parquet")

df_train["_split"] = "Train"
df_val["_split"]   = "Val"
df_test["_split"]  = "Test"
df = pd.concat([df_train, df_val, df_test], ignore_index=True)
df[TARGET] = pd.to_numeric(df[TARGET], errors="coerce")
print(f"  Merged: {df.shape}")
print(f"  Columns: {list(df.columns[:10])} ...")


# ─────────────────────────────────────────────────────────────────────────────
# CHART 9 — Numeric features by severity (merged dataset — box plots)
#   Fix: engine CC → cap at 99th percentile before plotting
# ─────────────────────────────────────────────────────────────────────────────
print("[9/11] Prep numeric distributions (box plots)")

df_plot = df.copy()
df_plot["_sev"] = df_plot[TARGET].map(SEV_LABELS)

NUMERIC_FEATS = [
    ("speed_limit",         "Speed Limit (mph)"),
    ("cas_age_min",         "Youngest Casualty Age"),
    ("veh_driver_age_mean", "Mean Driver Age"),
    ("hour_of_day",         "Hour of Day"),
    ("veh_engine_cc_mean",  "Mean Engine CC (capped 99th pct)"),
    ("veh_driver_imd_mean", "Mean Driver IMD Decile"),
]

fig, axes = plt.subplots(2, 3, figsize=(16, 9))
axes = axes.flatten()

for ax, (feat, label) in zip(axes, NUMERIC_FEATS):
    if feat not in df_plot.columns:
        ax.set_visible(False)
        continue

    groups = [df_plot.loc[df_plot["_sev"] == s, feat].dropna() for s in SEV_ORDER]

    # Cap engine CC at 99th percentile to prevent scale distortion
    if feat == "veh_engine_cc_mean":
        p99 = np.percentile(pd.concat(groups), 99)
        groups = [g.clip(upper=p99) for g in groups]

    bp = ax.boxplot(
        groups,
        labels=[f"{s}\n(n={len(g):,})" for s, g in zip(SEV_ORDER, groups)],
        patch_artist=True,
        medianprops={"color": "white", "linewidth": 2.5},
        flierprops={"marker": "o", "markersize": 1.5, "alpha": 0.15},
        whiskerprops={"linewidth": 1.2},
        capprops={"linewidth": 1.2},
        widths=0.52,
    )
    for patch, sev in zip(bp["boxes"], SEV_ORDER):
        patch.set_facecolor(SEV_COLORS[sev])
        patch.set_alpha(0.78)

    # Median annotation (outside the box for readability)
    for i, g in enumerate(groups, start=1):
        if len(g):
            med = g.median()
            ax.text(i, med, f"{med:.0f}", ha="center", va="center",
                    fontsize=10.5, fontweight="bold", color="#222222",
                    bbox=dict(facecolor="white", alpha=0.75, pad=1.5,
                              boxstyle="round,pad=0.25", linewidth=0))

    ax.set_title(label, fontsize=12.5, fontweight="bold")
    ax.grid(axis="y", alpha=0.25)
    ax.tick_params(axis="x", labelsize=10.5)
    sns.despine(ax=ax)

plt.suptitle(
    "Numeric Feature Distributions by Collision Severity — Merged Dataset (n=100,927)\n"
    "Includes cross-table vehicle and casualty features",
    fontsize=15, fontweight="bold", y=1.01)
plt.tight_layout()
save(fig, "prep_numeric_by_severity.png")


# ─────────────────────────────────────────────────────────────────────────────
# CHART 10 — Categorical breakdown (merged dataset) — fix junction_detail
# ─────────────────────────────────────────────────────────────────────────────
print("[10/11] Prep categorical breakdown")

# STATS19 2024 junction_detail coding (codes updated in 2024 release)
JUNCTION_MAP = {
    0:  "Not at junction",
    13: "T / staggered jn.",
    16: "Crossroads",
    17: "Multi-arm (>4)",
    18: "Roundabout",
    19: "Other junction",
}

prep_cat_features = {
    "weather_conditions": {
        1: "Fine",
        2: "Rain",
        3: "Snow",
        4: "Fine + high wind",
        5: "Rain + high wind",
        7: "Fog / mist",
    },
    "junction_detail": JUNCTION_MAP,
    "cas_type_mode": {
        1: "Driver / Rider",
        2: "Passenger",
        3: "Pedestrian",
    },
    "road_type": {
        1: "Roundabout",
        2: "One-way street",
        3: "Dual carriageway",
        6: "Single carriageway",
        7: "Slip road",
    },
}

df_cat = df.copy()
df_cat["_sev"] = df_cat[TARGET].map(SEV_LABELS)

fig, axes = plt.subplots(2, 2, figsize=(16, 13))
axes = axes.flatten()

for ax, (feat, label_map) in zip(axes, prep_cat_features.items()):
    if feat not in df_cat.columns:
        ax.text(0.5, 0.5, f"Column not found:\n{feat}",
                ha="center", va="center", transform=ax.transAxes, fontsize=13)
        ax.set_visible(True)
        continue

    sub = df_cat[[feat, "_sev"]].copy()
    sub[feat] = pd.to_numeric(sub[feat], errors="coerce")
    # isin works with float values from numeric conversion, so cast keys to float
    keys_float = [float(k) for k in label_map.keys()]
    sub = sub[sub[feat].isin(keys_float)].dropna()

    # If very few categories survive the filter, fall back to top-5 most frequent
    if len(sub[feat].unique()) < 2:
        numeric_col = pd.to_numeric(df_cat[feat], errors="coerce")
        top5 = numeric_col.value_counts().head(5).index.tolist()
        sub  = df_cat[[feat, "_sev"]].copy()
        sub[feat] = pd.to_numeric(sub[feat], errors="coerce")
        sub  = sub[sub[feat].isin(top5)].dropna()
        label_map = {int(k): label_map.get(int(k), f"Code {int(k)}") for k in top5}
        keys_float = [float(k) for k in label_map.keys()]

    # Map float values to string labels using integer keys
    float_to_label = {float(k): v for k, v in label_map.items()}
    sub["cat_lbl"] = sub[feat].map(float_to_label)
    sub = sub.dropna(subset=["cat_lbl"])

    ct = sub.groupby(["cat_lbl", "_sev"]).size().unstack(fill_value=0)
    ct = ct.reindex(columns=SEV_ORDER, fill_value=0)
    ct_pct = ct.div(ct.sum(axis=1), axis=0) * 100
    ct_pct = ct_pct.sort_values("Fatal", ascending=True)

    row_totals = ct.loc[ct_pct.index].sum(axis=1)
    y_labels   = [f"{lbl}  (n={row_totals[lbl]:,})" for lbl in ct_pct.index]

    left = np.zeros(len(ct_pct))
    for sev in SEV_ORDER:
        vals = ct_pct[sev].values if sev in ct_pct.columns else np.zeros(len(ct_pct))
        ax.barh(y_labels, vals, left=left,
                color=SEV_COLORS[sev], alpha=0.88, height=0.6, label=sev)
        if sev == "Fatal":
            for i, (v, l) in enumerate(zip(vals, left)):
                if v > 1.0:
                    ax.text(l + v / 2, i, f"{v:.1f}%",
                            ha="center", va="center", fontsize=10.5,
                            fontweight="bold", color="white")
        left += vals

    ax.set_xlim(0, 100)
    ax.set_xlabel("% of collisions in category", fontsize=12)
    ax.set_title(feat.replace("_", " ").title(), fontsize=14, fontweight="bold")
    ax.grid(axis="x", alpha=0.25)
    ax.tick_params(axis="y", labelsize=11.5)
    sns.despine(ax=ax)

handles = [plt.Rectangle((0, 0), 1, 1, color=SEV_COLORS[s], alpha=0.88) for s in SEV_ORDER]
fig.legend(handles, SEV_ORDER, loc="lower center", ncol=3, fontsize=13,
           title="Severity", title_fontsize=13,
           bbox_to_anchor=(0.5, -0.03), frameon=True)
plt.suptitle(
    "Severity Breakdown by Categorical Features — Merged Dataset\n"
    "(red annotation = Fatal %;  sorted by Fatal rate, highest at top)",
    fontsize=15, fontweight="bold", y=1.01)
plt.tight_layout()
save(fig, "prep_categorical_severity.png")


# ─────────────────────────────────────────────────────────────────────────────
# CHART 11 — NEW: Train / Val / Test split class distribution
# ─────────────────────────────────────────────────────────────────────────────
print("[11/11] NEW — Split class distribution comparison")

split_order = ["Train", "Val", "Test"]
split_stats = []
for split_name in split_order:
    sub = df[df["_split"] == split_name][TARGET].dropna()
    total = len(sub)
    for code, label in SEV_LABELS.items():
        n = (sub == code).sum()
        split_stats.append({
            "Split":    split_name,
            "Severity": label,
            "Count":    n,
            "Pct":      n / total * 100,
            "Total":    total,
        })
sdf = pd.DataFrame(split_stats)

fig, axes = plt.subplots(1, 3, figsize=(10, 4.5), sharey=False)

for ax, split_name in zip(axes, split_order):
    sub = sdf[sdf["Split"] == split_name].set_index("Severity").reindex(SEV_ORDER)
    colors = [SEV_COLORS[s] for s in SEV_ORDER]
    bars = ax.bar(sub.index, sub["Pct"], color=colors, edgecolor="white", width=0.55)
    for bar, row in zip(bars, sub.itertuples()):
        ax.text(bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 0.3,
                f"{row.Count:,}\n({row.Pct:.1f}%)",
                ha="center", va="bottom", fontsize=11.5, fontweight="bold")
    total = sub["Total"].iloc[0]
    ax.set_title(f"{split_name}\n(n={total:,})", fontsize=14, fontweight="bold",
                 color=SPLIT_COLORS[split_name])
    ax.set_ylabel("% of split" if split_name == "Train" else "", fontsize=13)
    ax.set_ylim(0, sub["Pct"].max() * 1.28)
    ax.tick_params(axis="x", labelsize=13)
    sns.despine(ax=ax)

# Date range annotations
date_ranges = ["Jan–Aug 2024", "Sep–Oct 2024", "Nov–Dec 2024"]
for ax, dr, split in zip(axes, date_ranges, split_order):
    ax.text(0.5, -0.13, dr, ha="center", va="top", transform=ax.transAxes,
            fontsize=11, color=SPLIT_COLORS[split], fontstyle="italic")

plt.suptitle(
    "Class Distribution per Split — Chronological Train / Val / Test\n"
    "Confirming stable Fatal rate across all three periods",
    fontsize=15, fontweight="bold", y=1.02)
plt.tight_layout()
save(fig, "eda_split_class_distribution.png")


print("\nAll 11 charts saved to outputs/eda/")
