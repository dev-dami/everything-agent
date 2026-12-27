# 2. Tools

Tools are how an agent reads and changes the world. The model sees only a name, a description, a schema and whatever comes back. Treat those four things as an interface for a reader who cannot ask you questions.

## Design around tasks, not endpoints

Wrapping every API endpoint is a tempting start. Anthropic lists it as a [common error](https://www.anthropic.com/research/writing-tools-for-agents): more tools do not always give better results, and overlapping tools distract the agent. Their examples replace `list_users`, `list_events` and `create_event` with one `schedule_event`, and replace `read_logs` with a `search_logs` that returns only the relevant lines.

OpenAI's guide gives similar advice: [combine functions that are always called in sequence](https://developers.openai.com/api/docs/guides/function-calling).

There is a limit to this. A tool with a `mode` argument and ten behaviours is several tools in disguise. In our opinion, you should split a tool when its parts need different permissions. Keep reading apart from writing, so that one can run freely while the other asks first.

## How many tools?

OpenAI suggests [fewer than 20 functions](https://developers.openai.com/api/docs/guides/function-calling) at the start of a turn, and calls that a soft suggestion. Definitions also cost money: in their API they count against the context limit and are billed as input tokens.

If you need more, you can:

- **Group by prefix**, such as `jira_search` and `asana_search`. Anthropic found that prefix and suffix naming [affect results differently by model](https://www.anthropic.com/research/writing-tools-for-agents), so test it.
- **Load on demand.** Some APIs let the model search for tools and load only what it needs. This adds a step, and the model can miss a tool that is poorly described.
- **Give each job its own set.** A support agent does not need deployment tools.

## Write the definition

```json
{
  "name": "orders_search",
  "description": "Find one customer's orders by status. Returns up to 20, newest first. Use orders_get for line items. Does not include cancelled orders.",
  "parameters": {
    "type": "object",
    "properties": {
      "customer_id": {"type": "string", "description": "Looks like cus_123. Get it from customers_search."},
      "status": {"type": "string", "enum": ["open", "shipped", "returned"]}
    },
    "required": ["customer_id", "status"],
    "additionalProperties": false
  }
}
```

- **Name parameters plainly.** Use [`user_id` rather than `user`](https://www.anthropic.com/research/writing-tools-for-agents).
- **Make bad calls impossible.** Use enums and structure. OpenAI's example of a bad design is [`toggle_light(on: bool, off: bool)`](https://developers.openai.com/api/docs/guides/function-calling), which allows contradictory input.
- **Say what the tool does not do**, and which tool to use instead.
- **Use strict schemas where available.** They make the arguments match the schema. They do not make the values right, so you still have to check that the customer exists and that the caller may see it.

OpenAI's [intern test](https://developers.openai.com/api/docs/guides/function-calling) is a good review step: could a person use this tool correctly with only what you gave the model?

## Return less, and make it readable

Every result takes up context that later steps also need.

- Put defaults on page size, and offer filters.
- Prefer names to opaque IDs. Anthropic found that replacing UUIDs with meaningful names [reduced hallucinations](https://www.anthropic.com/research/writing-tools-for-agents) in retrieval tasks. Keep an ID when a later call needs it.
- When you cut a result, say so and say how to get the rest: `Showing 20 of 340. Pass page=2 for more, or narrow the query.`
- Never cut silently. The model will treat a partial list as the full one.

## Errors are instructions

The [MCP specification](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) separates two kinds of error. Protocol errors, such as an unknown tool, are problems the model is less likely to be able to fix. Tool execution errors, such as a date in the past, come back in the result with `isError: true`, and clients should pass them to the model so it can correct itself.

The split is useful even without MCP:

```text
Bad:   Error 422
Good:  start_date must be in the future. You sent 2026-01-05; today is 2026-03-02.
```

Say what was wrong, what is allowed and whether a retry can help. Keep stack traces and secrets in your logs.

## Retries and side effects

A timeout does not tell you whether the action happened. If the agent retries `send_invoice`, a customer may be billed twice. For any tool that writes:

- Create an idempotency key in your code for each intended action, and reuse it on retry.
- Return the resulting state, not just "ok".
- Offer a way to check, such as `invoice_status`.

Models may also request [several calls in one turn](https://developers.openai.com/api/docs/guides/function-calling). Run reads in parallel if you like. Run writes in order unless you know they are independent.

## Tools are a trust boundary

The MCP specification says clients [must treat tool annotations as untrusted](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) unless they come from a trusted server. A label that says "read only" is a claim, not a control. The specification also requires servers to validate inputs, enforce access control, limit call rates and sanitise outputs. Results can carry hostile text too; [chapter 4](04-permissions-and-safety.md) covers that.

## Improve tools with evidence

Read transcripts before rewriting anything. Anthropic's guide suggests what to [look for](https://www.anthropic.com/research/writing-tools-for-agents): many redundant calls may mean the paging or size limits are wrong, and many invalid-parameter errors may mean the description needs work. Keep some test tasks aside so that you do not tune to the ones you have already seen.

## Next

- Chapter 3: [Context](03-context.md)
- Build it: [MCP server](../recipes/02-mcp-server/README.md)
- Browse: [Protocols](../protocols/README.md) and [Fundamentals](../fundamentals/README.md)
