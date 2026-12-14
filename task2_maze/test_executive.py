import pytest

from .executive import SymbolicEnvironment, run


def test_unexpected_cell():
    grid = [[0, 0, 0], [0, 0, 0]]
    env = SymbolicEnvironment(grid, (0, 0))

    first = True

    def divert(action):
        nonlocal first
        if first:
            first = False
            return env.execute("s")
        return env.execute(action)

    result = run(grid, (0, 0), (0, 2), divert, 4)
    assert result.initial_plan.cost == 2 and result.replans == 1
    assert result.trajectory == [(0, 0), (1, 0), (0, 0), (0, 1), (0, 2)]
    assert result.success and result.movements == result.attempts == 4


def test_stay_and_budget():
    env = SymbolicEnvironment([[0, 0]], (0, 0), 1)
    result = run([[0, 0]], (0, 0), (0, 1), env.execute, 3)
    assert result.reason == "budget" and not result.success
    assert result.movements == 0 and result.attempts == 3 and result.replans == 2
    assert result.trajectory == [(0, 0)] * 4


def test_no_action():
    grid = [[0, 1, 0]]
    execute = SymbolicEnvironment(grid, (0, 0)).execute
    assert run(grid, (0, 0), (0, 2), execute, 10).reason == "no_plan"
    assert run(grid, (0, 0), (0, 0), execute, 0).reason == "goal"
    with pytest.raises(ValueError):
        SymbolicEnvironment(grid, (0, 0), 1.1)


def test_repeatable_execution():
    grid = [[0] * 16]
    for p in (0, 0.3):
        def simulate():
            env = SymbolicEnvironment(grid, (0, 0), p, 3)
            return run(grid, (0, 0), (0, 15), env.execute, 64)

        result = simulate()
        assert result.trajectory == simulate().trajectory
        assert result.success and result.movements == result.initial_plan.cost == 15
        assert result.attempts - result.movements == result.replans
        assert (result.replans > 0) == (p > 0)


def test_local_knowledge_and_replanning(monkeypatch):
    from . import executive

    grid = [[0, 0, 1, 0], [0, 0, 0, 0], [0, 0, 1, 1]]
    env = SymbolicEnvironment(grid, (0, 0))
    real_search = executive.search
    calls = []

    def spy(knowledge, start, goal):
        assert knowledge is not grid
        calls.append((start, [row[:] for row in knowledge]))
        return real_search(knowledge, start, goal)

    monkeypatch.setattr(executive, "search", spy)
    result = executive.navigate_unknown(3, 4, (0, 0), (0, 3), env.execute, env.sense, 48)
    assert calls[0] == ((0, 0), [[0, 0, -1, -1], [0, -1, -1, -1], [-1]*4])
    assert (0, 2) in result.initial_plan.states
    assert calls[1][0] == (0, 1) and calls[1][1][0][2] == 1
    assert len(calls) == 2 and result.replans == 1
    assert result.success and result.movements == result.attempts == 5
    assert (0, 2) not in result.trajectory
    for i, row in enumerate(grid):
        for j, value in enumerate(row):
            visible = any(abs(i-r) + abs(j-c) <= 1 for r, c in result.trajectory)
            assert result.knowledge[i][j] == (value if visible else -1)


def test_unknown_dead_end():
    from .executive import navigate_unknown

    env = SymbolicEnvironment([[0, 0, 1, 0]], (0, 0))
    result = navigate_unknown(1, 4, (0, 0), (0, 3), env.execute, env.sense, 16)
    assert not result.success and result.reason == "no_plan"
    assert result.attempts == result.replans == 1
