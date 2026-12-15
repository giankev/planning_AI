"""Graph search following Chapters 3 and 4."""

from dataclasses import dataclass
from heapq import heappop, heappush
from itertools import count
from time import perf_counter

from .maze import Cell, Grid, WALL, neighbors

ALGORITHMS = ("ucs", "greedy", "astar")


@dataclass
class Plan:
    status: str
    actions: list[str]
    states: list[Cell]
    cost: int | None
    expanded: int | None
    runtime_s: float


def manhattan(a: Cell, b: Cell) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def validate_plan(grid: Grid, start: Cell, goal: Cell, plan: Plan):
    """Independently replay a solution on the exact planning map."""
    if (plan.status != "solved" or plan.cost != len(plan.actions)
            or len(plan.states) != len(plan.actions) + 1
            or plan.states[0] != start or plan.states[-1] != goal):
        raise ValueError("Invalid solution endpoints or cost")
    directions = {(-1, 0): "n", (1, 0): "s", (0, 1): "e", (0, -1): "w"}
    for i, (r, c) in enumerate(plan.states):
        if not (0 <= r < len(grid) and 0 <= c < len(grid[r])) or grid[r][c] == WALL:
            raise ValueError("Path leaves traversable cells")
        if i:
            pr, pc = plan.states[i - 1]
            delta = r - pr, c - pc
            if delta not in directions or directions[delta] != plan.actions[i - 1]:
                raise ValueError("Invalid transition")


def search(grid: Grid, start: Cell, goal: Cell, algorithm="astar", tie_break="fifo",
           *, trace: list[Cell] | None = None) -> Plan:
    """Only walls block motion, so unknown cells are optimistically free."""
    if algorithm not in ALGORITHMS:
        raise ValueError(f"Unknown algorithm {algorithm}")
    if tie_break not in ("fifo", "higher_g"):
        raise ValueError(f"Unknown tie break {tie_break}")
    higher_g = algorithm == "astar" and tie_break == "higher_g"
    height, width = len(grid), len(grid[0])
    for r, c in (start, goal):
        if not (0 <= r < height and 0 <= c < width) or grid[r][c] == WALL:
            raise ValueError("Invalid endpoint")

    def priority(cell, g):
        if algorithm == "ucs":
            return g
        h = manhattan(cell, goal)
        return h if algorithm == "greedy" else g + h

    begin = perf_counter()
    order = count()
    frontier = [(priority(start, 0), 0, next(order), 0, start)]
    best = {start: 0}
    explored = set()
    parent = {}
    while frontier:
        _, _, _, g, cell = heappop(frontier)
        if g != best[cell] or cell in explored:
            continue
        if cell == goal:
            actions, states = [], [cell]
            while cell != start:
                cell, action = parent[cell]
                actions.append(action)
                states.append(cell)
            actions.reverse()
            states.reverse()
            plan = Plan("solved", actions, states, g, len(explored), perf_counter() - begin)
            validate_plan(grid, start, goal, plan)
            return plan

        explored.add(cell)
        if trace is not None:
            trace.append(cell)
        for action, child in neighbors(cell, height, width):
            r, c = child
            if grid[r][c] == WALL or child in explored:
                continue
            if child in best and (algorithm == "greedy" or best[child] <= g + 1):
                continue
            best[child] = g + 1
            parent[child] = cell, action
            secondary = -(g + 1) if higher_g else 0
            heappush(frontier, (priority(child, g + 1), secondary, next(order), g + 1, child))

    return Plan("unreachable", [], [], None, len(explored), perf_counter() - begin)
