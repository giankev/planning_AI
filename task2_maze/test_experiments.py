"""Check resource enforcement in a clean process and paired trial accounting."""

import subprocess
import sys

from .experiments import online_trials


def test_limits():
    # Keep process-wide limits away from pytest and any loaded plugins.
    subprocess.run([sys.executable, "-c", """
import resource
import time
from task2_maze import experiments as exp

original = resource.getrlimit(resource.RLIMIT_AS)
with exp.search_limits() as cap:
    assert cap <= 512 * 1024**2
    assert resource.getrlimit(resource.RLIMIT_AS)[0] == cap
    exp.TIME_LIMIT = 0.02
    exp.search = lambda *args: time.sleep(1)
    assert exp.limited_search(None, None, None, "ucs").status == "timeout"
    exp.TIME_LIMIT = 5
    exp.search = lambda *args: bytearray(cap + 1)
    assert exp.limited_search(None, None, None, "ucs").status == "memory_limit"
assert resource.getrlimit(resource.RLIMIT_AS) == original
"""], check=True, timeout=10)


def test_paired_conditions():
    known, unknown, traces = online_trials(2)
    assert len(traces) == len(known) + len(unknown) == 16
    for trial in unknown:
        matched = [row for row in known if (row["size"], row["seed"])
                   == (trial["size"], trial["seed"])]
        assert [row["probability"] for row in matched] == [0, 0.1, 0.3]
        assert all(row["initial_length"] == trial["optimal"] for row in matched)
        assert matched[0]["attempts"] == trial["optimal"]
        assert trial["distance"] >= trial["optimal"]
        assert all(row["overhead"] == row["replans"] for row in matched)


def test_distinct_instances():
    from .experiments import instances

    grids = {tuple(map(tuple, maze[0])) for _, maze in instances(8, 8, 30)}
    assert len(grids) == 30


def test_cli_exports(tmp_path):
    import json

    for mode in ("offline", "online", "unknown"):
        target = tmp_path / f"{mode}.json"
        subprocess.run([sys.executable, "-m", "task2_maze.main", mode,
                        "--json", str(target), "--seed", "1"], check=True)
        record = json.loads(target.read_text())
        if mode == "offline":
            assert record["plan"]["status"] == "solved"
        else:
            assert record["execution"]["success"]
            if mode == "unknown":
                assert record["ratio"] >= 1
