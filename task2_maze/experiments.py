"""Reproduce the three Task 2 experiments on Linux."""

import argparse
from contextlib import contextmanager
from dataclasses import asdict
from importlib.metadata import version
import json
from pathlib import Path
import platform
import resource
import signal
from time import perf_counter

from .executive import SymbolicEnvironment, action_budget, navigate_unknown, run
from .maze import gen_maze
from .search import ALGORITHMS, Plan, search

SEARCH_SIZES = [(9, 9), (25, 25), (50, 50), (100, 100)]
ONLINE_SIZES = [(8, 8), (12, 16)]
PROBABILITIES = (0.0, 0.1, 0.3)
TIME_LIMIT = 5
MEMORY_MIB = 512


def timeout(signum, frame):
    raise TimeoutError


@contextmanager
def search_limits():
    """Limit virtual address space before importing plotting/data libraries."""
    old = resource.getrlimit(resource.RLIMIT_AS)
    limit = MEMORY_MIB * 1024**2
    if old[0] != resource.RLIM_INFINITY:
        limit = min(limit, old[0])
    resource.setrlimit(resource.RLIMIT_AS, (limit, old[1]))
    previous = signal.signal(signal.SIGALRM, timeout)
    try:
        yield resource.getrlimit(resource.RLIMIT_AS)[0]
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)
        resource.setrlimit(resource.RLIMIT_AS, old)


def limited_search(grid, start, goal, algorithm, tie_break="fifo"):
    begin = perf_counter()
    signal.setitimer(signal.ITIMER_REAL, TIME_LIMIT)
    try:
        return search(grid, start, goal, algorithm, tie_break)
    except (TimeoutError, MemoryError) as error:
        status = "timeout" if isinstance(error, TimeoutError) else "memory_limit"
        return Plan(status, [], [], None, None, perf_counter() - begin)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


def instances(h, w, count):
    """Take the first distinct grids in seed order before evaluating them."""
    seen = set()
    seed = 0
    while len(seen) < count:
        if seed >= 1000:
            raise ValueError("Insufficient distinct grids among first 1000 seeds")
        maze = gen_maze(h, w, seed)
        key = bytes(v for row in maze[0] for v in row)
        if key not in seen:
            seen.add(key)
            yield seed, maze
        seed += 1


def offline_trials(count):
    rows = []
    for h, w in SEARCH_SIZES:
        for index, (seed, maze) in enumerate(instances(h, w, count)):
            k = index % len(ALGORITHMS)
            for algorithm in ALGORITHMS[k:] + ALGORITHMS[:k]:
                plan = limited_search(*maze, algorithm)
                rows.append(dict(size=f"{h}x{w}", seed=seed, algorithm=algorithm,
                                 status=plan.status, solved=plan.status == "solved",
                                 cost=plan.cost, expanded=plan.expanded,
                                 runtime_ms=1000 * plan.runtime_s))
    return rows


def online_trials(count):
    known, unknown, traces = [], [], []
    for h, w in ONLINE_SIZES:
        for seed, (grid, start, goal) in instances(h, w, count):
            budget = action_budget(h, w)
            config = dict(size=f"{h}x{w}", seed=seed, budget=budget)
            execution_seed = 10000 + seed
            for p in PROBABILITIES:
                env = SymbolicEnvironment(grid, start, p, execution_seed)
                result = run(grid, start, goal, env.execute, budget)
                length = result.initial_plan.cost
                known.append(dict(**config, probability=p, execution_seed=execution_seed,
                                  success=result.success, reason=result.reason,
                                  initial_length=length, attempts=result.attempts,
                                  movements=result.movements, replans=result.replans,
                                  overhead=result.attempts - length if result.success else None))
                traces.append(dict(**config, mode="known", probability=p,
                                   execution_seed=execution_seed, **asdict(result)))

            env = SymbolicEnvironment(grid, start)
            result = navigate_unknown(h, w, start, goal, env.execute, env.sense, budget)
            optimal = search(grid, start, goal).cost
            unknown.append(dict(**config, success=result.success, reason=result.reason,
                                distance=result.movements, optimal=optimal,
                                ratio=result.movements / optimal if result.success else None,
                                replans=result.replans))
            traces.append(dict(**config, mode="unknown", optimal=optimal, **asdict(result)))
    return known, unknown, traces


def summarize(frame, keys, metrics, flag):
    """Keep all runs for success counts, use solved runs for metric means."""
    groups = frame.groupby(keys, sort=False)
    summary = groups[flag].agg(["size", "sum", "mean"])
    summary.columns = ["trials", "solved", "success_rate"]
    summary["failures"] = summary.trials - summary.solved
    means = frame[frame[flag]].groupby(keys, sort=False)[metrics].mean()
    return summary.join(means.add_prefix("mean_")).reset_index()


def metadata(seeds, memory):
    cpu = next(line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text()
               .splitlines() if line.startswith("model name"))
    return dict(cpu=cpu, memory=Path("/proc/meminfo").read_text().splitlines()[0],
                os=platform.platform(), python=platform.python_version(),
                packages={p: version(p) for p in ("numpy", "pandas", "pytest", "matplotlib")},
                seeds={size: sorted(values) for size, values in seeds.items()}, search_address_space_bytes=memory,
                search_wall_seconds=TIME_LIMIT, clock="time.perf_counter")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke", action="store_true", help="two seeds, separate output")
    parser.add_argument("--output", type=Path, default=Path("results/task2"))
    args = parser.parse_args()
    root = args.output / "smoke" if args.smoke else args.output
    data = root / "data"
    figures = root / "figures"
    data.mkdir(parents=True, exist_ok=True)
    figures.mkdir(parents=True, exist_ok=True)
    count = 2 if args.smoke else 30
    with search_limits() as memory:
        offline = offline_trials(count)
    known, unknown, traces = online_trials(count)

    seeds = {}
    for row in offline + unknown:
        seeds.setdefault(row["size"], set()).add(row["seed"])

    import pandas as pd
    from .visualization import experiment_figures

    (data / "environment.json").write_text(json.dumps(metadata(seeds, memory), indent=2))
    (data / "executions.json").write_text(json.dumps(traces))
    summaries = {}
    for name, rows, keys, metrics, flag in [
        ("search", offline, ["size", "algorithm"], ["cost", "expanded", "runtime_ms"], "solved"),
        ("online", known, ["size", "probability"],
         ["initial_length", "attempts", "movements", "replans", "overhead"], "success"),
        ("unknown", unknown, ["size"], ["distance", "optimal", "ratio", "replans"], "success"),
    ]:
        frame = pd.DataFrame(rows)
        summary = summarize(frame, keys, metrics, flag)
        frame.to_csv(data / f"{name}_raw.csv", index=False)
        summary.to_csv(data / f"{name}_summary.csv", index=False)
        summaries[name] = summary
        print(name, len(rows), "trials,", summary.failures.sum(), "failures")
    experiment_figures(figures, summaries, pd.DataFrame(unknown), traces)


if __name__ == "__main__":
    main()
