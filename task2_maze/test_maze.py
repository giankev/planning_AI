import pytest

from .maze import gen_maze


@pytest.mark.parametrize("size", [(5, 5), (8, 8), (9, 9), (12, 16), (25, 25),
                                  (50, 50), (100, 100)])
@pytest.mark.parametrize("seed", [0, 17, 91])
def test_maze(size, seed):
    h, w = size
    grid, start, goal = gen_maze(h, w, seed)
    assert (grid, start, goal) == gen_maze(h, w, seed)
    assert len(grid) == h and all(len(row) == w for row in grid)
    assert {v for row in grid for v in row} == {0, 1}
    free = {(r, c) for r in range(h) for c in range(w) if grid[r][c] == 0}
    assert start in free and goal in free and start != goal
    assert all(0 < r < h-1 and 0 < c < w-1 for r, c in free)

    def adjacent(r, c):
        return {(r+1, c), (r-1, c), (r, c+1), (r, c-1)} & free

    # Both exits reach the goal independently without revisiting start.
    assert len(adjacent(*start)) == 2
    reached = {goal}
    todo = [goal]
    while todo:
        for cell in adjacent(*todo.pop()) - reached - {start}:
            reached.add(cell)
            todo.append(cell)
    assert reached == free - {start}
    assert sum(len(adjacent(*p)) for p in free) >= 2 * len(free)


def test_seed_and_dimensions():
    assert gen_maze(25, 25, 1) != gen_maze(25, 25, 2)
    with pytest.raises(ValueError):
        gen_maze(4, 8, 1)
