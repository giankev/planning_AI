import json

from .environment import Board, State, step
from .executive import execute
from .generator import load
from .planner import actions_from

BOARD = Board(3, 5, 1, (), (7,))
START = State(5, "e", (6,))


def test_stall(tmp_path):
    outcomes = iter([START, State(6, "e", (7,))])
    result = execute(BOARD, START, tmp_path, 2, actuator=lambda _: next(outcomes))
    assert result["success"] and result["attempts"] == 2
    assert result["failed_pushes"] == result["replans"] == 1
    assert (tmp_path / "call-001/b-sat.log").exists()


def test_changed_state(tmp_path):
    observed = State(0, "s", (6,))

    def divert(action):
        nonlocal observed
        if divert.first:
            divert.first = False
        else:
            observed = step(BOARD, observed, action, "b")
        return observed

    divert.first = True
    result = execute(BOARD, START, tmp_path, 20, actuator=divert)
    assert result["success"] and result["replans"] == 1
    assert load(tmp_path / "call-001")[1] == State(0, "s", (6,))
    assert actions_from(tmp_path / "call-001/b-sat.plan")[0] == "(walk c0 c5 s)"


def test_partial_delivery(tmp_path):
    board = Board(3, 5, 2, (), (7,))
    initial = current = State(5, "e", (6, 8))
    stalled = False

    def stall_second(action):
        nonlocal current, stalled
        if action.startswith("(deliver") and None in current.boxes and not stalled:
            stalled = True
        else:
            current = step(board, current, action, "b")
        return current

    result = execute(board, initial, tmp_path, 50, actuator=stall_second)
    assert result["success"] and result["replans"] == 1
    assert load(tmp_path / "call-001")[1].boxes.count(None) == 1
    assert current.boxes == (None, None)


def test_unsolvable(tmp_path):
    result = execute(BOARD, START, tmp_path, 20, actuator=lambda _: State(5, "e", (0,)))
    assert not result["success"] and result["reason"] == "unsolvable"


def test_budget(tmp_path):
    result = execute(BOARD, START, tmp_path, 2, actuator=lambda _: START)
    assert result["reason"] == "budget" and result["replans"] == 1
    trace = json.loads((tmp_path / "trace.json").read_text())
    assert len(trace["events"]) == 2 and all(e["mismatch"] for e in trace["events"])
