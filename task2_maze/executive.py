"""Symbolic environment and plan execution with outcome monitoring."""

from dataclasses import dataclass
from random import Random
from typing import Callable

from .maze import Cell, Grid, FREE, UNKNOWN, WALL, move, neighbors
from .search import Plan, search


class SymbolicEnvironment:
    def __init__(self, grid: Grid, start: Cell, failure_probability=0.0, seed=0):
        if not 0 <= failure_probability <= 1:
            raise ValueError("Failure probability must be between zero and one")
        self._grid = grid
        self.position = start
        self.failure_probability = failure_probability
        self._rng = Random(seed)

    def sense(self) -> dict[Cell, int]:
        return {(r, c): self._grid[r][c]
                for _, (r, c) in neighbors(self.position, len(self._grid), len(self._grid[0]))}

    def execute(self, action: str) -> Cell:
        r, c = move(self.position, action)
        if (0 <= r < len(self._grid) and 0 <= c < len(self._grid[r])
                and self._grid[r][c] != WALL and self._rng.random() >= self.failure_probability):
            self.position = r, c
        return self.position


@dataclass
class Execution:
    success: bool
    reason: str
    initial_plan: Plan
    attempts: int
    movements: int
    replans: int
    actions: list[str]
    trajectory: list[Cell]
    knowledge: Grid | None


def action_budget(height: int, width: int) -> int:
    return 4 * height * width


def run(grid: Grid, start: Cell, goal: Cell, execute: Callable[[str], Cell],
        budget: int, sense: Callable[[], dict[Cell, int]] | None = None) -> Execution:
    """The execution callback returns the observed position after one attempt."""
    if budget < 0:
        raise ValueError("Negative action budget")
    def observe(cell):
        if sense is None:
            return set()
        grid[cell[0]][cell[1]] = FREE
        new_walls = set()
        for (r, c), value in sense().items():
            if grid[r][c] == UNKNOWN and value == WALL:
                new_walls.add((r, c))
            grid[r][c] = value
        return new_walls

    position = start
    observe(position)
    plan = initial = search(grid, position, goal)
    trajectory = [position]
    actions = []
    movements = replans = index = 0
    while position != goal:
        if plan.status != "solved":
            reason = "no_plan"
            break
        if len(actions) >= budget:
            reason = "budget"
            break
        action = plan.actions[index]
        expected = plan.states[index + 1]
        observed = execute(action)
        actions.append(action)
        trajectory.append(observed)
        movements += int(observed != position)
        position = observed
        index += 1
        walls = observe(position)
        blocked = walls and not walls.isdisjoint(plan.states[index + 1:])
        if (position != expected or blocked) and position != goal and len(actions) < budget:
            plan = search(grid, position, goal)
            replans += 1
            index = 0
    else:
        reason = "goal"
    return Execution(position == goal, reason, initial, len(actions), movements,
                     replans, actions, trajectory, grid if sense else None)


def navigate_unknown(height: int, width: int, start: Cell, goal: Cell,
                     execute: Callable[[str], Cell], sense: Callable[[], dict[Cell, int]],
                     budget: int) -> Execution:
    """Only the environment callbacks have access to the true grid."""
    knowledge = [[UNKNOWN] * width for _ in range(height)]
    return run(knowledge, start, goal, execute, budget, sense)
