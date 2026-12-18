# Artificial Intelligence homework

Sokoban and maze navigation for the MSc in Artificial Intelligence and Robotics at Sapienza University of Rome. Both use instructor-approved symbolic execution. The academic report is separate.

## Run on Ubuntu

From the repository root, activate the existing environment. For a fresh checkout first run `python3 -m venv .venv`. The measured run used Python 3.10.12.

```bash
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
```

## Task 2 · Maze navigation

Generate individual examples with JSON plans and figures. Omit `--json` to print the result. Offline algorithms are `ucs`, `greedy` and `astar`. Execution uses A*. Use `--budget` to override the attempt limit and `--execution-seed` to override the online random stream.

```bash
python -m task2_maze.main offline --height 25 --width 25 --seed 1 --algorithm astar --json /tmp/plan.json --figure /tmp/plan.png
python -m task2_maze.main online --height 12 --width 16 --seed 1 --failure 0.3 --json /tmp/known.json --figure /tmp/known.png
python -m task2_maze.main unknown --height 12 --width 16 --seed 1 --json /tmp/unknown.json --figure /tmp/unknown.png
```

Offline JSON contains a plan with actions, states, cost, expansions, runtime in seconds and status. Execution JSON includes the initial plan, attempted actions, observed trajectory (including repeated positions), movements, replans and termination reason. The unknown example also records the final knowledge map and the comparison with full knowledge. Its initial plan may cross walls that have yet to be sensed.

## Reproduce the three experiments

```bash
python -m task2_maze.experiments --smoke --output /tmp/task2-check
python -m task2_maze.experiments
```

Smoke mode uses two instances per size under a separate `smoke/` directory. The full command replaces generated outputs in [results/task2](results/task2). To keep the measured run intact add `--output /tmp/task2-replay`. Timings vary with machine load. The [environment record](results/task2/data/environment.json) gives the measured versions, hardware, limits and exact seeds. For matching package versions on Python 3.10 use `python -m pip install numpy==2.2.6 pandas==2.3.3 matplotlib==3.10.9 pytest==9.2.0`.

| Experiment | Configurations | Measurements | Plot |
|---|---|---|---|
| Offline | 9×9, 25×25, 50×50, 100×100 × three algorithms | [Raw](results/task2/data/search_raw.csv) · [Means](results/task2/data/search_summary.csv) | [Search](results/task2/figures/search.png) |
| Known | 8×8, 12×16 × stall probabilities 0, 0.1, 0.3 | [Raw](results/task2/data/online_raw.csv) · [Means](results/task2/data/online_summary.csv) | [Execution](results/task2/figures/online.png) |
| Unknown | 8×8, 12×16 paired with full knowledge | [Raw](results/task2/data/unknown_raw.csv) · [Means](results/task2/data/unknown_summary.csv) | [Distances](results/task2/figures/unknown.png) |

[Example trajectories](results/task2/figures/trajectories.png) show the route footprint. Repeated traversals overlap. [Execution records](results/task2/data/executions.json) preserve every attempt in order. See [the progress log](TASK2_PROGRESS.md) for findings and checks.

## Model and implementation

**Generator.** Coordinates are zero-based (row, column). Dimensions include a wall border and must both be at least five. Start is (1, 1) and goal is (height − 2, width − 2). In `maze.py`, rooms are two cells apart, with one randomly selected gap widened to three on each even axis. Iterative randomized DFS carves a spanning tree on this rectangular room graph. Removing the start corner leaves the room graph connected, so the first DFS child visits all other rooms and the root has only one tree edge. Opening the other root edge creates a cycle and a second simple start–goal route through the remaining tree. Open a further 18% of the remaining unused edges, rounded to the nearest integer. Sorting candidates before random sampling makes the seed reproducible. Tests independently flood-fill after removing the start.

**State space.** Following Chapters 3 and 4, states are free cells (0), walls (1) are excluded, the initial state is start and the goal test is equality with goal. A legal action n, s, e or w moves one cell in that direction to a free neighbor at unit cost. Thus g is the move count. In `search.py`, UCS orders by g, Greedy by h and A* by g + h. A heap insertion counter gives FIFO ties with successors generated in n, s, e, w order. Greedy retains the first discovery. UCS and A* replace frontier entries for cheaper paths and skip stale entries. The goal is tested when popped. Only states whose successors are examined count as expanded. Parent links recover the solution. A separate validator checks endpoints, cost, bounds, walls and action deltas on the supplied planning map.

**Optimality.** Let h(r,c) = |r − goal_row| + |c − goal_col|. Each move changes one coordinate by one, so at least h moves are required even without walls. Adding walls cannot shorten the path. This proves admissibility. For neighbors u,v the difference in h has magnitude one, giving h(u) ≤ 1 + h(v), and h(goal) = 0. Hence h is consistent and A* can close a state on its first valid pop. UCS is the zero-heuristic case. Both are optimal here. Greedy ignores accumulated cost and has no such guarantee.

**Execution.** In `executive.py` the planner and symbolic environment communicate through callbacks. In known mazes each attempted action independently stalls with probability p. After each attempt the Executive compares the observation with the predicted successor. A discrepancy triggers A* from the observed position if execution can continue. Stop on reaching the goal, an unavailable plan or exhaustion of 4 × height × width attempts. The budget permits retries and detours without depending on hidden walls. Replans count actual replacement searches, excluding the initial plan.

**Unknown maze.** Following Chapter 6, the agent interleaves sensing, planning and action. Its private map starts at −1 everywhere. It marks its position free and observes only in-bounds cardinal neighbors at the start and after each move. Unknown cells are optimistically traversable. A new wall anywhere on the remaining route forces replanning. Other discoveries leave the plan intact. Movement is deterministic. The evaluator computes the full-map A* cost separately after navigation.

## Measurement conventions

- Take the first 30 distinct grids per size in ascending seed order from zero. Compare algorithms on the same grid, rotating their order by instance index. Online runs share the same grids and use a separate execution seed of 10000 + maze seed, reused across probabilities for paired randomness.
- Linux experiment 1 uses a 5-second real-time interval timer per search call including validation and a 512 MiB soft virtual address space cap for the entire search process via RLIMIT_AS. These bounds allow ample headroom for 10,000 cells while limiting runaway searches. Data and plotting libraries load after restoring the limits. Timeouts and memory errors have dedicated statuses.
- Each algorithm runs once per maze. Wall time uses perf_counter from frontier initialization through reconstruction, excluding validation, generation, plotting and file I/O. Offline CSV times are milliseconds. Small timing differences can reflect scheduling noise.
- Success rates and failure counts cover all trials. Metric means use successes only. Online overhead is attempts minus initial plan length. Unknown distance counts movements and the mean ratio averages individual distance/optimal values. Failed trials retain their reason and have no overhead or ratio.
- The corner endpoints, DFS layout distribution and stall-only model limit generalization. These tests describe symbolic navigation. They make no claims about physical control.

The course homework (pp. 4–5, 10–11, 19–20) and Chapters 3, 4 and 6 are in `references/`. GenAI contributions for later acknowledgement are recorded in the progress log.

## Supplementary A* tie-breaking experiment

Run `.venv/bin/python -m task2_maze.tie_breaking` from the repository root with the archived offline CSV in place. This writes only to [tie_breaking](results/task2/tie_breaking/). The three main experiments retain FIFO.

The default `tie_break="fifo"` uses (f, 0, insertion order). For A*, `tie_break="higher_g"` uses (f, −g, insertion order), preferring smaller remaining Manhattan distance at equal f. Both pop minimum f first. Consistency makes f nondecreasing along paths, so a cheaper solution would still have a frontier prefix with f below the popped goal's cost. Neither tie rule can skip that prefix. Higher-g can reach the goal earlier among equal-f states while preserving optimality.

Each size uses the same 30 distinct offline grids. The first strategy alternates by maze. Both use the offline timer and resource limits without tracing. All 240 searches solved and matched archived UCS costs.

| Maze | Mean cost | Mean expanded FIFO / Higher-g | Mean ms FIFO / Higher-g | Mean paired reduction | Fewer / equal / more |
|---|---:|---:|---:|---:|---:|
| 9×9 | 12.27 | 25.80 / 17.03 | 0.146 / 0.106 | 32.28% | 23 / 7 / 0 |
| 25×25 | 48.80 | 172.13 / 135.50 | 0.657 / 0.561 | 22.74% | 29 / 1 / 0 |
| 50×50 | 106.47 | 662.80 / 551.70 | 3.035 / 2.604 | 18.74% | 30 / 0 / 0 |
| 100×100 | 217.13 | 2905.10 / 2484.20 | 12.777 / 11.901 | 17.22% | 30 / 0 / 0 |

[Raw CSV](results/task2/tie_breaking/raw.csv) repeats the pair's 100 × (FIFO − Higher-g) / FIFO expansion reduction on both rows. [Summary CSV](results/task2/tie_breaking/summary.csv) reports sample SDs and counts each pair once per size for the shared comparison columns. Higher-g was slower on 28 of 120 pairs despite lower mean times. One timing per strategy per maze is sensitive to system load. Results are specific to this sample and generator.

[Expansion means and SDs](results/task2/tie_breaking/expansions.png) · [Paired reductions](results/task2/tie_breaking/reductions.png) · [Preselected 25×25 seed 0, traced separately](results/task2/tie_breaking/example.png)

## Task 1 · Sokoban

Use Ubuntu with Python 3.10, the standard Linux `prlimit` command (util-linux) and the environment above. The planning dependencies in requirements.txt are Unified Planning 1.3.0 and up-fast-downward 1.0.0. The installed distribution includes Fast Downward 26.6 (7ea275526). The [environment record](results/task1/environment.json) lists versions. From the repository root run

```bash
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q task1_sokoban task2_maze
python -m task1_sokoban.main generate /tmp/sk-demo --scenario 2 --boxes 2 --seed 0
python -m task1_sokoban.main solve /tmp/sk-demo --model a --engine opt
python -m task1_sokoban.main solve /tmp/sk-demo --model b --engine sat
python -m task1_sokoban.main validate /tmp/sk-demo /tmp/sk-demo/b-sat.plan --model b
python -m task1_sokoban.main execute /tmp/sk-demo --stochastic --seed 5200
```

Generate defaults to 5×5. Use `--height 10 --width 10` for medium puzzles and `--extra 2` for two additional reverse pushes. Select scenario 1 for one persistent box, 2 for multiple boxes removed at one delivery cell, or 3 for interchangeable boxes on multiple targets. Both models support both engines. Every solve runs the UP sequential validator and symbolic replay. Plan files contain one grounded action per line. The execution command defaults to deterministic pushes and accepts `--budget` in attempts. Its execution folder contains trace.json and one directory per planner call.

To regenerate all three experiments and the reference checks, run the first command below. It replaces generated Task 1 measurements, including timings, so use a separate checkout to keep an archived run. The second command only regenerates figures from the saved data.

```bash
python -m task1_sokoban.main experiments
python -m task1_sokoban.main figures
```

### Modeling and evidence

[Model A](task1_sokoban/domains/domain_a.pddl) uses cardinal displacements. [Model B](task1_sokoban/domains/domain_b.pddl) requires facing the displacement direction and adds 90° turns. Both use typed STRIPS with implicit unit costs. Cells are numbered from zero in row-major order. Layout JSON stores the board, robot, orientation, indexed boxes and generation metadata. Each reverse step has a legal forward inverse, including restoring a box next to an empty removal target. Witnesses are replayed independently and excluded from PDDL. See [the verification record](TASK1_PROGRESS.md) for the construction proof, invariants, limits and GenAI contributions.

The UP wrapper lacks the required overall resource and expansion interface. The runner invokes its bundled driver on the original PDDL with `--search 'astar(lmcut())'` for optimal progression and `--alias lama-first` for satisficing progression. Every call has a 10 s wall watchdog plus the driver's overall 10 s CPU budget and 1 GiB per-process address-space limit. Fast Downward may round the remaining phase CPU time down. Timing includes translation and search and excludes independent validation. Three concurrent workers handle separate instances. Machine load affects wall time and potentially coverage.

- **Reference.** [The page 14 plans](results/task1/reference/) cost 11 and 20. Both also match an independent exhaustive test.
- **Planning.** [100 layouts](results/task1/instances.csv) and [individual PDDL, plans and logs](results/task1/instances/) cover both sizes and five scenario/count groups. [Raw](results/task1/planning.csv) and [grouped](results/task1/planning_summary.csv) data preserve 399 solves and one B-opt timeout. Means and sample SDs use layouts solved by all four configurations. Moves denote walks, pushes include deliveries. [Coverage](results/task1/figures/coverage.png) · [Effort](results/task1/figures/effort.png) · [Cost](results/task1/figures/cost.png)
- **Conversion.** [Raw](results/task1/conversion.csv) and [grouped](results/task1/conversion_summary.csv) data show 61 of 99 conversions stayed optimal. Removing turns projects any B solution to A. Inserting the fewest turns for a fixed A sequence gives a feasible B solution. Consequently the A optimum ≤ B optimum ≤ converted cost. The selected [counterexample](results/task1/instances/g10-s3-b3-02/) took 46 converted actions versus 38 directly. Other optimal A plans may have different turn counts. Relative gap divides excess actions by the B optimum. [Comparison](results/task1/figures/conversion.png)
- **Execution.** [Raw](results/task1/execution.csv) and [grouped](results/task1/execution_summary.csv) results cover 30 matched layouts under each condition. [All traces](results/task1/execution/) retain complete states. Hidden light/heavy box risks are 0.1/0.3 per push. A stall changes nothing and triggers a new validated B plan from observation when budget remains. Both modes solved 30/30 under a four-times-area attempt limit. The 33 stochastic failures led to 33 replans. These findings concern recoverable stalls only. [Execution measures](results/task1/figures/execution.png) · [Delivery sequence](results/task1/figures/states.png)
