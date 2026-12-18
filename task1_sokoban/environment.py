"""Forward symbolic dynamics. Cells are row-major integers, boxes indexed by ID."""

from dataclasses import dataclass, replace

DIRS = "nesw"


@dataclass(frozen=True)
class State:
    robot: int
    facing: str
    boxes: tuple[int | None, ...]  # None means permanently delivered.


@dataclass(frozen=True)
class Board:
    height: int
    width: int
    scenario: int
    walls: tuple[int, ...]
    targets: tuple[int, ...]

    def cells(self):
        return [x for x in range(self.height*self.width) if x not in self.walls]

    def neighbor(self, x, direction):
        r, c = divmod(x, self.width)
        dr, dc = {"n": (-1, 0), "e": (0, 1), "s": (1, 0), "w": (0, -1)}[direction]
        r, c = r + dr, c + dc
        y = r*self.width + c
        if 0 <= r < self.height and 0 <= c < self.width and y not in self.walls:
            return y
        return None

    def solved(self, state):
        if self.scenario == 2:
            return all(x is None for x in state.boxes)
        return set(self.targets) == set(state.boxes)


def turn(direction, offset):
    return DIRS[(DIRS.index(direction) + offset) % 4]


def advance(board, state, direction):
    """Derive a grounded displacement and its successor from geometry alone."""
    x = state.robot
    y = board.neighbor(x, direction)
    if y is None:
        raise ValueError("Blocked move")
    if y not in state.boxes:
        return f"(walk c{x} c{y} {direction})", replace(state, robot=y)
    z = board.neighbor(y, direction)
    if z is None or z in state.boxes:
        raise ValueError("Blocked push")
    boxes = list(state.boxes)
    i = boxes.index(y)
    remove = board.scenario == 2 and z in board.targets
    boxes[i] = None if remove else z
    verb = "deliver" if remove else "push"
    return f"({verb} c{x} c{y} c{z} {direction} b{i})", State(y, state.facing, tuple(boxes))


def step(board, state, action, model):
    tokens = action.strip("()").split()
    if tokens[0] in ("left", "right"):
        new = turn(state.facing, 1 if tokens[0] == "right" else -1)
        if model != "b" or tokens[1:] != [state.facing, new]:
            raise ValueError("Illegal rotation")
        return replace(state, facing=new)
    direction = tokens[3] if tokens[0] == "walk" else tokens[4]
    if model == "b" and direction != state.facing:
        raise ValueError("Wrong orientation")
    expected, successor = advance(board, state, direction)
    if action != expected:
        raise ValueError("Action inconsistent with occupancy")
    return successor


def replay(board, state, actions, model):
    for action in actions:
        state = step(board, state, action, model)
    if not board.solved(state):
        raise ValueError("Goal unsatisfied")
    return state
