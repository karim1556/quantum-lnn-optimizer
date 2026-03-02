"""
Visualize benchmark results for the Quantum LNN Optimizer project.

Produces six figures saved to results/:
  Fig 1 – NNC vs Swaps scatter (Baseline / Global / Hybrid – all families)
  Fig 2 – Grouped bar chart: Baseline vs Global vs Hybrid swaps per circuit
           (small circuits, ≤ 200 gates)
  Fig 3 – Swap growth vs Qubit count (per family, three methods)
  Fig 4 – Swap-ratio violin by family (Hybrid vs Baseline)
  Fig 5 – Percentage improvement: Global and Hybrid over Baseline
  Fig 6 – Mean improvement summary per benchmark family (bar)

Run from the project folder:
    python3 visualize_results.py
"""

import os
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
import seaborn as sns

# ── Style ─────────────────────────────────────────────────────────────────────
sns.set_theme(style="darkgrid", palette="muted", font_scale=1.1)
plt.rcParams.update({"figure.facecolor": "#1e1e2e", "axes.facecolor": "#1e1e2e",
                     "axes.edgecolor": "#585b70", "axes.labelcolor": "#cdd6f4",
                     "xtick.color": "#cdd6f4", "ytick.color": "#cdd6f4",
                     "text.color": "#cdd6f4", "grid.color": "#313244",
                     "legend.facecolor": "#313244", "legend.edgecolor": "#585b70"})

COL_BASE  = "#f38ba8"   # red   – Baseline
COL_GLOB  = "#89b4fa"   # blue  – Global
COL_HYBR  = "#a6e3a1"   # green – Hybrid
FAM_PAL   = {"QFT": "#89dceb", "RevLib": "#fab387", "Shor": "#cba6f7"}
SAVE_DIR  = "results"
os.makedirs(SAVE_DIR, exist_ok=True)

# ── Load ──────────────────────────────────────────────────────────────────────
df = pd.read_csv("results/benchmark_results.csv")

def family(name):
    if name.startswith("QFT"):   return "QFT"
    if name.startswith("Shor"):  return "Shor"
    return "RevLib"

df["family"] = df["circuit"].apply(family)
df["label"]  = df["circuit"].str.replace(r"\.txt$", "", regex=True)
print(f"Loaded {len(df)} circuits | families: {df['family'].value_counts().to_dict()}")


def savefig(fig, name):
    path = f"{SAVE_DIR}/{name}"
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
    print(f"Saved {path}")
    plt.close(fig)


# ── Figure 1 – NNC vs Swaps scatter, three methods ───────────────────────────
fig, axes = plt.subplots(1, 3, figsize=(16, 5), sharey=False)
fig.suptitle("NNC vs Swaps Required – All Benchmark Families",
             fontsize=14, fontweight="bold", color="#cdd6f4")

for ax, (col, label, color) in zip(
    axes,
    [("swaps_baseline", "Baseline",        COL_BASE),
     ("swaps_global",   "Global Reorder",  COL_GLOB),
     ("swaps_hybrid",   "Hybrid (paper)",  COL_HYBR)]
):
    for fam, grp in df.groupby("family"):
        ax.scatter(grp["nnc_original"], grp[col],
                   label=fam, color=FAM_PAL[fam], alpha=0.75,
                   s=55, edgecolors="white", linewidth=0.4)
    ax.set_title(label, color="#cdd6f4", fontsize=12, pad=8)
    ax.set_xlabel("Original NNC")
    ax.set_ylabel("Swaps Inserted" if ax is axes[0] else "")
    ax.xaxis.set_major_formatter(ticker.FuncFormatter(lambda x,_: f"{int(x):,}"))
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda x,_: f"{int(x):,}"))
    if ax is axes[0]:
        ax.legend(title="Family", fontsize=8)

plt.tight_layout()
savefig(fig, "fig1_nnc_vs_swaps.png")


# ── Figure 2 – Grouped bar chart (small circuits ≤ 200 gates, top 20) ────────
small  = df[df["gates"] <= 200].sort_values("swaps_baseline", ascending=False).head(20)
labels = small["label"].tolist()
x      = np.arange(len(labels))
w      = 0.28

fig, ax = plt.subplots(figsize=(15, 6))
fig.patch.set_facecolor("#1e1e2e")
ax.set_facecolor("#1e1e2e")

b1 = ax.bar(x - w,   small["swaps_baseline"], w, label="Baseline",       color=COL_BASE, edgecolor="#1e1e2e")
b2 = ax.bar(x,       small["swaps_global"],   w, label="Global Reorder", color=COL_GLOB, edgecolor="#1e1e2e")
b3 = ax.bar(x + w,   small["swaps_hybrid"],   w, label="Hybrid (paper)", color=COL_HYBR, edgecolor="#1e1e2e")

ax.set_xticks(x)
ax.set_xticklabels(labels, rotation=70, ha="right", fontsize=8)
ax.set_xlabel("Circuit")
ax.set_ylabel("Swaps Inserted")
ax.set_title("Baseline vs Global vs Hybrid – Small Circuits (≤ 200 gates, top 20)",
             fontsize=13, fontweight="bold")
ax.legend(framealpha=0.9)
plt.tight_layout()
savefig(fig, "fig2_grouped_swaps_bar.png")


# ── Figure 3 – Swap growth vs qubits (per family, 3 methods) ─────────────────
fig, axes = plt.subplots(1, 3, figsize=(15, 5), sharey=False)
fig.suptitle("Swap Growth vs Circuit Size (by Method and Family)",
             fontsize=13, fontweight="bold", color="#cdd6f4")

for ax, (col, title, color) in zip(
    axes,
    [("swaps_baseline", "Baseline",        COL_BASE),
     ("swaps_global",   "Global Reorder",  COL_GLOB),
     ("swaps_hybrid",   "Hybrid (paper)",  COL_HYBR)]
):
    trend = (df.groupby(["family", "qubits"])[col]
               .mean().reset_index()
               .rename(columns={col: "mean_swaps"}))
    for fam, grp in trend.groupby("family"):
        grp_s = grp.sort_values("qubits")
        ax.plot(grp_s["qubits"], grp_s["mean_swaps"],
                marker="o", label=fam, color=FAM_PAL[fam],
                linewidth=2, markersize=5)
    ax.set_title(title, color="#cdd6f4", fontsize=12)
    ax.set_xlabel("Qubits")
    ax.set_ylabel("Mean Swaps" if ax is axes[0] else "")
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda x,_: f"{int(x):,}"))
    if ax is axes[0]:
        ax.legend(title="Family", fontsize=8)

plt.tight_layout()
savefig(fig, "fig3_swaps_vs_qubits.png")


# ── Figure 4 – Swap-ratio violin (Hybrid vs Baseline) ────────────────────────
df["ratio_baseline"] = df["swaps_baseline"] / df["gates"].replace(0, 1)
df["ratio_hybrid"]   = df["swaps_hybrid"]   / df["gates"].replace(0, 1)
melt = df.melt(id_vars=["family"],
               value_vars=["ratio_baseline", "ratio_hybrid"],
               var_name="Method", value_name="Swap Ratio")
melt["Method"] = melt["Method"].map(
    {"ratio_baseline": "Baseline", "ratio_hybrid": "Hybrid"})

fig, ax = plt.subplots(figsize=(9, 5))
fig.patch.set_facecolor("#1e1e2e")
ax.set_facecolor("#1e1e2e")
sns.violinplot(data=melt, x="family", y="Swap Ratio", hue="Method",
               palette={"Baseline": COL_BASE, "Hybrid": COL_HYBR},
               inner="quartile", split=False, order=["QFT", "RevLib", "Shor"],
               ax=ax)
ax.axhline(1.0, color="white", linestyle="--", linewidth=1, alpha=0.6, label="ratio=1")
ax.set_title("Swap-Ratio Distribution: Baseline vs Hybrid",
             fontsize=13, fontweight="bold")
ax.legend(framealpha=0.9)
plt.tight_layout()
savefig(fig, "fig4_swap_ratio_violin.png")


# ── Figure 5 – Improvement % scatter (Hybrid & Global over Baseline) ─────────
fig, ax = plt.subplots(figsize=(10, 6))
fig.patch.set_facecolor("#1e1e2e")
ax.set_facecolor("#1e1e2e")

for fam, grp in df.groupby("family"):
    ax.scatter(grp["glob_improve_pct"], grp["hybr_improve_pct"],
               label=fam, color=FAM_PAL[fam], alpha=0.75,
               s=60, edgecolors="white", linewidth=0.4)

ax.axhline(0, color="#585b70", linewidth=0.8, linestyle="--")
ax.axvline(0, color="#585b70", linewidth=0.8, linestyle="--")
ax.set_xlabel("Global Reorder improvement % over Baseline")
ax.set_ylabel("Hybrid improvement % over Baseline")
ax.set_title("Swap Reduction: Global vs Hybrid (% over Baseline)",
             fontsize=13, fontweight="bold")
ax.legend(title="Family", framealpha=0.9)
plt.tight_layout()
savefig(fig, "fig5_improvement_scatter.png")


# ── Figure 6 – Mean improvement per family (bar summary) ─────────────────────
summary = df.groupby("family")[["glob_improve_pct", "hybr_improve_pct"]].mean()
summary.columns = ["Global", "Hybrid"]
summary = summary.reindex(["QFT", "RevLib", "Shor"])

x  = np.arange(len(summary))
w  = 0.35
fig, ax = plt.subplots(figsize=(8, 5))
fig.patch.set_facecolor("#1e1e2e")
ax.set_facecolor("#1e1e2e")
ax.bar(x - w/2, summary["Global"], w, label="Global Reorder", color=COL_GLOB, edgecolor="#1e1e2e")
ax.bar(x + w/2, summary["Hybrid"], w, label="Hybrid (paper)", color=COL_HYBR, edgecolor="#1e1e2e")
ax.set_xticks(x)
ax.set_xticklabels(summary.index, fontsize=11)
ax.set_ylabel("Mean Swap Reduction (%)")
ax.set_title("Mean Swap Reduction over Baseline per Benchmark Family",
             fontsize=13, fontweight="bold")
ax.axhline(0, color="#585b70", linewidth=0.8)
ax.legend(framealpha=0.9)
# Annotate bars
for bar in ax.patches:
    h = bar.get_height()
    ax.text(bar.get_x() + bar.get_width()/2, h + 0.3, f"{h:.1f}%",
            ha="center", va="bottom", fontsize=9, color="#cdd6f4")
plt.tight_layout()
savefig(fig, "fig6_mean_improvement_family.png")

print("\nAll 6 figures saved to results/")

