"""Generate one maze and export an offline plan or symbolic execution."""

import argparse
from dataclasses import asdict
import json
from pathlib import Path

from .executive import SymbolicEnvironment, action_budget, navigate_unknown, run
from .maze import gen_maze
from .search import ALGORITHMS, search


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["offline", "online", "unknown"])
    parser.add_argument("--height", type=int, default=9)
    parser.add_argument("--width", type=int, default=9)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--algorithm", choices=ALGORITHMS, default="astar")
    parser.add_argument("--failure", type=float, default=0, help="online stall probability")
    parser.add_argument("--execution-seed", type=int, help="defaults to maze seed + 10000")
    parser.add_argument("--budget", type=int, help="defaults to four times grid area")
    parser.add_argument("--json", type=Path, help="write JSON here instead of stdout")
    parser.add_argument("--figure", type=Path, help="save a PNG or PDF")
    args = parser.parse_args()
    h, w = args.height, args.width
    if min(h, w) < 5:
        parser.error("Both dimensions must be at least 5")
    if args.mode != "offline" and args.algorithm != "astar":
        parser.error("Execution uses A*")
    if args.mode != "online" and (args.failure or args.execution_seed is not None):
        parser.error("Stochastic execution options require online mode")
    if not 0 <= args.failure <= 1:
        parser.error("Failure probability must be between zero and one")
    if args.budget is not None and (args.budget < 0 or args.mode == "offline"):
        parser.error("A nonnegative budget applies only to execution")
    grid, start, goal = gen_maze(h, w, args.seed)
    output = dict(mode=args.mode, height=h, width=w, seed=args.seed, start=start,
                  goal=goal, algorithm=args.algorithm)
    if args.mode == "offline":
        plan = search(grid, start, goal, args.algorithm)
        output.update(plan=asdict(plan))
        path = plan.states
        title = f"{args.algorithm} · cost {plan.cost}"
    else:
        budget = action_budget(h, w) if args.budget is None else args.budget
        output.update(budget=budget)
        if args.mode == "online":
            seed = args.execution_seed if args.execution_seed is not None else args.seed + 10000
            env = SymbolicEnvironment(grid, start, args.failure, seed)
            result = run(grid, start, goal, env.execute, budget)
            output.update(failure=args.failure, execution_seed=seed)
        else:
            env = SymbolicEnvironment(grid, start)
            result = navigate_unknown(h, w, start, goal, env.execute, env.sense, budget)
            optimal = search(grid, start, goal).cost
            output.update(optimal=optimal, ratio=result.movements / optimal if result.success else None)
            grid = result.knowledge
        output.update(execution=asdict(result))
        path = result.trajectory
        title = f"{args.mode} · {result.reason} · {result.attempts} attempts"

    content = json.dumps(output, indent=2)
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(content + "\n")
    else:
        print(content)
    if args.figure:
        from .visualization import export_path
        args.figure.parent.mkdir(parents=True, exist_ok=True)
        export_path(args.figure, grid, path, start, goal, title)


if __name__ == "__main__":
    main()
