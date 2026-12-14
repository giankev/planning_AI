# Development guidelines

- Keep code simple, readable and appropriate for university coursework. Prefer straightforward functions and simple data structures. Avoid overengineering, unnecessary abstractions and external frameworks.
- Use English for code, comments, docstrings and documentation.
- Implement search algorithms from scratch with Python standard-library tools such as `heapq`. Do not use external pathfinding libraries.
- Keep maze generation, search, execution and experimental evaluation separate. Keep the symbolic simulator replaceable independently of planning.
- Use configurable random seeds for reproducibility.
- Validate generated instances and computed plans. Verify algorithm correctness with automated tests.
- Measure results under consistent experimental conditions with consistent metrics. Never hardcode or invent results.
- Exclude machine learning, reinforcement learning and neural networks.
- Wait for explicit requests before implementing Task 1 or generating the academic LaTeX report.
- Preserve existing user files and avoid unrelated modifications.
