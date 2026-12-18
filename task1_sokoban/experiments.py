"""Reproducible Sokoban experiments. Run from the repository root."""

from concurrent.futures import ProcessPoolExecutor
import csv
import json
from pathlib import Path

from .environment import Board, State
from .generator import generate, save
from .planner import solve

ROOT = Path("results/task1")
CONFIGS = ["a-opt", "a-sat", "b-opt", "b-sat"]
GROUPS = [(1, 1), (2, 2), (2, 3), (3, 2), (3, 3)]
WORKERS = 3


def write_table(name, rows):
    with (ROOT / f"{name}.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def instances():
    records, rejected = [], []
    for size in (5, 10):
        for scenario, count in GROUPS:
            seen = set()
            for seed in range(100):
                name = f"g{size}-s{scenario}-b{count}-{seed:02}"
                try:
                    board, state, meta = generate(size, size, scenario, count, seed)
                except RuntimeError as error:
                    rejected.append([name, str(error)])
                    continue
                key = board, state.robot, tuple(sorted(state.boxes))
                if key in seen:
                    rejected.append([name, "duplicate"])
                    continue
                seen.add(key)
                save(ROOT / "instances" / name, board, state, meta)
                records.append(dict(instance=name, size=size, scenario=scenario, boxes=count,
                                    seed=seed, index=len(seen)-1))
                if len(seen) == 10:
                    break
            (ROOT / "rejections.json").write_text(json.dumps(rejected))
            if len(seen) != 10:
                raise RuntimeError(f"Insufficient layouts for {size}, {scenario}, {count}")
    write_table("instances", records)
    return records


def benchmark_one(record):
    folder = ROOT / "instances" / record["instance"]
    # A previous conversion may no longer be eligible after a new timeout.
    (folder / "converted.plan").unlink(missing_ok=True)
    k = record["index"] % 4
    rows = []
    for order, config in enumerate(CONFIGS[k:] + CONFIGS[:k]):
        result = solve(folder, *config.split("-"))
        rows.append(dict(**record, order=order+1, **result))
    (folder / "metrics.json").write_text(json.dumps(rows, indent=2))
    return rows


def benchmark():
    save(ROOT / "reference", Board(5, 5, 3, (13, 24), (3, 18)),
         State(11, "e", (6, 16)), dict(source="Homework p. 14"))
    for model, cost in [("a", 11), ("b", 20)]:
        if solve(ROOT / "reference", model, "opt")["cost"] != cost:
            raise RuntimeError("Reference check failed")
    records = instances()
    with ProcessPoolExecutor(WORKERS) as pool:
        rows = [r for group in pool.map(benchmark_one, records) for r in group]
    write_table("planning", rows)


def planning_summary():
    import pandas as pd

    data = pd.read_csv(ROOT / "planning.csv")
    data["solved"] = data.status == "solved"
    data["common"] = data.groupby("instance").solved.transform("all")
    rows = []
    for key, group in data.groupby(["size", "scenario", "boxes", "config"]):
        size, scenario, count, config = key
        shared = group[group.common]
        row = dict(size=size, scenario=scenario, boxes=count, config=config, trials=len(group),
                   solved=group.solved.sum(), coverage=group.solved.mean(),
                   timeout=(group.status == "timeout").sum(),
                   memory_limit=(group.status == "memory_limit").sum(), common=len(shared))
        for metric in ("cost", "runtime_s", "expanded", "moves", "pushes", "turns"):
            row[f"mean_{metric}"] = shared[metric].mean()
            row[f"sd_{metric}"] = shared[metric].std()
        rows.append(row)
    write_table("planning_summary", rows)


def metadata():
    from importlib.metadata import version
    import platform
    import subprocess
    import sys
    from .planner import DRIVER, SECONDS, MEMORY

    cpu = next(s for s in Path("/proc/cpuinfo").read_text().splitlines()
               if s.startswith("model name"))
    data = dict(cpu=cpu, memory=Path("/proc/meminfo").read_text().splitlines()[0],
                platform=platform.platform(), python=platform.python_version(),
                packages={p: version(p) for p in ["unified-planning", "up-fast-downward",
                          "fast-downward.translate", "numpy", "matplotlib", "pandas", "pytest"]},
                driver=subprocess.check_output([sys.executable, DRIVER, "--version"], text=True),
                opt="--search astar(lmcut())", sat="--alias lama-first",
                seconds=SECONDS, bytes_per_process=MEMORY, workers=WORKERS,
                time="perf_counter wall seconds, driver startup through exit including translation",
                generation="floor(area/8) walls, count+2 inverse pushes, seeds in instances.csv")
    (ROOT / "environment.json").write_text(json.dumps(data, indent=2))


def convert_one(record):
    from .generator import load
    from .planner import actions_from, convert, validate

    folder = ROOT / "instances" / record["instance"]
    original = actions_from(folder / "a-opt.plan")
    converted = convert(original, load(folder)[1].facing)
    validate(folder, "b", converted)
    a, b = record["a_opt"], record["b_opt"]
    if len(original) != a or not a <= b <= len(converted):
        raise ValueError(f"Inconsistent optimal costs for {folder}")
    (folder / "converted.plan").write_text("\n".join(converted) + "\n")
    gap = len(converted) - b
    return dict(**record, inserted_turns=len(converted)-a, converted=len(converted),
                gap=gap, relative_gap=gap/b, optimal=gap == 0)


def conversions():
    with (ROOT / "planning.csv").open() as stream:
        costs = {(r["instance"], r["config"]): int(r["cost"]) for r in csv.DictReader(stream)
                 if r["status"] == "solved"}
    with (ROOT / "instances.csv").open() as stream:
        records = list(csv.DictReader(stream))
    eligible = []
    for record in records:
        name = record["instance"]
        if (name, "a-opt") in costs and (name, "b-opt") in costs:
            eligible.append(dict(**record, a_opt=costs[name, "a-opt"], b_opt=costs[name, "b-opt"]))
    with ProcessPoolExecutor(WORKERS) as pool:
        rows = list(pool.map(convert_one, eligible))
    write_table("conversion", rows)
    import pandas as pd
    summary = pd.DataFrame(rows).groupby(["size", "scenario", "boxes"], sort=False).agg(
        pairs=("gap", "size"), optimal=("optimal", "sum"), optimal_rate=("optimal", "mean"),
        mean_gap=("gap", "mean"), mean_relative_gap=("relative_gap", "mean"))
    summary.to_csv(ROOT / "conversion_summary.csv")


def execute_pair(record):
    from .executive import execute
    from .generator import load

    name = record["instance"]
    board, state = load(ROOT / "instances" / name)
    seed = 1000*board.height + 100*board.scenario + int(record["seed"])
    rows = []
    for mode in ("deterministic", "stochastic"):
        output = ROOT / "execution" / name / mode
        metrics = execute(board, state, output, 4*board.height*board.width,
                          seed, mode == "stochastic")
        rows.append(dict(**record, mode=mode, execution_seed=seed, **metrics))
    return rows


def executions():
    with (ROOT / "instances.csv").open() as stream:
        subset = [r for r in csv.DictReader(stream)
                  if int(r["index"]) < 5 and int(r["boxes"]) <= 2]
    with ProcessPoolExecutor(WORKERS) as pool:
        rows = [r for group in pool.map(execute_pair, subset) for r in group]
    write_table("execution", rows)
    import pandas as pd
    metrics = ["success", "initial_length", "attempts", "movements", "turns",
               "push_attempts", "failed_pushes", "replans", "planning_s", "overhead"]
    groups = pd.DataFrame(rows).groupby(["size", "scenario", "boxes", "mode"], sort=False)
    summary = groups[metrics].agg(["mean", "std"])
    summary.columns = ["_".join(c) for c in summary.columns]
    summary["trials"] = groups.size()
    summary.to_csv(ROOT / "execution_summary.csv")


def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    metadata()
    benchmark()
    planning_summary()
    conversions()
    executions()
    from .visualization import main as figures
    figures()


if __name__ == "__main__":
    main()
