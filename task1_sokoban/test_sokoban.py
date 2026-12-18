from pathlib import Path

import pytest
from unified_planning.io import PDDLReader

from .environment import Board, State, replay, step
from .generator import generate, load, save
from .planner import solve, validate


@pytest.mark.parametrize("model", ["a", "b"])
def test_domains(model):
    path = Path(__file__).parent / "domains" / f"domain_{model}.pddl"
    domain = PDDLReader().parse_problem(str(path))
    actions = {"walk", "push", "deliver"}
    if model == "b":
        actions.update(["left", "right"])
    assert {a.name for a in domain.actions} == actions
    for name in ("walk", "push", "deliver"):
        assert ("facing" in str(domain.action(name).preconditions)) == (model == "b")


@pytest.mark.parametrize("size", [5, 10])
@pytest.mark.parametrize("scenario,count", [(1, 1), (2, 2), (2, 3), (3, 2), (3, 3)])
def test_generation(size, scenario, count, tmp_path):
    args = (size, size, scenario, count, 10)
    board, state, meta = generate(*args)
    assert generate(*args) == (board, state, meta)
    assert len(set(state.boxes)) == count and None not in state.boxes
    assert not set(state.boxes).intersection(board.targets)
    assert state.robot not in state.boxes
    assert not board.solved(state)
    replay(board, state, meta["witness"], "a")
    save(tmp_path, board, state, meta)
    assert load(tmp_path) == (board, state)


def test_push_rules():
    board = Board(5, 5, 3, (5,), (2, 4))
    state = State(1, "e", (2, 4))
    after = step(board, state, "(push c1 c2 c3 e b0)", "b")
    assert not board.solved(after)
    for action in ["(push c2 c3 c4 e b0)", "(walk c2 c7 s)"]:
        with pytest.raises(ValueError):
            step(board, after, action, "b")


@pytest.mark.parametrize("model,cost", [("a", 11), ("b", 20)])
def test_reference(model, cost, tmp_path):
    save(tmp_path, Board(5, 5, 3, (13, 24), (3, 18)), State(11, "e", (6, 16)), {})
    row = solve(tmp_path, model, "opt")
    assert row["status"] == "solved" and row["cost"] == cost
    assert row["expanded"] > 0
    with pytest.raises(ValueError):
        validate(tmp_path, model, ["(walk c11 c6 n)"])


def test_resource_limits(tmp_path, monkeypatch):
    from . import planner

    probe = tmp_path / "probe.py"
    probe.write_text("""import resource, time
print(resource.getrlimit(resource.RLIMIT_AS), flush=True)
try:
    bytearray(1024**3 + 1)
except MemoryError:
    print('allocation refused', flush=True)
time.sleep(5)
""")
    monkeypatch.setattr(planner, "DRIVER", probe)
    monkeypatch.setattr(planner, "SECONDS", 1)
    result = solve(tmp_path, "a", "opt")
    log = (tmp_path / "a-opt.log").read_text()
    assert "1073741824" in log and "allocation refused" in log
    assert result["status"] == "timeout" and result["runtime_s"] < 3
    assert planner.termination(22) == "memory_limit"
    assert planner.termination(11) == "unsolvable"


@pytest.mark.parametrize("scenario", [1, 2, 3])
def test_satisficing(tmp_path, scenario):
    save(tmp_path, *generate(5, 5, scenario, 1 if scenario == 1 else 2, 1))
    row = solve(tmp_path, "b", "sat")
    assert row["status"] == "solved"
    assert row["cost"] == row["moves"] + row["turns"] + row["pushes"]
    assert row["expanded"] is not None


def test_reference_bfs_oracle():
    """Exhaustive unit-cost cross-check using coordinate tuples, no PDDL or simulator."""
    from collections import deque

    moves = [(-1, 0), (0, 1), (1, 0), (0, -1)]
    free = {(r, c) for r in range(5) for c in range(5)} - {(2, 3), (4, 4)}
    for oriented, expected in [(False, 11), (True, 20)]:
        start = ((2, 1), 1, frozenset([(1, 1), (3, 1)]))
        queue = deque([(start, 0)])
        seen = {start}
        while queue:
            (robot, facing, boxes), cost = queue.popleft()
            if boxes == {(0, 3), (3, 3)}:
                assert cost == expected
                break
            children = []
            if oriented:
                children.extend((robot, (facing + delta) % 4, boxes) for delta in [-1, 1])
            for dr, dc in ([moves[facing]] if oriented else moves):
                y = robot[0] + dr, robot[1] + dc
                if y not in free:
                    continue
                new = boxes
                if y in boxes:
                    z = y[0] + dr, y[1] + dc
                    if z not in free or z in boxes:
                        continue
                    new = (boxes - {y}) | {z}
                children.append((y, facing, new))
            for child in children:
                if child not in seen:
                    seen.add(child)
                    queue.append((child, cost+1))
        else:
            pytest.fail("Reference unreachable")


@pytest.mark.parametrize("scenario", [1, 2, 3])
def test_witness_in_pddl(tmp_path, scenario):
    board, state, meta = generate(5, 6, scenario, 1 if scenario == 1 else 3, 7)
    save(tmp_path, board, state, meta)
    final = validate(tmp_path, "a", meta["witness"])
    if scenario == 2:
        assert final.boxes == (None, None, None)
    else:
        assert set(final.boxes) == set(board.targets)


def test_ordinary_goal_can_be_vacated(tmp_path):
    board = Board(5, 5, 1, (), (12,))
    save(tmp_path, board, State(11, "e", (12,)), {})
    # Pushing off the goal must delete occupancy. Walk around and restore it.
    actions = ["(push c11 c12 c13 e b0)", "(walk c12 c7 n)", "(walk c7 c8 e)",
               "(walk c8 c9 e)", "(walk c9 c14 s)", "(push c14 c13 c12 w b0)"]
    with pytest.raises(ValueError):
        validate(tmp_path, "a", actions[:1])
    validate(tmp_path, "a", actions)


def test_swapped_goals_and_open_border(tmp_path):
    board = Board(5, 5, 3, (), (2, 4))
    save(tmp_path, board, State(0, "e", (4, 1)), {})
    validate(tmp_path, "b", ["(push c0 c1 c2 e b1)"])
    assert board.neighbor(4, "e") is None


def test_conversion(tmp_path):
    from .planner import convert

    walk = "(walk c1 c0 w)"
    assert convert([walk], "e") == ["(right e s)", "(right s w)", walk]
    assert convert([walk], "n") == ["(left n w)", walk]
    board, state, meta = generate(5, 5, 2, 3, 0)
    save(tmp_path, board, state, meta)
    plan = convert(meta["witness"], state.facing)
    assert [a for a in plan if not a.startswith(("(left", "(right"))] == meta["witness"]
    validate(tmp_path, "b", plan)
