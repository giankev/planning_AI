# Project context

This project is an individual university homework for the Artificial Intelligence course at Sapienza University of Rome, academic year 2026/2027.

Task 2 — Maze Navigation — has already been implemented, tested and experimentally evaluated.

The current objective is to complete Task 1 — Sokoban — exclusively on the Artificial Intelligence side.

The instructor has explicitly approved symbolic action execution and symbolic replanning for the AI-only homework.

Do not implement Machine Learning, reinforcement learning, MuJoCo or physical robot simulation.

Preserve the existing Task 2 implementation, tests, results and figures.

# Reference materials

Read the existing AGENTS.md, README.md, TASK2_SPEC.md and relevant project documentation.

Read the original homework PDF in references/, especially:

- Page 4: AI report requirements.
- Pages 10–11: AI-only output, PDDL, planners, validation and Executive.
- Page 14: Sokoban scenarios, action models and reference instance.
- Page 15: mandatory Task 1 implementation and experimental requirements.

Use the following course slides as methodological references:

- Chapter 14: Introduction and Planning Formalisms.
- Chapter 15: PDDL.
- Chapter 17: Progression, Regression and Heuristic Search.
- Chapter 19: Delete Relaxation Heuristics.
- Chapter 6: Beyond Classical Search.

Chapters 16 and 18 provide additional theoretical background but do not require implementing causal graphs or critical-path heuristics.

The original homework specification takes precedence over implementation assumptions. Document any discrepancy or inaccessible reference.

# Working methodology

Execute all implementation phases sequentially and autonomously.

Create and maintain TASK1_PROGRESS.md, recording:

- Requirements and completed phases.
- Modeling and implementation decisions.
- Mathematical justification of the generator.
- Planner names, versions and exact configurations.
- Tests and actual verification results.
- Experimental settings and numerical findings.
- Problems encountered and unresolved limitations.

After each phase, run relevant tests, inspect the implementation, fix defects and continue automatically.

Do not stop after producing a plan.

Request user intervention only for genuine blockers or required permissions.

# Environment and architecture

Use the existing Ubuntu workspace, Python virtual environment and Git repository.

Install compatible versions of unified-planning and up-fast-downward inside .venv.

Verify the availability of both Fast Downward engines before implementing the full benchmark.

Preserve existing dependencies and record the actual versions used.

Use a minimal structure:

- task1_sokoban/domains/domain_a.pddl
- task1_sokoban/domains/domain_b.pddl
- task1_sokoban/generator.py
- task1_sokoban/environment.py
- task1_sokoban/planner.py
- task1_sokoban/executive.py
- task1_sokoban/experiments.py
- task1_sokoban/visualization.py
- task1_sokoban/main.py
- Focused automated tests
- results/task1/

Additional files are acceptable only when justified.

Keep the implementation simple, readable and academically appropriate.

The prohibition against external pathfinding libraries in Task 2 does not apply to the use of an off-the-shelf PDDL planner in Task 1.

# Phase 1 — Formal model and PDDL domains

Model Sokoban as a classical STRIPS planning task:

Π = (P, A, c, I, G).

The grid contains traversable cells and walls.

The robot occupies one cell. Boxes occupy distinct traversable cells.

A robot moving into a box pushes it exactly one cell in the same direction, provided the destination is free.

Pulling, diagonal movement, pushing multiple boxes simultaneously, collisions and wall traversal are forbidden.

Support all three scenarios:

1. One box and one target. The box remains on the target.
2. Multiple boxes and one target. Each box reaching the target is removed permanently, freeing that target for subsequent deliveries.
3. Multiple boxes and an equal number of targets. Any box may occupy any target. All targets must eventually be occupied.

Implement two reusable PDDL domain files.

## Model A

Absolute cardinal movements:

- North
- South
- East
- West

Robot orientation is irrelevant to planning.

A move or push costs one action.

## Model B

Orientation-dependent actions:

- Forward
- Turn left by 90 degrees
- Turn right by 90 degrees

The robot has one of four orientations: north, east, south or west.

Forward movement and pushing are possible only in the current orientation.

Each forward movement, push or turn costs one action.

## PDDL requirements

Use STRIPS and typing.

Use unit action costs throughout.

Avoid conditional effects, quantifiers, disjunctions and unnecessary ADL features.

Represent walk, push, delivery and turning through appropriate action schemas.

Separate ordinary destinations from removal targets where necessary.

If required, split push actions into variants that update goal-occupancy predicates correctly.

Ensure that:

- Adjacency predicates represent valid cardinal connections.
- Pushes use the same direction for the robot and box displacement.
- Walls cannot be entered.
- Occupied cells cannot be entered unless a legal push is performed.
- Robot and box occupancy remain consistent.
- Delivered boxes cannot reappear.
- Removal targets are freed after delivery.
- A box may leave an ordinary target.
- Scenario 3 does not impose arbitrary box-target assignments.
- Turning does not change the robot position.
- Model A does not require orientation changes.
- Model B cannot change orientation implicitly during forward movement.

Maintain equivalent physical semantics between both domains, except for the explicit orientation and turning costs in Model B.

Document predicates, static facts, action preconditions, add/delete effects, initial states, goal conditions and state invariants.

# Phase 2 — Solvable instance generation

Implement a reproducible generator parameterized by:

- Grid height and width.
- Scenario.
- Number of boxes.
- Random seed.
- Optional generation difficulty or reverse-scrambling parameter.

The generator must output:

1. A symbolic grid layout.
2. A PDDL problem for Model A.
3. A corresponding PDDL problem for Model B.
4. Generation metadata.

Both PDDL problems must describe the same physical instance.

Use constructive reverse Sokoban generation.

For scenarios 1 and 3, start from a solved configuration and apply valid inverse actions to scramble the robot and boxes.

For scenario 2, start from a configuration with all boxes delivered and removed. Implement inverse delivery operations that reintroduce boxes consistently with legal forward delivery transitions.

Virtual pulling is allowed exclusively during reverse instance generation. It must not be available in the PDDL domains or forward execution environment.

Store a forward solution witness obtained by reversing the generation sequence.

Independently replay and validate this witness to guarantee that every generated instance is solvable.

The witness must never be supplied to the planner, used to guide its search or returned instead of a genuine planner-generated solution.

Reject trivial, invalid or duplicate generated instances before running the benchmark.

Do not discard instances because a particular planner fails, times out or returns an inconvenient result.

Use bounded generation retries and report generation failures transparently.

Support at least 5x5 and 10x10 grids.

Do not force an outer wall border if it would exclude the reference instance or unnecessarily restrict the usable grid.

# Phase 3 — Planner integration and independent validation

Use Fast Downward through Unified Planning, as recommended by the homework.

Implement two configurations:

## Optimal

- Engine: fast-downward-opt.
- Search space: progression.
- Search algorithm: A*.
- Heuristic: LM-cut.
- Objective: minimize total unit-cost actions.

## Satisficing

- Engine: fast-downward.
- Configuration: LAMA-first.
- Search space: progression.
- Return a valid first solution without guaranteeing optimality.

Confirm the actual configuration of the installed engine versions.

Use the original generated PDDL files as the planner input. Do not silently substitute a specialized Python Sokoban solver.

Make the unit-cost plan-length objective explicit where required by the planner interface.

Use a common initial experimental limit of 10 seconds and 1 GiB per planner invocation.

Apply equivalent resource limits to both configurations, including translation and search where supported. Verify their actual enforcement.

If Unified Planning cannot expose expanded-state counts or enforce resource limits reliably, use the underlying Fast Downward driver with the corresponding configurations and independent Unified Planning validation.

Do not invent metrics or claim enforcement that has not been verified.

Record:

- Planner status.
- Validated plan.
- Plan cost.
- Runtime.
- Expanded states.
- Move count.
- Push count.
- Turn count.
- Resource limits.
- Termination reason.

Distinguish solved, proven unsolvable, timeout, memory limit, invalid plan and execution errors.

A timeout is not proof of unsolvability.

Validate every returned plan independently using Unified Planning PlanValidator or VAL.

Additionally replay plans through the symbolic environment to detect differences between the PDDL model and simulator semantics.

## Mandatory reference instance

Reconstruct the exact reference instance from page 14 of the homework.

Using zero-based row-column coordinates:

- Grid: 5x5.
- Robot: (2,1).
- Initial orientation: east.
- Boxes: (1,1), (3,1).
- Targets: (0,3), (3,3).
- Walls: (2,3), (4,4).

Verify these coordinates against the original figure.

The expected optimal unit costs are:

- Model A: 11 actions.
- Model B: 20 actions.

Both results must be independently validated.

Investigate discrepancies before proceeding.

Use a small independent exhaustive search or BFS only as a testing oracle where appropriate, not as the main planner.

# Phase 4 — Experiment 1: Planning performance and scalability

Compare four configurations:

- A-OPT: Model A, optimal Fast Downward.
- A-SAT: Model A, LAMA-first.
- B-OPT: Model B, optimal Fast Downward.
- B-SAT: Model B, LAMA-first.

Use the following benchmark matrix:

- Grid sizes: 5x5 and 10x10.
- Scenario 1: one box.
- Scenario 2: two and three boxes.
- Scenario 3: two and three boxes.
- Ten distinct reproducible instances per size/scenario/box-count combination.

This corresponds to 100 physical instances and 400 planner invocations.

Use exactly the same layouts, endpoints and box positions across the four configurations.

Keep unit costs, resource limits and measurement conventions fixed.

Rotate execution order where practical to reduce systematic timing bias.

Run small smoke experiments before the full benchmark.

Measure:

- Solved instances and coverage.
- Validated plan cost.
- Runtime.
- Expanded states.
- Moves, pushes and turns.

Report means and standard deviations when meaningful.

For comparisons of plan quality between configurations, use common solved instances and explicitly report their number. Do not compare averages over unrelated subsets without qualification.

Report timeout and memory-limit frequencies separately.

Keep raw per-instance results, plans, generated instances and relevant planner logs.

Do not fabricate measurements.

# Phase 5 — Experiment 2: Optimality of converted Model A plans

Answer the explicit homework question:

Is an optimal plan of Model A, once the turns are added, optimal for Model B?

For each instance solved optimally by both configurations:

1. Retrieve the actual optimal plan produced for Model A.
2. Convert every cardinal movement or push into the corresponding Model B action sequence.
3. Start from the original orientation.
4. Insert the minimum necessary number of 90-degree rotations before each movement.
5. Preserve every movement, box identity, push and delivery.
6. Independently validate the converted plan against Model B.
7. Compare its cost with the directly computed optimal Model B plan.

Record:

- Optimal Model A cost.
- Number of inserted turns.
- Converted Model A-to-B cost.
- Optimal Model B cost.
- Absolute optimality gap.
- Relative optimality gap.
- Whether the converted plan remains optimal.

Verify the theoretical inequalities:

C_A_opt <= C_B_opt <= C_A_to_B.

Report the number and percentage of converted plans that remain optimal.

Provide at least one illustrative strictly suboptimal conversion if such an instance is observed.

If a separate counterexample search is performed, document it separately from the benchmark.

Do not conclude that every optimal Model A plan is suboptimal for B merely because a particular optimal Model A plan yields a suboptimal conversion.

Reuse the existing optimal benchmark plans rather than unnecessarily solving the same instances again.

# Phase 6 — Symbolic Executive and replanning

Implement a symbolic Sokoban environment with:

- Robot position.
- Robot orientation.
- Active box positions.
- Delivered boxes.
- Walls and targets.

Implement the Executive using Model B.

The Executive must:

1. Generate a plan using Fast Downward.
2. Validate the plan.
3. Execute one primitive action.
4. Observe the actual complete symbolic state.
5. Compute or retrieve the expected successor state.
6. Compare expected and actual states.
7. Rebuild the PDDL problem from the observed state if they differ.
8. Generate and validate a replacement plan.
9. Continue until the goal or another termination condition.

Preserve static layout facts and the original goal when regenerating the problem.

Use LAMA-first as the execution planner.

Simulate unknown box weights using reproducible hidden per-box failure probabilities.

Suggested model:

- Light boxes: push failure probability 0.1.
- Heavy boxes: push failure probability 0.3.

Include a deterministic baseline with no action failures.

Weights and failure probabilities must not be exposed to the PDDL planner.

A failed push leaves both the robot and box unchanged.

Walking and turning can remain deterministic.

Replanning must actually invoke the planner from the observed state. Do not simply increment a replan counter or replay the solution witness.

Handle delivered boxes correctly during replanning.

Stop when:

- The goal is reached.
- No valid plan is available.
- The planner reaches its resource limits.
- A documented maximum action or execution budget is reached.

Distinguish these termination reasons.

Include deterministic tests for:

- Failed push followed by successful replanning.
- Unexpected observed state requiring a genuinely different plan.
- Replanning after some boxes have already been delivered.
- Unsolvable observed state.
- Exhausted execution budget.

# Phase 7 — Experiment 3: Execution robustness

Evaluate symbolic execution on a fixed reproducible subset of the generated instances.

Cover all three scenarios and both grid sizes.

Use five instances per scenario and size, with a fixed box count for scenarios 2 and 3.

Compare:

- Deterministic execution.
- Stochastic push failures with hidden box types.

Keep the planner, initial layouts, orientation and execution budget fixed.

Measure:

- Success rate.
- Initial plan length.
- Executed action attempts.
- Successful movements and turns.
- Push attempts.
- Failed pushes.
- Number of replans.
- Total planning time.
- Execution overhead.
- Termination reason.

Save complete execution traces for representative instances.

Do not generalize robustness against recoverable symbolic stalls to arbitrary physical robot disturbances.

# Phase 8 — Visualizations and experimental outputs

Save generated results under results/task1/.

Produce:

- Raw and aggregated benchmark CSVs.
- Generated problem files and corresponding layouts.
- Validated textual plans.
- A-to-B conversion results.
- Execution metrics and representative traces.
- Hardware, software versions and experiment configuration metadata.

Generate clear publication-quality plots:

1. Planning coverage across configurations and problem sizes.
2. Runtime and expanded states as problem complexity increases.
3. Plan cost comparisons between optimal and satisficing planning.
4. Scatter plot of converted A-to-B cost against optimal Model B cost, including the equality diagonal.
5. Execution attempts, push failures and replans.
6. Representative Sokoban initial, intermediate and final states.

Use scenario and box-count labels clearly.

Do not overcrowd figures or create redundant plots.

Use the existing Task 2 visualization style where appropriate.

# Phase 9 — Final validation and documentation

Provide a simple command-line interface for:

- Generating an instance.
- Solving it with either action model and planner.
- Validating the plan.
- Executing it symbolically.
- Running all experiments.
- Reproducing saved figures.

Update README.md with exact installation and execution commands.

Run the complete Task 1 and Task 2 test suites.

Independently review:

- PDDL syntax and semantics.
- Domain invariants.
- Correctness of all three scenarios.
- Model A and Model B equivalence.
- Constructive solvability guarantees.
- Independent plan validation.
- Reference optimal costs of 11 and 20.
- Actual planner configurations.
- Resource limits.
- Experimental fairness.
- A-to-B plan conversion.
- Executive and replanning.
- Reproducibility of results.

Fix discovered defects and regenerate affected experimental outputs.

# Definition of done

Task 1 is complete only when:

- Both PDDL domains are implemented.
- All three scenarios work correctly.
- Generated instances are constructively guaranteed solvable.
- Both planner configurations are operational.
- Every returned plan is independently validated.
- The reference instance produces the expected optimal costs.
- All three experiments have actually been executed.
- Raw results, plans, logs and figures are saved.
- The Executive handles failed actions and actual replanning.
- Automated tests pass.
- Reproduction commands are documented.
- Unresolved limitations are explicitly identified.

The final summary must include:

1. Implemented functionality.
2. Final project structure.
3. Planner versions and configurations.
4. Test results.
5. Reference instance results.
6. Experimental numerical findings.
7. Paths to raw data and figures.
8. Reproduction commands.
9. Design decisions, limitations and any discrepancies with the homework.
10. A factual record of generative AI contributions for the final academic submission.

Do not modify the separate report_AI repository or write the final LaTeX report.

Do not modify Task 2 beyond strictly necessary shared environment or documentation updates.

Do not add unrelated algorithms, ML components or optional experiments.

Complete all phases autonomously.