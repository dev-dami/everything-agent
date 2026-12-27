# 1. The agent loop

An agent is a model that calls tools in a loop and uses each result to choose the next step. The loop is short. Most of the engineering goes into deciding whether you need one, when it stops, and what happens when a step fails.

## Decide whether you need an agent

Anthropic draws a [useful line](https://www.anthropic.com/research/building-effective-agents): in a workflow, your code sets the path; in an agent, the model does. The same article recommends the simplest solution that works, and says a single model call with retrieval and examples is usually enough for many applications.

| Your task | Start with |
| --- | --- |
| One input, one output | A single model call |
| Known steps in a known order | A workflow: code calls the model at fixed points |
| Steps depend on what is found along the way | An agent |

A simple test, in our opinion: try to draw the flowchart. If you can, write it as code. It will be cheaper, easier to test and easier to debug. Choose an agent when you cannot predict the steps but can check the result.

The two mix well. A fixed pipeline can hold one agentic step, with ordinary code checking what comes out.

## The loop

```python
def run(task, tools, max_steps=20, max_tokens=200_000):
    messages = [user(task)]
    used = 0
    for step in range(max_steps):
        reply = model(messages, tools)
        used += reply.tokens

        if reply.truncated:
            return Stopped("output_cut_off", messages)
        messages.append(reply)
        if not reply.tool_calls:
            return Finished(reply.text, messages)

        for call in reply.tool_calls:
            messages.append(result(call.id, execute(call)))
        if used > max_tokens:
            return Stopped("token_budget", messages)
    return Stopped("step_limit", messages)
```

This is pseudocode. The numbers are placeholders, so set yours from real runs. Four details matter:

- **Each result goes back to the model.** The [ReAct paper](https://arxiv.org/abs/2210.03629) interleaved reasoning with actions. On question answering and fact checking, it reported that looking things up helped overcome the hallucination and error propagation seen with reasoning alone.
- **`execute` returns errors as results.** If it throws, the run dies on a typo the model could have fixed.
- **Every saved tool call has a result.** Stopping between the two leaves a history that is hard to resume. The [compaction recipe](../recipes/04-context-compaction/README.md) refuses one.
- **The caller can tell `Finished` from `Stopped`.** Returning the last message as an answer when the budget ran out hides failures.

## Stopping

A run often ends when the model considers the task complete. Anthropic notes that it is also [common to add stopping conditions](https://www.anthropic.com/research/building-effective-agents), such as a maximum number of iterations. We suggest setting all of these:

- **Steps:** catches loops.
- **Tokens or money:** catches a few very large steps.
- **Wall-clock time:** catches hung tools.
- **No progress:** the same call with the same arguments and the same result, several times in a row.
- **Cancel:** a person can stop the run, and the stop reaches any running tool.

"The model says it is done" is a claim. Where you can, check it in code: run the tests, query the record, open the file. If the check fails, return the failure as a new message and continue within the same budget.

## Common failures

| What you see | Likely cause | First thing to try |
| --- | --- | --- |
| Repeats one call | The error does not say what to change | Rewrite the error, then add a repeat check |
| Says it finished, but did not | Nothing checks the result | Add a check in code |
| Wanders off the task | The goal is buried in a long history | Restate the goal, trim old results |
| One bad early step spoils the rest | Errors compound | Check at milestones, not only at the end |

Anthropic also warns about [higher costs and compounding errors](https://www.anthropic.com/research/building-effective-agents), and recommends extensive testing in sandboxed environments with guardrails.

## One agent or several?

The sources disagree, and both sides are worth reading.

**For several.** Anthropic's research system uses a lead agent with parallel subagents. The approach costs more: in [their data](https://www.anthropic.com/research/multi-agent-research-system), agents used about 4 times the tokens of a chat, and multi-agent systems about 15 times. They say the task must be valuable enough to pay for that. They also say work with shared context or many dependencies is a poor fit, and that most coding tasks have fewer parallel parts than research.

**Against.** In a 2025 post, Cognition argued that parallel agents are [fragile](https://cognition.com/blog/dont-build-multi-agents). Actions carry implicit decisions, and agents that cannot see each other's decisions make conflicting ones. Their default is a single-threaded agent with continuous context.

Our reading is that the two views overlap. Splitting up *reading* is fairly safe, because summaries can be merged. Splitting up *writing* is risky, because the choices collide. Start with one agent. Add subagents when a measured limit, such as context size or elapsed time, calls for them.

## Before you ship

- [ ] A single call or a workflow was tried first.
- [ ] Every exit has a named reason, and you log it.
- [ ] Steps, tokens and time all have limits.
- [ ] Tool errors reach the model as readable text.
- [ ] Something other than the model checks the result.
- [ ] You can replay a failed run from its saved messages.

## Next

- Chapter 2: [Tools](02-tools.md)
- Build it: [Minimal agent loop](../recipes/01-minimal-agent-loop/README.md)
- Browse: [Fundamentals](../fundamentals/README.md) and [Harnesses](../harnesses/README.md)
