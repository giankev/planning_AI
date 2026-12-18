"""Reverse construction and paired PDDL problem export."""

from collections import deque
from dataclasses import asdict
import json
from pathlib import Path
from random import Random

from .environment import Board, State, DIRS, advance, replay, turn


def reachable(board, robot, boxes):
    """Shortest reverse walks without disturbing active boxes."""
    paths = {robot: ""}
    queue = deque([robot])
    while queue:
        x = queue.popleft()
        for d in DIRS:
            y = board.neighbor(x, d)
            if y is not None and y not in boxes and y not in paths:
                paths[y] = paths[x] + d
                queue.append(y)
    return paths


def generate(height, width, scenario, count, seed, extra=2):
    if (min(height, width) < 3 or scenario not in (1, 2, 3) or count < 1
            or (scenario == 1) != (count == 1) or extra < 0):
        raise ValueError("Invalid size, scenario, count or scramble depth")
    rng = Random(seed)
    cells = range(height*width)
    for attempt in range(1, 201):
        walls = tuple(sorted(rng.sample(cells, len(cells)//8)))
        free = sorted(set(cells) - set(walls))
        if count + 2 > len(free):
            raise ValueError("Too many boxes")
        targets = tuple(sorted(rng.sample(free, 1 if scenario == 2 else count)))
        board = Board(height, width, scenario, walls, targets)
        boxes = [None]*count if scenario == 2 else list(targets)
        robot = rng.choice([x for x in free if x not in boxes])
        reverse = ""
        for k in range(count + extra):
            paths = reachable(board, robot, boxes)
            options = []
            for i, box in enumerate(boxes):
                # First displace each solved box once, including inverse deliveries.
                if k < count and box is not None and box not in targets:
                    continue
                z = targets[0] if box is None else box
                for d in DIRS:
                    y = board.neighbor(z, d)
                    if y not in paths or y in targets:
                        continue
                    x = board.neighbor(y, d)
                    if x is not None and x not in boxes:
                        options.append((i, y, x, d))
            if not options:
                break
            i, y, robot, d = rng.choice(options)
            reverse += paths[y] + d
            boxes[i] = y
        else:
            paths = reachable(board, robot, boxes)
            robot = rng.choice(sorted(paths))
            reverse += paths[robot]
            initial = State(robot, rng.choice(DIRS), tuple(boxes))
            state = initial
            witness = []
            for d in reversed(reverse):
                action, state = advance(board, state, turn(d, 2))
                witness.append(action)
            replay(board, initial, witness, "a")
            # Even a long reverse walk can accidentally leave a one-push puzzle.
            trivial = False
            if count == 1:
                for d in DIRS:
                    y = board.neighbor(robot, d)
                    if y == initial.boxes[0] and board.neighbor(y, d) in targets:
                        trivial = True
            if trivial or board.solved(initial) or len(witness) < 3:
                continue
            return board, initial, dict(seed=seed, attempt=attempt, extra=extra, witness=witness)
    raise RuntimeError(f"No valid scramble after 200 attempts for seed {seed}")


def problem(board, state, model):
    cells = board.cells()
    boxes = range(len(state.boxes))
    objects = " ".join(f"c{x}" for x in cells) + " - cell\n "
    objects += " ".join(f"b{i}" for i in boxes) + " - box\n n e s w - direction"
    facts = [f"(robot c{state.robot})"]
    if model == "b":
        facts.append(f"(facing {state.facing})")
        facts.extend(f"(clockwise {d} {turn(d, 1)})" for d in DIRS)
    for x in cells:
        kind = "sink" if board.scenario == 2 and x in board.targets else "ordinary"
        facts.append(f"({kind} c{x})")
        if x != state.robot and x not in state.boxes:
            facts.append(f"(clear c{x})")
        for d in DIRS:
            y = board.neighbor(x, d)
            if y is not None:
                facts.append(f"(edge c{x} c{y} {d})")
    for i, x in enumerate(state.boxes):
        if x is None:
            facts.append(f"(delivered b{i})")
        else:
            facts.extend([f"(at b{i} c{x})", f"(occupied c{x})"])
    goals = ([f"(delivered b{i})" for i in boxes] if board.scenario == 2
             else [f"(occupied c{x})" for x in board.targets])
    return (f"(define (problem puzzle) (:domain sokoban-{model})\n (:objects {objects})\n"
            + " (:init\n  " + "\n  ".join(facts) + ")\n (:goal (and " + " ".join(goals) + ")))\n")


def save(folder, board, state, metadata):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    layout = dict(board=asdict(board), state=asdict(state), metadata=metadata)
    (folder / "layout.json").write_text(json.dumps(layout, indent=2))
    for model in "ab":
        (folder / f"{model}.pddl").write_text(problem(board, state, model))


def load(folder):
    data = json.loads((Path(folder) / "layout.json").read_text())
    b, s = data["board"], data["state"]
    return (Board(b["height"], b["width"], b["scenario"], tuple(b["walls"]), tuple(b["targets"])),
            State(s["robot"], s["facing"], tuple(s["boxes"])))
