"""Generate, solve, validate and execute symbolic Sokoban instances."""

import argparse
import json
from pathlib import Path

from .executive import execute
from .generator import generate, load, save
from .planner import actions_from, solve, validate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    create = commands.add_parser("generate")
    plan = commands.add_parser("solve")
    check = commands.add_parser("validate")
    run = commands.add_parser("execute")
    commands.add_parser("experiments", help="regenerate results/task1")
    commands.add_parser("figures", help="plot the archived results")
    for command in [create, plan, check, run]:
        command.add_argument("folder", type=Path)
    for command in [plan, check]:
        command.add_argument("--model", choices=["a", "b"], default="b")
    for command in [create, run]:
        command.add_argument("--seed", type=int, default=0)
    create.add_argument("--height", type=int, default=5)
    create.add_argument("--width", type=int, default=5)
    create.add_argument("--scenario", type=int, choices=[1, 2, 3], default=1)
    create.add_argument("--boxes", type=int)
    create.add_argument("--extra", type=int, default=2)
    plan.add_argument("--engine", choices=["opt", "sat"], default="opt")
    check.add_argument("plan", type=Path)
    run.add_argument("--budget", type=int)
    run.add_argument("--stochastic", action="store_true")
    args = parser.parse_args()
    if args.command == "experiments":
        from .experiments import main as experiments
        experiments()
    elif args.command == "figures":
        from .visualization import main as figures
        figures()
    elif args.command == "generate":
        count = args.boxes if args.boxes is not None else (1 if args.scenario == 1 else 2)
        save(args.folder, *generate(args.height, args.width, args.scenario, count,
                                    args.seed, args.extra))
        print(args.folder / "layout.json")
    elif args.command == "solve":
        print(json.dumps(solve(args.folder, args.model, args.engine), indent=2))
    elif args.command == "validate":
        validate(args.folder, args.model, actions_from(args.plan))
        print("Valid plan in PDDL and symbolic replay")
    else:
        board, state = load(args.folder)
        budget = args.budget if args.budget is not None else 4*board.height*board.width
        result = execute(board, state, args.folder / "execution", budget,
                         args.seed, args.stochastic)
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
