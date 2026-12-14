"""Headless figure export for experiments and individual runs."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

from .maze import gen_maze
from .search import search

COLORS = ["#00738a", "#cc561d", "#6042a2"]
LABELS = {"ucs": "UCS", "greedy": "Greedy", "astar": "A*"}


def save(fig, path):
    fig.savefig(path, dpi=240, bbox_inches="tight")
    plt.close(fig)


def draw_path(ax, grid, trajectory, start, goal, title):
    ax.imshow(grid, cmap=ListedColormap(["#c4cbd2", "#fcfaf4", "#24344a"]),
              vmin=-1, vmax=1, interpolation="nearest")
    rows, cols = zip(*trajectory)
    ax.plot(cols, rows, color=COLORS[0], linewidth=2)
    for a, b in zip(trajectory, trajectory[1:]):
        if a == b:
            ax.scatter(a[1], a[0], color=COLORS[1], marker="x", zorder=3)
    for cell, label in [(start, "S"), (goal, "G")]:
        ax.text(cell[1], cell[0], label, ha="center", va="center", color="white",
                weight="bold", bbox=dict(boxstyle="circle,pad=0.2", fc=COLORS[2], ec="none"))
    ax.set_title(title, fontsize=11)
    ax.set_axis_off()


def export_path(path, grid, trajectory, start, goal, title):
    fig, ax = plt.subplots(figsize=(7, 6), layout="constrained")
    draw_path(ax, grid, trajectory, start, goal, title)
    save(fig, path)


def panels(title, count):
    fig, axes = plt.subplots(1, count, figsize=(4 * count, 3.65), layout="constrained")
    fig.suptitle(title, weight="bold", fontsize=13)
    for ax in axes:
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=0.25)
        ax.tick_params(labelsize=9)
    return fig, axes


def experiment_figures(folder, summaries, unknown, traces):
    fig, axes = panels("Offline search   /   means on solved mazes", 3)
    for ax, metric, label in zip(axes, ["cost", "expanded", "runtime_ms"],
                                 ["Path cost", "Expanded nodes", "Search time (ms)"]):
        for (algo, group), color, marker in zip(summaries["search"].groupby("algorithm", sort=False),
                                                COLORS, ["o", "s", "^"]):
            ax.plot(group["size"], group["mean_" + metric], marker=marker, color=color,
                    label=LABELS[algo], mfc="white" if algo == "astar" else color,
                    linestyle="--" if algo == "astar" else "-")
        ax.set_yscale("log")
        ax.set_title(label + " · log scale", fontsize=10)
        ax.set_xlabel("Grid dimensions")
    axes[0].legend(frameon=False)
    save(fig, folder / "search.png")

    fig, axes = panels("Known maze   /   mean execution effort", 2)
    for (size, group), color in zip(summaries["online"].groupby("size", sort=False), COLORS):
        axes[0].plot(group.probability, group.mean_attempts, "o-", color=color, label=size)
        axes[0].plot(group.probability, group.mean_initial_length, "--", color=color)
        axes[1].plot(group.probability, group.mean_replans, "o-", color=color, label=size)
    for ax, title in zip(axes, ["Attempts (dashed = initial length)", "Replans"]):
        ax.set_title(title, fontsize=10)
        ax.set_xlabel("Failure probability")
        ax.set_xticks(sorted(summaries["online"].probability.unique()))
        ax.set_ylim(bottom=0)
        ax.legend(frameon=False)
    save(fig, folder / "online.png")

    fig, axes = panels("Unknown maze   /   paired successful runs", 2)
    for (size, group), color in zip(unknown[unknown.success].groupby("size", sort=False), COLORS):
        axes[0].scatter(group.optimal, group.distance, color=color, alpha=0.6, label=size)
        axes[1].scatter(group.replans, group.ratio, color=color, alpha=0.6, label=size)
    axes[0].axline((0, 0), slope=1, linestyle="--", color="gray", label="Optimal")
    axes[0].set(xlabel="Known optimal cost", ylabel="Distance travelled")
    axes[1].set(xlabel="Replans", ylabel="Distance / optimum")
    axes[0].legend(frameon=False)
    save(fig, folder / "unknown.png")

    fig, axes = plt.subplots(1, 3, figsize=(12, 3.8), layout="constrained")
    grid, start, goal = gen_maze(12, 16, 1)
    optimal = search(grid, start, goal)
    draw_path(axes[0], grid, optimal.states, start, goal, f"A* · {optimal.cost} moves")
    for ax, mode in zip(axes[1:], ["known", "unknown"]):
        trial = next(t for t in traces if t["size"] == "12x16" and t["seed"] == 1
                     and t["mode"] == mode and t.get("probability", 0.3) == 0.3)
        label = "Known · p = 0.3" if mode == "known" else "Unknown"
        draw_path(ax, trial["knowledge"] or grid, trial["trajectory"], start, goal,
                  f"{label} · {trial['attempts']} attempts")
    fig.suptitle("Seed 1   /   teal route, orange × for stalls, grey for unseen cells", weight="bold")
    save(fig, folder / "trajectories.png")
