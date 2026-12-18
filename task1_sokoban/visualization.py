"""Rebuild six figures exclusively from saved measurements and traces."""

import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
from matplotlib.colors import LinearSegmentedColormap
import pandas as pd

from .experiments import ROOT, CONFIGS, GROUPS

COLORS = ["#00738a", "#cc561d", "#6042a2", "#ac3975"]
DARK = "#24344a"
FIG = ROOT / "figures"


def save(fig, name):
    fig.savefig(FIG / f"{name}.png", dpi=240, bbox_inches="tight")
    plt.close(fig)


def tidy(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.25)
    ax.set_axisbelow(True)


def planning():
    data = pd.read_csv(ROOT / "planning_summary.csv")
    common = int(data.common.sum()/len(CONFIGS))
    labels = [f"S{s} · {b} box" + ("es" if b > 1 else "") for s, b in GROUPS]
    table = data.pivot(index=["size", "scenario", "boxes"], columns="config", values="coverage")
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.5), layout="constrained")
    fig.suptitle("Planning coverage   /   10 layouts per group", weight="bold")
    for size, ax in zip([5, 10], axes):
        rates = table.loc[size, CONFIGS].to_numpy()
        ax.imshow(rates, vmin=0, vmax=1, aspect="auto",
                  cmap=LinearSegmentedColormap.from_list("coverage", ["#fcfaf4", COLORS[0]]))
        ax.set_xticks(range(4), [c.upper() for c in CONFIGS])
        ax.set_yticks(range(5), labels)
        ax.set_title(f"{size}×{size}")
        for i, row in enumerate(rates):
            for j, rate in enumerate(row):
                ax.text(j, i, f"{rate:.0%}", ha="center", va="center",
                        color="white" if rate > .55 else DARK, weight="bold")
                if rate < 1:
                    ax.add_patch(Rectangle((j-.48, i-.47), .96, .94, fc="none",
                                           ec="#ffcb71", lw=2))
    save(fig, "coverage")

    for name, metrics in [("effort", [("runtime_s", "Wall time (s)"), ("expanded", "Expanded states")]),
                          ("cost", [("cost", "Plan length")])]:
        fig, axes = plt.subplots(len(metrics), 2, figsize=(10, 3*len(metrics)+1),
                                 layout="constrained", squeeze=False, sharey="row")
        fig.suptitle(f"Means on {common} layouts solved by all configurations", weight="bold")
        for col, size in enumerate([5, 10]):
            group = data[data["size"] == size]
            axes[0, col].set_title(f"{size}×{size}")
            for row, (metric, label) in enumerate(metrics):
                ax = axes[row, col]
                tidy(ax)
                for i, config in enumerate(CONFIGS):
                    values = group[group.config == config]["mean_" + metric]
                    ax.plot([j + (i-1.5)*.045 for j in range(5)], values,
                            marker=["o", "s", "^", "D"][i], color=COLORS[i],
                            ls="--" if i % 2 else "-", label=config.upper())
                ax.set_xticks(range(5), [s.replace(" · ", "\n") for s in labels], fontsize=9)
                if metric == "expanded":
                    ax.set_yscale("log")
                    label += " (log)"
                else:
                    ax.set_ylim(0, 1.10 * data["mean_" + metric].max())
                if col == 0:
                    ax.set_ylabel(label)
        axes[0, 1].legend(loc="upper left", bbox_to_anchor=(1, 1), frameon=False)
        save(fig, name)


def conversion():
    data = pd.read_csv(ROOT / "conversion.csv")
    fig, ax = plt.subplots(figsize=(6, 5), layout="constrained")
    tidy(ax)
    for (size, group), color, marker in zip(data.groupby("size"), COLORS, ["o", "^"]):
        ax.scatter(group.b_opt, group.converted, color=color, marker=marker, alpha=.65,
                   label=f"{size}×{size} (n={len(group)})")
    ax.axline((0, 0), slope=1, ls="--", color=DARK, label="Equal cost")
    ax.set(xlabel="Optimal Model B cost", ylabel="Converted Model A cost",
           title="Cost after inserting minimum turns")
    upper = data.converted.max() + 2
    ax.set(xlim=(0, upper), ylim=(0, upper), aspect="equal")
    ax.legend(frameon=False)
    save(fig, "conversion")


def execution():
    data = pd.read_csv(ROOT / "execution_summary.csv")
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.8), layout="constrained")
    fig.suptitle("Mean of five layouts   /   S1 one box · S2 and S3 two boxes", weight="bold")
    for ax, metric, title in zip(axes, ["attempts", "failed_pushes", "replans"],
                                 ["Action attempts", "Failed pushes", "Replans"]):
        tidy(ax)
        for i, (mode, group) in enumerate(data.groupby("mode")):
            ax.bar([j + (i-.5)*.38 for j in range(6)], group[metric+"_mean"],
                   width=.38, color=COLORS[i], label=mode.capitalize())
        ax.set_xticks(range(6), [f"S{s}\n{n}×{n}" for n in (5, 10) for s in (1, 2, 3)], fontsize=8)
        ax.set_title(title, fontsize=11)
    axes[0].legend(frameon=False, fontsize=8)
    save(fig, "execution")


def snapshots():
    trace = json.loads((ROOT / "execution/g5-s2-b2-00/stochastic/trace.json").read_text())
    board = trace["board"]
    states = [trace["initial"]] + [e["actual"] for e in trace["events"]]
    mid = next(i for i, s in enumerate(states) if None in s["boxes"])
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.8), layout="constrained")
    fig.suptitle("Scenario 2   /   5×5 · seed 0 · dashed delivery cell", weight="bold")
    for ax, index in zip(axes, [0, mid, len(states)-1]):
        state = states[index]
        ax.set(xlim=(0, 5), ylim=(5, 0), aspect="equal")
        ax.set_axis_off()
        ax.set_title(f"Attempt {index} · {state['boxes'].count(None)} delivered", fontsize=11)
        for cell in range(25):
            y, x = divmod(cell, 5)
            ax.add_patch(Rectangle((x, y), 1, 1, ec="#b8c2c7",
                                   fc=DARK if cell in board["walls"] else "#fcfaf4"))
            if cell in board["targets"]:
                ax.add_patch(Rectangle((x+.08, y+.08), .84, .84, ec=COLORS[3],
                                       fc="#ffe6ec", ls="--", lw=2))
            if cell in state["boxes"]:
                ax.add_patch(Rectangle((x+.17, y+.17), .66, .66, fc=COLORS[1]))
                ax.text(x+.5, y+.5, f"b{state['boxes'].index(cell)}", ha="center",
                        va="center", color="white", weight="bold")
            if cell == state["robot"]:
                ax.add_patch(Circle((x+.5, y+.5), .33, color=COLORS[0]))
                ax.text(x+.5, y+.5, "↑→↓←"["nesw".index(state["facing"])],
                        va="center", ha="center", color="white", fontsize=16)
    save(fig, "states")


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    planning()
    conversion()
    execution()
    snapshots()


if __name__ == "__main__":
    main()
