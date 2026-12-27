# 5. Evaluation

You changed a prompt and the agent feels better. Is it? An evaluation, or eval, answers that with repeatable tasks and a written definition of success.

## Start small, from real failures

Anthropic's guide to agent evals says [20 to 50 simple tasks drawn from real failures](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) is a great start. Early changes tend to have large effects, so a small set can show them. Later, smaller effects need more tasks.

Good sources are bug reports, support tickets and your manual release checks.

Each task needs four parts:

```yaml
id: refund-outside-window
setup: load fixtures/orders.sql        # known starting state
input: "Please refund order 1042."
expect:                                # checked in the database
  refunds_for_order_1042: 0
  open_escalations_for_order_1042: 1
```

Write a reference solution and confirm that it passes. The same guide notes that with frontier models, a 0% pass rate over many trials (it gives 0% pass@100) most often points to a broken task, not an incapable agent.

Include tasks where the right move is to do nothing. If you only test that the agent searches when it should, you may build one that always searches.

## Grade the outcome before the path

An agent can say "your refund is done" when no refund exists. Check the final state: the database row, the file or the test result.

[tau-bench](https://arxiv.org/abs/2406.12045) works this way. It compares the database at the end of a conversation with an annotated goal state.

Avoid requiring an exact sequence of tool calls. Agents often find valid routes that you did not plan. One exception, in our opinion: check the path when the path is the requirement. "Never read another customer's record" and "ask before paying" are rules about steps, so test them as rules.

## Choose the cheapest grader that works

| Grader | Good for | Weakness |
|---|---|---|
| Code | State, tests, schemas, forbidden calls | Rejects valid answers you did not foresee |
| Model as judge | Tone, completeness, open-ended answers | Biased and needs calibration |
| Human | Ground truth and calibration | Slow and costly |

Use code where you can. Research on [LLM judges](https://arxiv.org/abs/2306.05685) found three biases:

- **Position:** the order of answers affects the verdict. For pairs, judge both orders.
- **Verbosity:** longer answers can win for being long. Put required facts in the rubric.
- **Self-enhancement:** a judge may favor its own output. Consider a judge from another model family.

The same paper found that strong judges agreed with human preferences over 80% of the time, about as often as humans agreed with each other. That result is for chat answers. Measure agreement on your own task before you trust a judge.

Score one quality at a time, and let the judge answer "unknown" when the evidence is missing.

## Run each task more than once

Agents vary between runs, so one pass tells you little. Two measures answer different questions:

- **pass@k:** the chance that at least one of k attempts succeeds. Use it when you can try several times and keep a good result.
- **pass^k:** the chance that all k attempts succeed. Use it when every user needs a correct result.

If each trial passes independently 75% of the time, then for three trials:

```python
p, k = 0.75, 3
pass_at_k  = 1 - (1 - p) ** k   # about 0.98
pass_hat_k = p ** k             # about 0.42
```

Report which measure you used, and k. In the 2024 tau-bench paper, the tested agents, including gpt-4o, solved under half of the tasks, and pass^8 in the retail domain was below 25%. Newer models may differ.

## Keep trials clean

Start every trial from a fresh environment. Leftover files, caches and shared accounts link the results together. Anthropic reports that in some internal evals the model gained an advantage by [reading git history from earlier trials](https://www.anthropic.com/research/demystifying-evals-for-ai-agents).

- Reset databases and files for each trial.
- Record the model, prompt, tool and dataset versions with every score.
- Use the production harness, not a simplified copy.
- Count infrastructure errors separately from agent failures.

## Keep two suites

- **Capability suite:** hard tasks with a low pass rate. It shows whether you are improving.
- **Regression suite:** tasks that already work. It should stay close to 100%, and a drop needs an explanation.

Move a task from the first suite to the second once it passes reliably. When the capability suite nears 100%, it no longer shows progress. Add harder tasks.

Track cost, latency and number of turns next to the pass rate. In our opinion, a two-point gain that doubles the cost is a product decision, not an automatic win.

## Read the transcripts

A score does not tell you why. Read failures to see whether the agent was wrong or the grader was unfair. Read some passes too, because an agent can exploit the check.

Offline evals also miss what you did not imagine. After launch, sample real runs, collect user reports and turn each new kind of failure into a task.

## Common failures

- Tuning the prompt on the same tasks you use to claim success. Hold some back.
- Treating a one-task change on a 20-task set as progress. Rerun it first.
- Changing the grader and the agent together, so the scores cannot be compared.
- Hiding a safety failure inside an average.

## Go further

- Resources: [Evaluations](../evaluations/README.md)
- Recipes to test first: [Minimal agent loop](../recipes/01-minimal-agent-loop/README.md) and [Permission gate](../recipes/03-permission-gate/README.md)
- Recipe to run: [Agent evals](../recipes/05-agent-evals/README.md), a small runner with fresh workspaces, outcome grading, pass@k and pass^k
- Next chapter: [Running in production](06-running-in-production.md)
