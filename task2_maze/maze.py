"""Rectangular mazes with a solid boundary. Coordinates are (row, column)."""

from random import Random

Cell = tuple[int, int]
Grid = list[list[int]]
UNKNOWN, FREE, WALL = -1, 0, 1
MOVES = {"n": (-1, 0), "s": (1, 0), "e": (0, 1), "w": (0, -1)}


def move(cell: Cell, action: str) -> Cell:
    dr, dc = MOVES[action]
    return cell[0] + dr, cell[1] + dc


def neighbors(cell: Cell, height: int, width: int):
    for action in MOVES:
        r, c = move(cell, action)
        if 0 <= r < height and 0 <= c < width:
            yield action, (r, c)


def gen_maze(height: int, width: int, seed: int) -> tuple[Grid, Cell, Cell]:
    """Carve a DFS tree, then open a second start exit and extra corridors."""
    if min(height, width) < 5:
        raise ValueError("Both dimensions must be at least 5")
    rng = Random(seed)
    grid = [[WALL] * width for _ in range(height)]

    def axis(size):
        # Even dimensions have one extra interior cell. Vary its location.
        coordinates = list(range(1, size - 1, 2))
        if size % 2 == 0:
            split = rng.randrange(1, len(coordinates))
            for i in range(split, len(coordinates)):
                coordinates[i] += 1
        return coordinates

    rows, cols = axis(height), axis(width)
    root = (0, 0)

    def carve(a, b):
        r, c = rows[a[0]], cols[a[1]]
        s, t = rows[b[0]], cols[b[1]]
        for i in range(min(r, s), max(r, s) + 1):
            for j in range(min(c, t), max(c, t) + 1):
                grid[i][j] = FREE

    stack = [root]
    seen = {root}
    unused = set()
    for i in range(len(rows)):
        for j in range(len(cols)):
            for _, other in neighbors((i, j), len(rows), len(cols)):
                if (i, j) < other:
                    unused.add(((i, j), other))

    while stack:
        room = stack[-1]
        choices = [b for _, b in neighbors(room, len(rows), len(cols)) if b not in seen]
        if not choices:
            stack.pop()
            continue
        child = rng.choice(choices)
        carve(room, child)
        unused.remove((min(room, child), max(room, child)))
        seen.add(child)
        stack.append(child)

    # The rectangular room graph stays connected without the corner, so
    # DFS finishes all other rooms before returning to the root.
    second_exit = next(edge for edge in unused if edge[0] == root)
    carve(*second_exit)
    unused.remove(second_exit)
    for edge in rng.sample(sorted(unused), round(0.18 * len(unused))):
        carve(*edge)
    return grid, (1, 1), (height - 2, width - 2)
