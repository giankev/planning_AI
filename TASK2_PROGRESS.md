# Task 2 verification log

Read the existing specification, AGENTS.md and setup README. Extracted the homework and Chapters 3, 4 and 6 with pdftotext and inspected the page 19 diagram directly. All required sources were readable. Homework pp. 4–5 and 10–11 set documentation, acknowledgement, textual output and validation expectations. Pages 19–20 define the three scenarios. The instructor clarification in TASK2_SPEC.md governs symbolic execution.

## 1. Generation complete

Randomized iterative DFS on rooms avoids recursion limits. Both dimensions must be at least five. Stretching the last interval on even axes keeps a solid border and uses the full interior. The DFS root has one tree edge because the rest of the room graph is connected. Opening its other edge guarantees two distinct routes to the opposite corner. Reopen 18% (nearest integer) of remaining unused edges for additional route diversity. Reviewed the edge ordering and dimension arithmetic. `.venv/bin/python -m pytest -q` passed 22 tests in 0.43 s. Independent flood fill without start, edge counts, border, values, seeds and all requested sizes checked.

## 2. Classical search complete

Chapter 3 slide 60 and Chapter 4 slides 28 and 32 inform goal-on-pop, first discovery for Greedy and cheaper frontier replacements for UCS/A*. Reviewed stale entries, parent reconstruction, FIFO ties and closed states. Consistency permits closing once. Count only states whose successors are expanded. Each solved plan is checked by a separate delta-based replay after timing. Full pytest passed 47 tests in 0.59 s. UCS and A* both returned 12 on the manually transcribed homework p. 19 maze and matched independent BFS on 20 generated 25×25 cases. Tests include blocked, zero-length and malformed paths and heuristic consistency.

## 3. Known-maze execution complete

The Executive passes one action to a callback and consumes its observed cell. Seeded failures leave the position unchanged. Reviewed goal precedence and terminal budget handling. Count only actual replacement searches, skipping a redundant search after the final attempt. Budget defaults to four times grid area, independent of hidden topology. Initial test run had 50 passes and one fixture error. FIFO chose north back to start, triggering the fixture's diversion repeatedly. Changed it to divert once, then verified the exact four-step trajectory with one replan. Full pytest passed 51 tests in 0.56 s, including no solution, deterministic stalls, repeatable random failures and budget termination.

## 4. Unknown maze complete

Chapter 6 interleaving and optimistic assumptions are implemented through local observation before planning and after every attempt. Reviewed the call boundary. The agent receives dimensions, endpoints and callbacks and constructs its own unknown grid. A newly seen wall must intersect the unexecuted suffix to trigger a replacement plan. Full pytest passed 53 tests in 0.56 s. A search spy verified the exact initial map and the location of the second call after discovery, with five movements and one replan. Final knowledge matched the trajectory's observation footprint. An unreachable case terminated when discovery eliminated the remaining route. Full-map comparisons belong to the separate evaluator.

## 5. Experiments and visualization complete

Ran a two-instance smoke batch (24/12/4 trials), then a preliminary 360/180/60 batch, both without failures. The preliminary 8×8 sample had only 17 distinct layouts from 30 seeds. To improve diversity, replaced the fixed stretch from phase 1 with a random interval per even axis and selected the first 30 distinct grids per size in ascending seed order. Deduplication uses grid equality alone, before measuring a candidate. The first revision omitted the last room on odd axes (29 failures, 26 passes). Fixed the range endpoint. Added a distinct-layout regression test.

Repeated the smoke batch in /tmp/task2-check and all three full experiments with the corrected generator. These supersede the preliminary data. Full pytest passed 56 tests in 0.69 s after regeneration. A separate process triggered both the timer and a refused allocation under the address space cap. Inspected all four final PNGs. Seed 1 illustrates a detour on 12×16.

- Offline, 30 per size and algorithm, 360/360 solved. Rotated algorithm order on shared grids with 5 s per search and 512 MiB address space. On 100×100 the mean costs for UCS, Greedy and A* were 217.13, 287.53 and 217.13. Mean expansions were 5262.77, 350.43 and 2905.10. Mean times were 16.76, 1.22 and 10.44 ms.
- Known, 30 per size and probability, 180/180 reached goal. For p = 0, 0.1, 0.3 mean attempts rose from 10 to 11 to 14.17 on 8×8 and from 25.13 to 27.97 to 35.60 on 12×16. Mean replans equalled excess attempts because failures only stall. Execution seed is maze seed + 10000.
- Unknown, 60/60 reached goal. Mean distance vs optimum was 10.87 vs 10 on 8×8 and 30.13 vs 25.13 on 12×16. Mean per-instance ratios were 1.087 and 1.216, with 1.07 and 7.53 mean replans. Both online experiments used budgets 256 and 768 respectively.
- Raw and summary CSVs, execution traces and hardware, versions and accepted seeds are in results/task2/data. Figures are in results/task2/figures.

## 6. Final validation complete

- Ran all three README CLI examples in the existing virtual environment, parsed JSON and verified the exported PNGs. The offline cost was 48. Online took 27 attempts. Unknown took 26 moves against optimum 22. README covers the formal model, heuristic proof, measurement conventions, limits, commands and output locations.
- Reviewed the generator, search and Executive against the course pseudocode and assignment. Independent flood fill and cycle checks passed for all 180 experimental layouts, 30 distinct grids per size. The highest accepted seed was 36 on 8×8 and 29 elsewhere. Test-only BFS confirmed all 120 paired UCS/A* optima and all 60 online baselines. Greedy exceeded the optimum on 92 of 120 grids.
- Checked all 240 execution traces against regenerated grids, action deltas, movement counts, endpoints and budgets. Every final unknown map matched exactly the cells within Manhattan distance one of the recorded positions. Reviewed the separate agent map, local sensor callback and post-run baseline to check information isolation.
- Repeated the full runner with `--output /tmp/task2-replay`. All six CSVs and all 240 JSON traces matched after excluding runtime fields. Environment records matched. Confirmed 360/180/60 raw rows and 12/6/2 summary rows. Rechecked paired seeds, rotating order, common limits, zero failures and timing scope.
- Final `.venv/bin/python -m pytest -q` passed 58 tests in 0.98 s, including all 1,024 possible interior obstacle patterns between fixed free corners on a 3×4 grid. pip check found no broken requirements. The sandbox disabled pip caching.
- No known unmet Task 2 criteria or unresolved defects. The runner uses Linux-specific resource controls. Runtime varies by load, especially on small grids. Results apply to this generator and symbolic failure model. All sampled 8×8 optima were 10 despite different layouts. The instructor-approved symbolic setting replaces physical execution. No physical, ML, Task 1 or report work was performed.

## GenAI acknowledgement notes

OpenAI Codex read the supplied specification and course material, designed and wrote the Task 2 Python implementation, tests, experiment runner, visualizations and documentation, executed and debugged the experiments, and summarized measured findings. It also checked the outputs through independent algorithms and replay. The project owner supplied the task scope, instructor clarification, requirements and reference materials. The course requires acknowledgement of GenAI use in the eventual submission.

## Supplementary A* tie-breaking study

Ran `.venv/bin/python -m task2_maze.tie_breaking`. Codex extended the shared heap, wrote the paired runner and tests, generated figures and audited the CSVs. Higher-g uses −g only for equal f. Consistent Manhattan distance and minimum-f goal removal preserve optimality under both rules. FIFO remains default.

- Compared every seed, grid and endpoint with the original generator and deduplication code extracted from commit a5b77fc. All 120 matched. Verified alternating order (15 first runs each per size), archived FIFO expansion counts, cost equality with UCS, and all paired percentages. Original results remained unchanged. Used the original 5 s and 512 MiB limits with tracing off.
- All 240 searches solved. Mean paired reductions were 32.28%, 22.74%, 18.74% and 17.22% in increasing size order. Higher-g expanded fewer/equal/more states on 112/8/0 pairs. It took longer on 28 pairs. Single timings are noisy and the sample cannot establish universal superiority. The separately traced 25×25 seed 0 was chosen before measurement. Both solutions cost 48 with 179 FIFO versus 116 Higher-g expansions.
- Reviewed all three PNGs and both CSVs under results/task2/tie_breaking. The initial primary-priority test accidentally allowed a shorter route to the intended high-f state. Corrected the fixture to expose a deeper f=8 candidate against f=6. Final `.venv/bin/python -m pytest -q` passed 70 tests in 1.10 s, including the existing execution suite. No outstanding issues.
