"""Model B execution with complete state observations and fresh PDDL on mismatch."""

from dataclasses import asdict
import json
from pathlib import Path
from random import Random

from .environment import step
from .generator import save
from .planner import actions_from, solve


class Simulator:
    def __init__(self, board, state, probabilities, seed):
        self.board = board
        self.state = state
        self.probabilities = probabilities
        self.rng = Random(seed)

    def execute(self, action):
        if action.startswith(("(push ", "(deliver ")):
            box = int(action.split()[-1][1:-1])
            if self.rng.random() < self.probabilities[box]:
                return self.state
        self.state = step(self.board, self.state, action, "b")
        return self.state


def execute(board, state, output, budget, seed=0, stochastic=False, actuator=None):
    """Use a fresh validated LAMA-first plan after every nonterminal mismatch."""
    if budget < 0:
        raise ValueError("Negative execution budget")
    folder = Path(output)
    folder.mkdir(parents=True, exist_ok=True)
    rng = Random(seed)
    probabilities = [rng.choice([0.1, 0.3]) if stochastic else 0 for _ in state.boxes]
    if actuator is None:
        actuator = Simulator(board, state, probabilities, seed+100000).execute
    events, plans = [], []
    moves = turns = pushes = failures = 0
    actions = []
    index = 0
    initial = state
    while not board.solved(state):
        if len(events) >= budget:
            reason = "budget"
            break
        if index == len(actions):
            work = folder / f"call-{len(plans):03}"
            save(work, board, state, {})
            result = solve(work, "b", "sat")
            plans.append(result)
            if result["status"] != "solved":
                reason = result["status"]
                break
            actions = actions_from(work / "b-sat.plan")
            index = 0
        action = actions[index]
        expected = step(board, state, action, "b")
        actual = actuator(action)
        push = action.startswith(("(push ", "(deliver "))
        pushes += int(push)
        failures += int(push and actual == state)
        moves += int(actual.robot != state.robot)
        turns += int(actual.facing != state.facing)
        events.append(dict(action=action, expected=asdict(expected), actual=asdict(actual),
                           call=len(plans)-1, mismatch=expected != actual))
        index = index + 1 if actual == expected else len(actions)
        state = actual
    else:
        reason = "goal"

    length = plans[0]["cost"] if plans else None
    metrics = dict(success=reason == "goal", reason=reason, initial_length=length,
                   attempts=len(events), movements=moves, turns=turns, push_attempts=pushes,
                   failed_pushes=failures, replans=max(0, len(plans)-1),
                   planning_s=sum(p["runtime_s"] for p in plans), budget=budget,
                   overhead=len(events)-length if reason == "goal" and length is not None else None)
    trace = dict(initial=asdict(initial), board=asdict(board), seed=seed, stochastic=stochastic,
                 probabilities=probabilities, events=events, plans=plans, metrics=metrics)
    (folder / "trace.json").write_text(json.dumps(trace, indent=2))
    return metrics
