"""LAB 1: vẽ hình cho báo cáo từ các JSON đã sinh (không chạy lại Spark).

Đầu vào : reports/lab1/e1_parallel.json, reports/lab1/e2_query.json
Đầu ra  : reports/lab1/figures/fig1_kdd_pipeline.png, fig2_e1_parallel.png, fig3_e2_hourly.png
Cần     : pip install -r requirements-extra.txt (matplotlib)
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "reports" / "lab1"
FIG = LAB / "figures"
FIG.mkdir(parents=True, exist_ok=True)

BLUE, ORANGE = "#257de0", "#f47230"
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
plt.rcParams.update({"font.family": "Arial", "font.size": 10, "axes.edgecolor": AXIS,
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False})


def kdd_pipeline():
    steps = [("Input\nhour.csv", "Selection", "Lab 1-2"),
             ("Spark\nlocal[2]", "Ingestion", "Lab 1-2"),
             ("Bronze\nParquet", "Lưu trữ", "Lab 2"),
             ("Silver\n(làm sạch)", "Preprocessing\nTransformation", "Lab 3"),
             ("Machine\nLearning", "Data Mining", "Lab 4"),
             ("Metrics\nRMSE/MAE/R²", "Evaluation", "Lab 4")]
    fig, ax = plt.subplots(figsize=(11, 2.8))
    ax.set_xlim(0, 6 * 1.8)
    ax.set_ylim(0, 2.6)
    ax.axis("off")
    for i, (name, stage, lab) in enumerate(steps):
        x = 0.15 + i * 1.8
        ax.add_patch(FancyBboxPatch((x, 0.95), 1.4, 0.95, boxstyle="round,pad=0.02,rounding_size=0.08",
                                    fc="#eef5fd", ec=BLUE, lw=1.5))
        ax.text(x + 0.7, 1.42, name, ha="center", va="center", color=INK, fontsize=10, weight="bold")
        ax.text(x + 0.7, 0.62, stage, ha="center", va="center", color=INK2, fontsize=8.5)
        ax.text(x + 0.7, 2.2, lab, ha="center", va="center", color=INK2, fontsize=8.5, style="italic")
        if i < len(steps) - 1:
            ax.annotate("", xy=(x + 1.8, 1.42), xytext=(x + 1.42, 1.42),
                        arrowprops=dict(arrowstyle="-|>", color=INK2, lw=1.4))
    fig.savefig(FIG / "fig1_kdd_pipeline.png", dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def e1_chart():
    d = json.loads((LAB / "e1_parallel.json").read_text(encoding="utf-8"))
    res = d["results"]
    names = [r["master"] for r in res]
    med = [r["median_s"] for r in res]
    fig, ax = plt.subplots(figsize=(5.5, 3.4))
    bars = ax.bar(names, med, width=0.45, color=BLUE, edgecolor="white", linewidth=2)
    ax.yaxis.grid(True, color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.set_ylabel("Median thời gian job (giây)")
    for b, r in zip(bars, res):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.03,
                f"{r['median_s']:.3f} s\nCPU {r['cpu_util_pct']:.0f}%", ha="center", va="bottom",
                color=INK, fontsize=9)
    ax.set_ylim(0, max(med) * 1.35)
    ax.set_title(f"local[2] nhanh hơn {d['speedup_local2_vs_local1']:.2f}×, không phải 2×", color=INK, fontsize=11, loc="left")
    fig.savefig(FIG / "fig2_e1_parallel.png", dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def e2_chart():
    rows = json.loads((LAB / "e2_query.json").read_text(encoding="utf-8"))["rows"]
    fig, ax = plt.subplots(figsize=(8, 3.6))
    for wd, color, label in [(1, BLUE, "Ngày làm việc"), (0, ORANGE, "Ngày nghỉ/lễ")]:
        pts = sorted((r["hr"], r["avg_cnt"]) for r in rows if r["workingday"] == wd)
        xs, ys = zip(*pts)
        ax.plot(xs, ys, color=color, lw=2, marker="o", ms=4, label=label)
    ax.set_xticks(range(0, 24, 2))
    ax.set_xlim(-0.5, 23.5)
    ax.yaxis.grid(True, color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.set_xlabel("Giờ trong ngày (hr)")
    ax.set_ylabel("cnt trung bình (lượt/giờ)")
    ax.set_ylim(0, None)
    ax.legend(frameon=False, loc="upper left", labelcolor=INK2)
    fig.savefig(FIG / "fig3_e2_hourly.png", dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    kdd_pipeline()
    e1_chart()
    e2_chart()
    print("Đã ghi hình vào", FIG)
