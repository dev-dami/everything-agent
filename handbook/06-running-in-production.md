# 6. Running in production

A demo agent runs once while you watch. A production agent crashes halfway, waits a day for approval, and gets a new version while it is working. This chapter covers what you need for that.

## Save state after every step

Long runs will be interrupted. Anthropic's account of its [multi-agent research system](https://www.anthropic.com/research/multi-agent-research-system) says that restarting from the beginning is expensive and frustrating for users, so the team built the system to resume from where an error occurred.

Keep the run in a durable store, not in process memory. Save the model's reply before you act on it:

```python
def step(run):
    call = run.pending_call()
    if call is None:
        reply = model(run.messages)
        run.save_reply(reply)            # saved before any side effect
        call = run.pending_call()
        if call is None:
            return run.finish()
    key = f"{run.id}:{call.id}"          # same key after a crash
    result = execute(call, idempotency_key=key)
    run.save_result(call.id, result)
```

You can build this on a database and a queue, or use a workflow engine. An engine adds retries and history, but also a system to run and rules to learn. Our opinion: for runs that take seconds and only read data, a database row is enough.

## Make side effects safe to repeat

In the code above, the process can die after `execute` and before `save_result`. On resume, the tool runs again. Checkpoints alone do not prevent that.

This is true of workflow tools too:

- Temporal's docs describe a worker that [finishes an activity but crashes before reporting it](https://docs.temporal.io/activity-definition). The activity is retried, so they recommend making activities idempotent: repeating one has the same result as running it once.
- LangGraph [restarts a node from its beginning](https://docs.langchain.com/oss/python/langgraph/interrupts) when it resumes from an interrupt. Code before the interrupt runs again.

The usual fix is an idempotency key that the receiving service checks. [Stripe's API](https://docs.stripe.com/api/idempotent_requests) works this way. Read the limits of the service you use. In Stripe's API v1, keys can be removed once they are at least 24 hours old, and a reused key then counts as a new request. A run that resumes days later needs another check.

Build the key from the saved run and call. Do not let the model invent it. If a service has no such keys, look up whether the action already happened. If you cannot tell, stop and ask a person.

## Retry in one place

Retries multiply across layers. An AWS article gives the example of [five layers with three tries each](https://builder.aws.com/content/3EumjoZascWd1oZiEgL8ORlv3qE/timeouts-retries-and-backoff-with-jitter): the load on the database at the bottom rises 243 times.

Agents add a layer, because the model may also call a failed tool again. So:

- Pick one layer to retry, and turn off the others where you can.
- Use backoff with jitter, which is a random delay that spreads retries out.
- Set a timeout on every model and tool call.
- Retry temporary errors only. Return a bad-argument error to the model so it can correct the call.
- Do not retry an action with side effects unless it is idempotent.

## Set hard limits

A confused agent can loop without ever raising an error. Enforce limits in code, not in the prompt:

- Steps, tokens, money and wall-clock time per run.
- Concurrent runs per user.
- Repeats of the same call with the same arguments.

Decide what happens at the limit. Save the partial work and say why the run stopped.

Anthropic reported that its agents used about 4 times the tokens of a chat, and its [multi-agent systems about 15 times](https://www.anthropic.com/research/multi-agent-research-system). Those are one company's figures, so measure your own.

## Wait for people without holding a process

An approval may take minutes or days. Save the pending call, release the worker and resume when the answer arrives.

Before acting on an old approval, check the world again. The price, stock or file may have changed. Give approvals an expiry time.

## Trace every run

Record one trace per run, with a span for each model call and tool call: versions, duration, tokens, decision and error.

OpenTelemetry has [conventions for generative AI](https://github.com/open-telemetry/semantic-conventions-genai) that cover agent and tool operations. The agent pages were marked "Development" when we checked in December 2026, so names may change. Keep your mapping in one place.

Prompts and tool results can hold personal data and secrets. Decide what to store, who can read it and when it is deleted. Useful signals often need no content at all: completion rate, steps per run, tool error rate, refusals and cost per finished task.

## Deploy around running agents

A deploy can change the prompt or tools under a run that started an hour ago. Anthropic uses [rainbow deployments](https://www.anthropic.com/research/multi-agent-research-system): traffic moves gradually to the new version while the old one keeps running.

- Store the version on each run and resume with the same one.
- Treat prompts, tool schemas and model names as versioned code.
- Run the regression suite before each change, including model upgrades.
- Keep a switch that stops new runs, and one that disables a single tool.

## Before you ship

- Kill the worker during a tool call. Does the action happen exactly once?
- Make a tool time out for ten minutes. Does load stay bounded?
- Leave an approval open past its expiry. Does the run refuse to act?
- Pick one bad run. Can you explain it from the trace alone?

## Go further

- Resources: [Production Engineering](../production/README.md), [Infrastructure](../infrastructure/README.md) and [Evaluations](../evaluations/README.md)
- Recipes: [Permission gate](../recipes/03-permission-gate/README.md) and [Context compaction](../recipes/04-context-compaction/README.md)
- Previous chapter: [Evaluation](05-evaluation.md)
