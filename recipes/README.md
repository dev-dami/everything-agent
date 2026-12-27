# Agent recipes

Small, reproducible implementations. Each recipe is one folder with a README, the code and a test. Python 3.10+, standard library only (checked on 3.12). Tests use a scripted fake model, so everything runs offline with no API key.

| Recipe | What it shows | Level |
| --- | --- | --- |
| [01-minimal-agent-loop](01-minimal-agent-loop/) | Tool-calling loop with a step limit and error handling | beginner |
| [02-mcp-server](02-mcp-server/) | A small MCP server over stdio, no SDK | intermediate |
| [03-permission-gate](03-permission-gate/) | Ask/allow/deny policy in front of tool calls, with a prompt-injection test | intermediate |
| [04-context-compaction](04-context-compaction/) | Summarise old turns at a token budget, keep tool call/result pairs intact | intermediate |
| [05-agent-evals](05-agent-evals/) | Eval runner: fresh workspace per trial, outcome grading, pass@k and pass^k, errors kept apart | intermediate |

## Run a recipe's tests

From the repository root:

```
python3 -m unittest discover -s recipes/01-minimal-agent-loop -p 'test_*.py'
```

Folder names contain hyphens, so use `discover -s <folder>` as above; do not try to import them as packages. Each recipe has a distinct test file name.

## How to add a recipe

1. Pick the next number and a short hyphenated name: `recipes/05-your-topic/`.
2. Keep it small: one idea, a few hundred lines at most, standard library unless a dependency is the point of the recipe.
3. Include `README.md`, the code and a test file named `test_<topic>.py` (unique across recipes).
4. Tests must run offline with no key. Use a scripted fake model. If you ship an adapter for a real service, say plainly whether you tested it against the live service.
5. Never execute shell strings from a model without a guard. Prefer no shell tool at all.
6. Run every test and every command in your README yourself and paste the real output.
7. End the README with a "Does not cover" section.
8. Take facts about specs and APIs from the current official page and name the revision you read. Do not write them from memory.
9. Add a row to the table above and open a pull request.

Recipe README layout: what it does, files, run it (command and real output), how it works, does not cover. Documentation is CC BY 4.0, code is MIT.
