from collections import deque

import pytest

from .maze import gen_maze, neighbors
from .search import ALGORITHMS, Plan, manhattan, search, validate_plan


def bfs_distance(grid, start, goal):
    """Independent unit-cost oracle used only in tests."""
    queue = deque([(start, 0)])
    seen = {start}
    while queue:
        (r, c), d = queue.popleft()
        if (r, c) == goal:
            return d
        for i, j in [(r+1, c), (r-1, c), (r, c+1), (r, c-1)]:
            if (0 <= i < len(grid) and 0 <= j < len(grid[i])
                    and grid[i][j] == 0 and (i, j) not in seen):
                seen.add((i, j))
                queue.append(((i, j), d+1))
    return None


def test_homework_page_19():
    rows = ["111111111", "100000001", "101011101", "100010001",
            "101010111", "100010001", "101010101", "100000001", "111111111"]
    grid = [list(map(int, row)) for row in rows]
    for algorithm in ("ucs", "astar"):
        assert search(grid, (1, 1), (7, 7), algorithm).cost == 12


@pytest.mark.parametrize("seed", range(20))
def test_search(seed):
    grid, start, goal = gen_maze(25, 25, seed)
    optimal = bfs_distance(grid, start, goal)
    for algorithm in ALGORITHMS:
        plan = search(grid, start, goal, algorithm)
        assert plan.status == "solved"
        assert plan.cost >= optimal
        if algorithm != "greedy":
            assert plan.cost == optimal
        assert all(grid[r][c] == 0 for r, c in plan.states)
    assert manhattan(goal, goal) == 0
    for r, row in enumerate(grid):
        for c, value in enumerate(row):
            if value == 0:
                for _, (i, j) in neighbors((r, c), 25, 25):
                    if grid[i][j] == 0:
                        assert manhattan((r, c), goal) <= 1 + manhattan((i, j), goal)


@pytest.mark.parametrize("algorithm", ALGORITHMS)
def test_special_cases(algorithm):
    start = (0, 0)
    zero = search([[0]], start, start, algorithm)
    assert zero.cost == zero.expanded == 0 and zero.states == [start]
    failure = search([[0, 1, 0]], start, (0, 2), algorithm)
    assert failure.status == "unreachable" and failure.cost is None
    assert failure.expanded == 1 and not failure.states and not failure.actions
    assert search([[0, 0], [0, 0]], start, (1, 1), algorithm).actions == ["s", "e"]


def test_validator():
    plan = Plan("solved", ["e", "e"], [(0, 0), (0, 1), (0, 2)], 2, 2, 0)
    with pytest.raises(ValueError):
        validate_plan([[0, 1, 0]], (0, 0), (0, 2), plan)
    plan.actions[1] = "w"
    with pytest.raises(ValueError):
        validate_plan([[0, 0, 0]], (0, 0), (0, 2), plan)


def test_all_small_obstacle_patterns():
    """Check all wall patterns between opposite corners of a 3 by 4 grid."""
    for mask in range(1 << 10):
        cells = [0] + [(mask >> i) & 1 for i in range(10)] + [0]
        grid = [cells[i:i+4] for i in range(0, 12, 4)]
        optimal = bfs_distance(grid, (0, 0), (2, 3))
        for algorithm in ALGORITHMS:
            result = search(grid, (0, 0), (2, 3), algorithm)
            if optimal is None:
                assert result.status == "unreachable"
            elif algorithm == "greedy":
                assert result.cost >= optimal
            else:
                assert result.cost == optimal


def test_open_grid_ties():
    maze = ([[0]*4 for _ in range(3)], (0, 0), (2, 3))
    default, fifo, higher = [], [], []
    search(*maze, trace=default)
    a = search(*maze, tie_break="fifo", trace=fifo)
    b = search(*maze, tie_break="higher_g", trace=higher)
    assert default == fifo
    assert fifo[:3] == [(0, 0), (1, 0), (0, 1)]
    assert higher == [(0, 0), (1, 0), (2, 0), (2, 1), (2, 2)]
    assert a.expanded == len(fifo) == 11
    assert b.expanded == len(higher) == a.cost == b.cost == 5


def test_primary_f_before_higher_g():
    # After (2, 1), moving south to (3, 1) gives g=4, f=8.
    # The east branch (0, 1) with g=1, f=6 must still be next.
    grid = [[0]*5 for _ in range(4)]
    grid[1][1] = 1
    grid[2][2] = 1
    trace = []
    search(grid, (0, 0), (2, 4), tie_break="higher_g", trace=trace)
    assert trace[:4] == [(0, 0), (1, 0), (2, 0), (2, 1)]
    assert trace[4] == (0, 1)


@pytest.mark.parametrize("size", [9, 25, 50, 100])
@pytest.mark.parametrize("strategy", ["fifo", "higher_g"])
def test_tie_optimal_and_repeatable(size, strategy):
    maze = gen_maze(size, size, 7)
    first, second = [], []
    a = search(*maze, tie_break=strategy, trace=first)
    b = search(*maze, tie_break=strategy, trace=second)
    assert a.cost == b.cost == bfs_distance(*maze)
    assert first == second and a.states == b.states and a.actions == b.actions
    assert a.expanded == len(set(first)) == len(first)


@pytest.mark.parametrize("algorithm", ["ucs", "greedy"])
def test_non_astar_unchanged(algorithm):
    maze = gen_maze(25, 25, 0)
    first, second = [], []
    search(*maze, algorithm, trace=first)
    search(*maze, algorithm, "higher_g", trace=second)
    assert first == second
