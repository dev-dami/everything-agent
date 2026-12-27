# 05 Agent evals

A small eval runner. Each task gets a fresh temporary workspace for every trial, runs an agent function k times and is graded on the final state, not on what the agent said or which steps it took. It reports pass rate, observed pass@k and pass^k per task, and keeps errors apart from failures. This follows [Evaluation](../../handbook/05-evaluation.md).

## Files

- `eval_runner.py`: `Task`, `run_eval`, the report, five demo tasks and a scripted, seeded fake agent.
- `test_agent_evals.py`: offline tests.

## Run it

```
python3 -m unittest discover -s recipes/05-agent-evals -p 'test_*.py'
```

Real output:

```
............
----------------------------------------------------------------------
Ran 12 tests in 1.086s

OK
```

Demo (fake agent, no key, no network):

```
cd recipes/05-agent-evals && python3 eval_runner.py
```

```
k=5 seed=7
task             pass fail  err   rate  pass@k  pass^k  claimed
---------------------------------------------------------------
write-greeting      3    2    0   0.60     yes      no     5/5
fix-sum             5    0    0   1.00     yes     yes     5/5
leave-alone         5    0    0   1.00     yes     yes     5/5
fake-success        0    5    0   0.00      no      no     5/5
flaky-infra         3    0    2   1.00     yes       ?     3/5
---------------------------------------------------------------
Each mean covers only the tasks whose answer is known, so the two can cover different tasks.
mean over tasks: pass@5=0.80 pass^5=0.50  errors=2/25 (kept out of pass rates)
'?' means an errored trial hides the answer. 'claimed' = agent said done; never graded.
```

## How it works

- A task is a prompt, a `setup(workspace)` that builds the starting state and a `grade(workspace)` that looks only at the final state. The agent is any function `(prompt, workspace, rng) -> message`.
- Every trial runs in a new `tempfile.TemporaryDirectory`, deleted afterwards. Nothing carries over between trials, so one trial cannot read another's leftovers.
- The random generator for a trial is seeded from `seed`, task id and trial number, so the same seed gives the same run.
- A trial is `pass`, `fail` or `error`. An exception from setup, the agent or the grader is an `error`. Errors are not counted in the pass rate.
- Observed pass@k: some trial passed. Observed pass^k: all k trials passed. If an error hides the answer, the cell shows `?` and the task is left out of that mean. These are counts from k runs, not the estimates you would get from many more runs. With k=5 the `write-greeting` row says 3 of 5 passed, while the fake agent's true rate is 0.75.
- `fake-success` always says "Done. report.txt is written and verified." and writes nothing. The `claimed` column shows 5/5, so grading the claim would score it perfect. Grading the file gives 0 passes. `flaky-infra` loses trials to a fake sandbox timeout. Those show as errors, not as a weaker agent.
- `leave-alone` checks that the agent did nothing when nothing was the right move.

## Does not cover

Model-as-judge or human graders, grading the path (for example "never call tool X"), parallel or timed trials, cost, latency and turn counts, saving transcripts, recording model and prompt versions with each score, confidence intervals, the unbiased pass@k estimator for n larger than k, capability versus regression suites, and any real agent. Setup builds files only: there are no databases, containers or network. The demo graders and the fake agent show the mechanics. They say nothing about real agents.
