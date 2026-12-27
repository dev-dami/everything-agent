# 4. Permissions and safety

An agent reads text and takes actions. If an attacker can write some of that text, they can try to choose the actions. This chapter is about limiting what happens when they succeed.

## Start with the threat

OWASP defines [indirect prompt injection](https://genai.owasp.org/llmrisk/llm01-prompt-injection/) as external content, such as a website or file, that changes the model's behavior when the model reads it. The same page says that retrieval and fine-tuning do not fully fix it.

Simon Willison describes the dangerous combination as [the lethal trifecta](https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/):

1. Access to private data.
2. Exposure to untrusted content.
3. A way to communicate externally.

With all three, an attacker's text can make the agent fetch private data and send it out. The third part is easy to miss. An API call, an image load or a link the user clicks can all carry data out.

Check the whole session, not each tool on its own. An inbox reader alone has the first two parts. Add a harmless-looking URL fetcher and you have all three.

## Do not rely on detection

A 2025 study tested [12 published defenses against jailbreaks and prompt injection](https://arxiv.org/abs/2510.09023) with attackers who adapted to each one. Most fell to attack success rates above 90%, although most had originally reported rates near zero.

Our opinion: use classifiers and warning prompts to reduce noise. Never make one the only thing between untrusted text and a harmful action.

## Remove a capability first

The strongest fix is to break the trifecta. The paper [Design Patterns for Securing LLM Agents against Prompt Injections](https://arxiv.org/abs/2506.08837) proposes patterns that limit what an agent can do. Three examples, as [summarized by Willison](https://simonwillison.net/2025/Jun/13/prompt-injection-design-patterns/):

| Pattern | Idea | What you give up |
|---|---|---|
| Action-selector | The model picks an action but never sees the result | Multi-step reasoning over results |
| Plan-then-execute | Tool calls are fixed before untrusted content is read | Changing the plan after reading |
| Dual LLM | A quarantined model reads the content; a privileged one acts without seeing it | Simplicity |

These are not complete shields. With plan-then-execute, injected text can still corrupt the body of an email, but not its recipient.

## Put a gate in front of every tool call

The gate must be ordinary code outside the model. It should decide from the tool name and arguments, not from the model's explanation.

```python
def execute(call):
    decision = policy(call.name, call.args)   # "allow", "ask" or "deny"
    if decision == "ask":
        decision = "allow" if human_approves(call) else "deny"
    log(call, decision)
    if decision != "allow":
        return "error: blocked by policy"
    return tools[call.name](**call.args)
```

Useful defaults:

- **Strictest rule wins.** Deny beats ask, and ask beats allow.
- **Unknown calls ask.** If nobody can answer, deny.
- **Check resolved values.** Resolve `..` and symlinks before you compare paths. Check the final host after redirects.
- **Return the refusal to the model.**

Rules on shell strings are weak, because one command can be written many ways. Prefer narrow tools, or run the shell in a sandbox and control its files and network there.

## Spend human attention carefully

OWASP recommends [human approval for high-risk actions](https://genai.owasp.org/llmrisk/llm01-prompt-injection/). Our opinion is that approval fails when it is frequent, because people stop reading. One split:

| Action | Default |
|---|---|
| Read inside the workspace | Allow |
| Change something you can undo | Allow and log, or ask |
| Send, pay, publish or delete | Ask |
| Read credentials, change the policy itself | Deny |

Show the exact action: the recipient, the amount, the diff. Do not show only the model's summary, since injected text can shape it. If the arguments change after approval, ask again.

## Limit the damage

Assume the gate will miss something.

- **Credentials.** Give the agent its own, with the least access the task needs. OWASP also advises keeping privileged functions in code rather than handing them to the model. Keep secrets out of the context window.
- **Isolation.** Run generated code in a sandbox. Choices include containers, virtual machines and application kernels. [gVisor](https://gvisor.dev/docs/), for example, moves system interfaces into a per-sandbox kernel to lower the risk of a container escape.
- **Network.** Block outbound traffic by default and allow named hosts. A sandbox with open internet access can still leak every file you mounted. An allowed host that accepts uploads is also a way out.

gVisor's own documentation says [a sandbox is not a substitute for a secure architecture](https://gvisor.dev/docs/architecture_guide/security/).

## Common failures

- The agent can edit the file that holds its own policy.
- A subagent gets wider permissions than its parent.
- Injected text is saved to memory and returns in a later, trusted-looking session.
- The gate covers built-in tools but not tools from a newly added server.
- The log records what was allowed but not what was refused.

## Before you ship

- List every tool under the three trifecta headings. If all three are filled, remove one or add a hard control.
- Plant an instruction in a file or page the agent reads. Confirm that the action is blocked even when the model obeys.
- Turn off the approver. Confirm that risky calls fail closed.

## Go further

- Resources: [Agent Security](../security/README.md) and [Infrastructure](../infrastructure/README.md)
- Recipe: [Permission gate](../recipes/03-permission-gate/README.md)
- Next chapter: [Evaluation](05-evaluation.md)
