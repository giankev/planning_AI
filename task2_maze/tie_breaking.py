"""Supplementary paired A* experiment. Run from the repository root."""

import csv
from pathlib import Path
from statistics import mean, stdev

from .experiments import SEARCH_SIZES, instances, limited_search, search_limits
from .maze import gen_maze
from .search import search

ROOT = Path("results/task2")
OUT = ROOT / "tie_breaking"
STRATEGIES = ("fifo", "higher_g")
LABELS = ("FIFO", "Higher-g")


def trials():
    with (ROOT / "data/search_raw.csv").open() as source:
        original = list(csv.DictReader(source))
    rows = []
    for h, w in SEARCH_SIZES:
        size = f"{h}x{w}"
        reference = {(int(r["seed"]), r["algorithm"]): r for r in original if r["size"] == size}
        seeds = sorted(seed for seed, algo in reference if algo == "ucs")
        if len(seeds) != 30:
            raise ValueError(f"Incomplete reference for {size}")
        for i, (seed, maze) in enumerate(instances(h, w, 30)):
            if seed != seeds[i]:
                raise ValueError(f"Seed mismatch for {size} at index {i}")
            order = STRATEGIES if i % 2 == 0 else STRATEGIES[::-1]
            plans = {s: limited_search(*maze, "astar", s) for s in order}
            fifo, higher = (plans[s] for s in STRATEGIES)
            optimal = int(reference[seed, "ucs"]["cost"])
            if fifo.status == "solved" and fifo.expanded != int(reference[seed, "astar"]["expanded"]):
                raise ValueError(f"FIFO mismatch on {size} seed {seed}")
            reduction = None
            if fifo.status == higher.status == "solved":
                reduction = 100 * (fifo.expanded - higher.expanded) / fifo.expanded
            for position, (strategy, plan) in enumerate(plans.items(), 1):
                if plan.status == "solved" and plan.cost != optimal:
                    raise ValueError(f"Nonoptimal {strategy} on {size} seed {seed}")
                rows.append(dict(size=size, seed=seed, tie_break=strategy, order=position,
                                 status=plan.status, cost=plan.cost, ucs_cost=optimal,
                                 expanded=plan.expanded, runtime_ms=1000 * plan.runtime_s,
                                 paired_reduction_pct=reduction))
    return rows


def summarize(rows):
    summaries, pairs = [], {}
    for h, w in SEARCH_SIZES:
        size = f"{h}x{w}"
        group = [r for r in rows if r["size"] == size]
        paired = [r["paired_reduction_pct"] for r in group
                  if r["tie_break"] == "fifo" and r["paired_reduction_pct"] is not None]
        pairs[size] = paired
        for strategy in STRATEGIES:
            runs = [r for r in group if r["tie_break"] == strategy]
            solved = [r for r in runs if r["status"] == "solved"]
            summary = dict(size=size, tie_break=strategy, trials=len(runs),
                           success_rate=len(solved)/len(runs))
            for metric in ("cost", "expanded", "runtime_ms"):
                values = [r[metric] for r in solved]
                summary["mean_" + metric] = mean(values) if values else None
                if metric != "cost":
                    summary["std_" + metric] = stdev(values) if len(values) > 1 else None
            summary.update(mean_paired_reduction_pct=mean(paired) if paired else None,
                           higher_g_fewer=sum(x > 0 for x in paired),
                           higher_g_equal=paired.count(0),
                           higher_g_more=sum(x < 0 for x in paired))
            summaries.append(summary)
    return summaries, pairs


def write_csv(name, rows):
    with (OUT / name).open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def figures(summary, pairs):
    from .visualization import COLORS, draw_path, plt, save

    def chart(title, ylabel):
        fig, ax = plt.subplots(figsize=(6.6, 4), layout="constrained")
        ax.set_title(title, weight="bold", pad=12)
        ax.set(xlabel="Grid dimensions", ylabel=ylabel)
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=0.25)
        ax.set_axisbelow(True)
        return fig, ax

    sizes = [s.replace("x", "×") for s in pairs]
    fig, ax = chart("A* expansions by tie-breaking rule", "Mean ± 1 SD (log scale)")
    for i, strategy in enumerate(STRATEGIES):
        group = [r for r in summary if r["tie_break"] == strategy]
        ax.errorbar([j + (i - 0.5)*0.12 for j in range(len(sizes))],
                    [r["mean_expanded"] for r in group],
                    yerr=[r["std_expanded"] for r in group], capsize=4,
                    fmt=["o-", "s--"][i], color=COLORS[i], label=LABELS[i])
    ax.set_xticks(range(len(sizes)), sizes)
    ax.set_yscale("log")
    ax.legend(frameon=False)
    save(fig, OUT / "expansions.png")

    fig, ax = chart("Higher-g compared with FIFO", "Paired reduction in expansions (%)")
    ax.axhline(0, color="#24344a", ls="--", lw=1)
    ax.boxplot(list(pairs.values()), tick_labels=sizes, patch_artist=True, widths=0.5,
               boxprops=dict(facecolor="#bde3e7", edgecolor=COLORS[0]),
               medianprops=dict(color=COLORS[1], linewidth=2))
    save(fig, OUT / "reductions.png")

    # Re-run only the preselected example with tracing, outside the benchmark.
    grid, start, goal = gen_maze(25, 25, 0)
    fig, axes = plt.subplots(1, 2, figsize=(10, 5.5), layout="constrained")
    fig.suptitle("25×25 · seed 0     /     Grey expanded cells · teal solution", weight="bold")
    for ax, strategy, label in zip(axes, STRATEGIES, LABELS):
        trace = []
        plan = search(grid, start, goal, tie_break=strategy, trace=trace)
        display = [row.copy() for row in grid]
        for r, c in trace:
            display[r][c] = -1
        draw_path(ax, display, plan.states, start, goal,
                  f"{label} · cost {plan.cost} · {plan.expanded} expanded")
    save(fig, OUT / "example.png")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with search_limits():
        rows = trials()
    summary, pairs = summarize(rows)
    write_csv("raw.csv", rows)
    write_csv("summary.csv", summary)
    figures(summary, pairs)
    print(f"{len(rows)} searches, {sum(map(len, pairs.values()))} solved pairs in {OUT}")


if __name__ == "__main__":
    main()
