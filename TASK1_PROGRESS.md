# Task 1 verification record

Reviewed AGENTS, the existing README and Task 2 documentation, TASK1_SPEC, the homework (especially pp. 4, 10–11, 14–15) and the relevant sections of Chapters 14, 15, 17, 19 and 6 on STRIPS, typed schemas, progression, delete relaxation and online monitoring. All required PDFs were readable. Page 14 visually confirms the zero-based reference coordinates in the spec. The approved symbolic scope excludes physical control. Saved Task 2 checksums before edits.

## 1. Domains

Installed unified-planning 1.3.0 and up-fast-downward 1.0.0 after the sandbox blocked the initial download. Instantiated both UP engines and inspected their defaults. Fast Downward 26.6 (7ea275526) uses astar(lmcut()) for fast-downward-opt and lama-first for fast-downward. The wrapper lacks the required overall memory and expansion reporting interface. Use the bundled driver and independent UP validation. Two domain tests passed using .venv/bin/python -m pytest -q task1_sokoban. Both typed STRIPS domains share displacement effects. The occupied predicate tracks boxes independently of identity for ordinary goals.

## 2. Reverse generation

13 tests passed. Start with occupied targets (1, 3) or all box IDs absent (2). Reverse walks avoid boxes. For a box at z, walk to y next to z, retreat to free x on the same line and place the box at y. For absent IDs take z to be the empty sink. The forward transition from x pushes y to z or removes it there, restoring exactly the predecessor. Reverse walks are invertible too, so induction yields a forward solution. Model B can insert turns before each displacement. First displace each ID off its goal, then scramble twice more. Replay every witness, retain it only in layout metadata and never use it for search. Reject short witnesses and bound each seed to 200 attempts.

## 3. Planning and validation

15 tests passed, including rejection of an illegal move. Verified reference before benchmarking in results/task1/reference. A optimal 11 (6 walks, 5 pushes, 22 expansions), B optimal 20 (7 walks, 5 pushes, 8 turns, 209 expansions). Original PDDL into the UP-distributed Fast Downward driver, no metric so unit costs as confirmed by plan trailers. Both plans passed UP sequential_plan_validator and independent geometry replay. Translation and search driver logs show overall 10 s and 1024 MB, with remaining CPU time assigned to each phase. Added a 10 s wall watchdog killing the process group and Linux prlimit for 1 GiB per process. Runtime covers driver through exit, excluding validation. Smoke on scenario 2, three boxes, seed 7, both sizes and all four configurations passed 8/8.

## 4. Benchmark setup

Three worker processes, one layout at a time per worker, four calls in rotating order. Freeze all 100 layouts before solving. Generate from seeds 0–9 per group, advancing only on generation failure or duplicate, never on planning outcome. Log rejections. Common-solved means for paired comparisons, separate coverage and status counts.

### Formal model and invariants

For Π = (P, A, c, I, G), P is the grounding of the domain predicates over traversable cells, box IDs and directions, A the grounded operators and c identically one. Cells cX have X = row × width + column. I contains exactly the listed positive facts under the closed-world assumption. Static edge facts encode directed cardinal adjacency only, ordinary and sink partition cells, and clockwise enumerates four ordered pairs in B. Walls have no cell object. Each state has exactly one robot, one facing in B, a unique at location or permanent delivered flag per box, and no overlap. Occupied is exactly the projection of at. Clear excludes the robot and all active boxes.

- Walk requires robot at x, edge x→y and clear y. Delete robot x and clear y, add robot y and clear x.
- Push requires robot x, box at y, clear ordinary z and edges x→y→z with the same direction. Move the robot to y, free x, delete box and occupancy at y, add both at z and delete clear z. Occupied is updated even when leaving a goal.
- Deliver requires sink z instead of ordinary z. Remove the box at y and add delivered for its ID. Leave z clear. No action can move a delivered box because it has no at fact.
- B additionally requires facing the displacement direction. Turns replace facing using clockwise or its converse and preserve positions. A uses absolute directions.
- G requires occupied for every target in scenarios 1 and 3, independent of box identities. Only scenario 2 has a sink and requires every delivered flag. Replanning retains all IDs. The simulator derives the unique displacement and checks every grounded argument independently.

Verified a 1 GiB address-space cap with a rejected allocation and the watchdog with a one-second test limit. Driver output confirms limits for translation and search. Test-only exhaustive coordinate BFS independently reproduced 11 and 20. Checked the LAMA-first alias in driver/aliases.py (unit-cost lazy greedy combining FF and landmark sum, preferred operators, no reopening). Added an explicit one-push generator rejection because witness length alone need not imply difficulty. Reproduced all 100 layouts and 200 PDDL files exactly after the check. No candidate seeds rejected. All 23 tests passed including three UP witness checks and LAMA-first for all scenarios. pip check found no dependency conflicts.

400/400 invocations recorded. A-opt, A-sat and B-sat each solved 100, B-opt solved 99. g10-s3-b3-07 B-opt timed out, so its expansion count and cost remain missing. No memory failures. No retries for planner outcomes. 99 common layouts. Checked action counts, grouping and 25 passing tests including ordinary goal departure and interchangeable boxes.

Across the 99 common solves, means for A-opt, A-sat, B-opt, B-sat respectively were 13.59/20.01/21.75/26.96 actions, 0.337/0.363/0.757/0.326 s and 51.21/822.79/566.94/220.51 expansions. The B-opt timeout was driver exit 23. Resource test and final benchmark logs verify actual limits.

## 5. Conversion

Reused the archived A-opt plans and B-opt costs. For each displacement rotate to the required direction by the shorter arc (clockwise on a half turn). Every displacement and box ID stays unchanged. Projection of any B solution to A drops rotations, proving A* cost ≤ B* cost. The validated conversion is feasible for B, proving the upper bound. Both held for 99/99 pairs. 61/99 (61.62%) retained optimality. Mean absolute gap 1.121 actions, mean gap relative to B optimum 4.78%. On g10-s3-b3-02 the selected A solution cost 26, plus 20 turns gave 46 vs B optimum 38. This refutes guaranteed optimality for the selected A plan, without ruling out better A ties. All 26 tests passed.

## 6. Executive

Five targeted tests passed with actual Model B LAMA-first calls. Verified stall and retry, diversion from c5 to c0 requiring a walk instead of a push, a failed second delivery preserving the first delivered ID, an unsolvable corner box and exhausted budget. After nonterminal discrepancies the observed state is saved as a new problem with the same board and goal. Only the simulator knows the per-ID probabilities. Each trace records full observations, predictions, calls and metrics.

## 7. Execution trials

Used the first five instances of each size/scenario (one box for S1, two for S2/S3). Attempt budget = 4 × grid area for retry and turn headroom. Type seed = 1000 × height + 100 × scenario + maze seed, independent push stream adds 100000. Each ID independently assigned 0.1 or 0.3 with equal probability in stochastic mode. Baseline sets all probabilities to zero. Overhead = attempts minus initial length on success. Movements count position changes including successful pushes.

60/60 reached goal. Mean initial length 21.47 in both modes. Deterministic attempts averaged 21.47, 102 pushes, zero failures or replans. Stochastic attempts averaged 22.63, 33 failed pushes out of 135, 33 fresh replans. Mean summed planner time 0.272 vs 0.536 seconds. All 93 calls validated. Verified every trace length, mismatch count, call count and movement accounting. 31 tests passed. These are recoverable stalls only.

## 8. Figures and data

Produced all six 240 dpi figures from archived tables and actual execution observations. Initial shared axes clipped the larger grid's cost and runtime data. Set ranges across both sizes and inspected corrected plots. Verified all six PNGs decode. 31 tests passed. Hardware, software versions, driver limits and generation settings are in environment.json. The two counts of failures and replans agree here, but the executed overhead need not equal either. Four trials changed continuation length. For example g10-s3-b2-01 took 37 attempts including one stall vs 40 initially planned.

## 9. Final audit

- Ran the README example commands. The generated scenario 2 seed 0 A-opt cost 17 and B-sat cost 26. Explicit validation succeeded. The seeded execution took 28 attempts with two failures and two replacement calls. Tested figure-only regeneration. The three experiments were executed in order using benchmark(), planning_summary(), conversions(), executions() and visualization.main(), the same functions called by the CLI.
- Independently replayed all 593 stored plans (2 reference, 399 benchmark, 99 converted, 93 execution). For each A plan the lifted B sequence solved the layout, and for each B plan its turn-free A projection solved it. Verified equality of every converted displacement sequence to its A source. Regenerated the corresponding PDDL from each saved symbolic state. Audited all 495 driver logs for translator and search memory limits, overall time and engine configurations. A narrow .gitignore exception keeps Task 1 planner diagnostics available.
- Replayed all 60 traces against the saved per-call plans and seeded outcomes. Confirmed each replan's starting state equals the previous observation and every final state satisfies its original goal. All 29 baseline Task 2 file checksums matched, including results, source and tests.
- Final .venv/bin/python -m pytest -q passed 101 tests in 12.15 s (31 Sokoban, 70 maze). git diff --check passed.
- Limitations include the one unresolved B optimum for g10-s3-b3-07 (time limit, solvable by witness and B-sat), timing variation with load, Linux per-process rather than aggregate memory accounting, fixed shallow reverse scrambles and recoverable symbolic stalls. Samples do not cover every solvable puzzle or physical disturbance. No other known discrepancies with the requested AI-only scope. No ML, MuJoCo, report repository or academic report changes.

## GenAI acknowledgement

OpenAI Codex used the supplied requirements, previous project and course PDFs to design and write the two domains, reverse generator, simulator, planner integration, validation, Executive, tests, benchmark runner, plotting code, CLI and technical documentation. It installed planning dependencies, ran the planners and validators, investigated results, checked reproducibility and prepared the measured summaries and figures. Fast Downward produced the planner solutions. The generator's witnesses, converted plans and test oracle are separately identified. Acknowledge this assistance in the eventual academic submission.
