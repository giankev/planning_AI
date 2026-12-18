"""Run the UP distribution's Fast Downward driver on original PDDL."""

from importlib.util import find_spec
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

from unified_planning.engines import ValidationResultStatus
from unified_planning.io import PDDLReader
from unified_planning.shortcuts import PlanValidator, get_environment

from .environment import replay
from .generator import load

get_environment().credits_stream = None
DOMAINS = Path(__file__).parent / "domains"
DRIVER = Path(find_spec("up_fast_downward").origin).parent / "downward/fast-downward.py"
SECONDS = 10
MEMORY = 1024**3


def actions_from(path):
    return [line.strip() for line in Path(path).read_text().splitlines()
            if line.strip() and not line.startswith(";")]


def validate(folder, model, actions):
    board, state = load(folder)
    reader = PDDLReader()
    problem = reader.parse_problem(str(DOMAINS / f"domain_{model}.pddl"),
                                   str(Path(folder) / f"{model}.pddl"))
    plan = reader.parse_plan_string(problem, "\n".join(actions))
    with PlanValidator(name="sequential_plan_validator") as validator:
        result = validator.validate(problem, plan)
    if result.status != ValidationResultStatus.VALID:
        raise ValueError(str(result))
    return replay(board, state, actions, model)


def termination(code):
    if code in (10, 11):
        return "unsolvable"
    if code in (21, 23, 24, -signal.SIGXCPU):
        return "timeout"
    if code in (20, 22):
        return "memory_limit"
    return "incomplete" if code in (12, 13) else "error"


def solve(folder, model, engine):
    folder = Path(folder)
    name = f"{model}-{engine}"
    domain = DOMAINS / f"domain_{model}.pddl"
    problem = (folder / f"{model}.pddl").resolve()
    cmd = ["prlimit", f"--as={MEMORY}", "--", sys.executable, str(DRIVER),
           "--overall-time-limit", f"{SECONDS}s", "--overall-memory-limit", "1G"]
    if engine == "sat":
        cmd += ["--alias", "lama-first"]
    cmd += [str(domain), str(problem)]
    if engine == "opt":
        cmd += ["--search", "astar(lmcut())"]

    output = folder / f"{name}.plan"
    output.unlink(missing_ok=True)
    with TemporaryDirectory() as work:
        start = perf_counter()
        proc = subprocess.Popen(cmd, cwd=work, start_new_session=True, text=True,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        try:
            log, _ = proc.communicate(timeout=SECONDS)
            reason = f"driver_exit_{proc.returncode}"
            status = termination(proc.returncode)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            log, _ = proc.communicate()
            reason, status = "wall_limit", "timeout"
        elapsed = perf_counter() - start
        plans = sorted(Path(work).glob("sas_plan*"))
        if plans:
            output.write_text(plans[-1].read_text())
    expanded = re.findall(r"Expanded (\d+) state", log)
    row = dict(config=name, status=status, reason=reason, runtime_s=elapsed,
               expanded=int(expanded[-1]) if expanded else None, cost=None,
               moves=None, pushes=None, turns=None, seconds_limit=SECONDS, bytes_limit=MEMORY)
    if plans:
        actions = actions_from(output)
        try:
            validate(folder, model, actions)
        except Exception as exc:
            row.update(status="invalid_plan", reason=str(exc))
        else:
            if proc.returncode == 0:
                row.update(status="solved", reason="validated", cost=len(actions),
                           moves=sum(a.startswith("(walk ") for a in actions),
                           pushes=sum(a.startswith(("(push ", "(deliver ")) for a in actions),
                           turns=sum(a.startswith(("(left ", "(right ")) for a in actions))
    (folder / f"{name}.log").write_text(log + "\n" + row["reason"] + "\n")
    return row


def convert(actions, facing):
    """Preserve each A displacement and insert shortest turns, clockwise for 180°."""
    from .environment import DIRS, turn

    result = []
    for action in actions:
        fields = action.strip("()").split()
        direction = fields[3] if fields[0] == "walk" else fields[4]
        delta = (DIRS.index(direction) - DIRS.index(facing)) % 4
        if delta == 3:
            result.append(f"(left {facing} {direction})")
            facing = direction
        else:
            for _ in range(delta):
                new = turn(facing, 1)
                result.append(f"(right {facing} {new})")
                facing = new
        result.append(action)
    return result
