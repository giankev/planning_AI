# Project context

You are working on an individual university homework for the Artificial Intelligence course of the Master's degree in Artificial Intelligence and Robotics at Sapienza University of Rome.

The project setup is already complete.

Environment:
- Ubuntu Linux
- VS Code
- Python 3.10.12
- Existing `.venv`
- NumPy, pandas, Matplotlib, pytest
- Existing Git repository
- Existing `AGENTS.md`

The homework contains two tasks, but your current responsibility is exclusively Task 2: Maze Navigation, Artificial Intelligence part.

Do not implement Task 1 (Sokoban), Machine Learning, reinforcement learning, or the final LaTeX report.

# Instructor Clarification

The course instructor, Prof. Sara Bernardini, has explicitly
confirmed via email that:

- Completing both homework tasks exclusively on the AI side
  is eligible for up to 3 additional AI exam points.
- Symbolic action execution and symbolic replanning are accepted.
- MuJoCo integration and low-level ML policies are not required
  for the AI-only homework.

Therefore, symbolic execution is the definitive implementation
approach for this project, not a temporary workaround.

Do not implement physical simulation, MuJoCo integration,
neural networks or ML policies.

# Reference materials

Read the existing `AGENTS.md`, `README.md`, and the homework and course PDFs available in `references/`.

The primary source of requirements is the homework specification, particularly pages 4, 5, 10, 11, 19 and 20.

Use the following course chapters as methodological references:

- Chapter 3: Classical Search, Basics and Blind Search.
- Chapter 4: Classical Search, Informed Search.
- Chapter 6: Beyond Classical Search.

Follow the notation, terminology and algorithmic methodology used in these slides.

Chapters 5 and 7 are not required for this task.

If any source cannot be read, record that limitation. Do not invent its contents.

# Working methodology

Create `TASK2_SPEC.md` with the consolidated requirements, implementation decisions and acceptance criteria.

Create `TASK2_PROGRESS.md` to track:
- Completed phases.
- Implementation decisions and their motivations.
- Tests executed and their actual results.
- Experimental configurations.
- Problems encountered and corrections.
- Remaining limitations.

Execute all phases sequentially and autonomously.

After each phase:
1. Run the relevant tests.
2. Inspect the implementation.
3. Correct discovered issues.
4. Update the progress file.
5. Continue to the next phase without requesting intermediate confirmation.

Do not stop after producing a plan. The deliverable is working, tested code and reproducible experimental results.

Only request user intervention for genuine blockers, required permissions or decisions that materially change the agreed scope.

# Architecture

Keep the implementation simple and avoid overengineering.

Use approximately the following structure:

```text
task2_maze/
    __init__.py
    maze.py
    search.py
    executive.py
    experiments.py
    visualization.py
    main.py
    test_maze.py
    test_search.py
    test_executive.py
```

Additional files are acceptable only if justified.

Prefer straightforward functions, simple data structures and small dataclasses when useful.

Use English for code, comments and documentation.

# Phase 1 — Maze Generation

Implement a reproducible random maze generator.

Requirements:
- Rectangular grid representation.
- 0 represents a free cell.
- 1 represents a wall.
- Configurable height, width and seed.
- Start and goal cells.
- Guaranteed goal reachability.
- Mazes must contain cycles and alternative routes.

Use randomized DFS maze generation followed by controlled removal of internal walls to introduce loops.

Support both even and odd dimensions, including 8x8, 9x9, 12x16, 25x25, 50x50 and 100x100.

Document how connectivity and alternative routes are guaranteed or independently verified.

Avoid trivial start-goal configurations.

Provide tests for reproducibility, connectivity, dimensions, valid cell values, start-goal validity and presence of cycles.

# Phase 2 — Offline Classical Search

Model the problem according to the formal state-space definition from Chapter 3:

- States: free grid cells.
- Actions: north, south, east and west.
- Transition relation: deterministic movement to an adjacent free cell.
- Action costs: unit costs.
- Initial state: start cell.
- Goal state: target cell.

Implement from scratch:
- Uniform-Cost Search, f(n) = g(n).
- Greedy Best-First Search, f(n) = h(n).
- A*, f(n) = g(n) + h(n).

Use Manhattan distance as the only heuristic.

Use a shared search implementation where appropriate, with `heapq` as the priority queue.

Do not use external pathfinding libraries.

Handle duplicate states, frontier updates, stale queue entries, goal testing and parent reconstruction correctly.

Return:
- Search status.
- Sequence of actions.
- Sequence of visited path states.
- Path cost.
- Expanded nodes.
- Runtime.

Use a consistent and documented node expansion convention and deterministic tie-breaking.

Validate every returned solution independently of the search algorithm.

Test:
- A* and UCS return the same optimal cost.
- Greedy returns valid solutions but is not assumed optimal.
- Unreachable goals are handled correctly.
- Start equal to goal is handled correctly.
- Returned paths do not cross walls.
- Manhattan distance is zero at the goal and satisfies consistency on valid transitions.

If feasible, reconstruct the reference maze shown on page 19 of the homework and verify its stated optimal cost of 12 moves.

Document the mathematical justification for Manhattan admissibility and consistency in the technical documentation, without generating the academic report.

# Phase 3 — Online Execution in Known Maze

Implement an Executive responsible for:
- Computing an initial plan with A*.
- Executing one high-level action at a time.
- Observing the actual position after every action.
- Comparing the observed and expected positions.
- Replanning from the actual position when they differ.
- Stopping at the goal, when no plan is available, or when the maximum action budget is reached.

For the AI-only implementation, use a lightweight symbolic execution environment.

Simulate unsuccessful movements using a configurable failure probability. A failed movement leaves the robot in its current cell.

Keep the execution interface separate from the planner so that a real low-level policy can be connected later.

Include at least one deterministic test in which the robot reaches a different valid cell than expected, verifying that the Executive replans from the actual position.

Record:
- Success or failure.
- Initial plan length.
- Executed action attempts.
- Successful movements.
- Number of replans.
- Actual trajectory.
- Termination reason.

Explicitly distinguish simulated execution from real MuJoCo execution. Do not claim physical integration has been performed.

# Phase 4 — Unknown Maze Navigation

Reuse A* and the Executive where appropriate.

Maintain two separate representations:
- Ground truth maze, accessible to the simulated environment.
- Knowledge map, accessible to the planning agent.

Represent knowledge as:
- -1: unknown.
- 0: known free.
- 1: known wall.

The agent knows its position, the grid dimensions and the goal.

At each location, observe only adjacent cells and update the knowledge map.

Use optimistic planning: A* treats unknown cells as free.

Replan whenever a newly discovered wall invalidates the remaining path.

Do not expose the ground truth maze to the planner or use future observations.

Initially use deterministic movement to isolate the effect of incomplete environmental knowledge.

Record:
- Actual distance travelled.
- Number of replans.
- Success rate.
- Discovered map.
- Actual trajectory.
- Optimal path length with full maze knowledge, computed separately for evaluation.

Compare travelled distance with the optimal known-maze path.

Include tests demonstrating wall discovery, path invalidation, replanning and absence of ground truth information leakage.

# Phase 5 — Experimental Evaluation

Perform exactly three main experiments.

## Experiment 1: Search Algorithm Comparison

Algorithms:
- UCS
- Greedy Best-First Search
- A*

Maze sizes:
- 9x9
- 25x25
- 50x50
- 100x100

Use 30 reproducible instances per size and identical instances across algorithms.

Metrics:
- Path cost.
- Expanded nodes.
- Runtime.
- Solved instances.

## Experiment 2: Online Execution Robustness

Planner: A*.

Maze sizes:
- 8x8
- 12x16

Failure probabilities:
- 0.0
- 0.1
- 0.3

Use 30 instances per size with reproducible execution randomness.

Metrics:
- Success rate.
- Initial plan length.
- Executed action attempts.
- Number of replans.
- Execution overhead.

## Experiment 3: Unknown Maze Navigation

Compare known-maze and unknown-maze navigation on identical instances.

Maze sizes:
- 8x8
- 12x16

Use 30 instances per size and deterministic execution.

Metrics:
- Success rate.
- Actual distance travelled.
- Optimal known-maze path length.
- Ratio between actual and optimal distance for successful runs.
- Number of replans.

Report failures separately.

# Experimental methodology

Use reproducible seeds, identical comparison conditions and documented maze-generation parameters.

Define and document reasonable common time and memory limits and actually enforce them for search experiments.

Define a reproducible maximum action budget for online execution.

Exclude maze generation, plotting and file writing from search runtime measurements.

Record hardware, software versions and measurement conventions.

First run small smoke experiments, then run the full experiments.

Save actual raw results and aggregated results in:

`results/task2/data/`

Generate clear, publication-quality plots in:

`results/task2/figures/`

Include representative maze visualizations and execution trajectories.

Do not fabricate measurements or discard inconvenient results.

Do not add unnecessary algorithms, heuristics or parameter sweeps.

# Phase 6 — CLI, Documentation and Final Validation

Provide a simple command-line interface supporting:
- Offline search.
- Online execution.
- Unknown maze navigation.
- Reproducible configuration.
- Textual plan export, preferably JSON.
- Visualization export.

Provide a separate experiment runner capable of reproducing all three experiments.

Update the README with exact execution commands.

Run the complete test suite using the existing virtual environment.

Independently review:
- Search correctness.
- Optimality assumptions.
- Maze generation.
- Replanning logic.
- Unknown-environment information isolation.
- Experimental fairness.
- Reproducibility.
- Compliance with the homework specification.

Fix any discovered defects and regenerate affected experimental results.

# Definition of done

The task is complete only when:
- All three scenarios are implemented and operational.
- All required search algorithms are implemented from scratch.
- Generated mazes satisfy their required properties.
- Tests pass.
- All three experiments have actually been executed.
- Raw CSV results and plots exist.
- The CLI and reproduction commands are documented.
- The progress file contains the actual verification evidence.
- All unresolved limitations are explicitly identified.

The final output must include:
1. Implementation summary.
2. Final project structure.
3. Test results.
4. Experimental results and main observations.
5. Paths to generated CSV files and figures.
6. Commands to reproduce the project.
7. Design decisions and limitations.
8. Any discrepancies with the homework requirements.
9. Summary of GenAI contributions for later academic acknowledgement.

Do not write the final LaTeX report.

Do not implement Sokoban.

Stop when the Task 2 completion criteria are satisfied or when a genuine blocker prevents further progress.