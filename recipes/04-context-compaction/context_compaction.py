"""Summarise old turns at a token budget, keeping tool call/result pairs intact.

Messages use the OpenAI chat shape: assistant messages may carry "tool_calls"
(each with an "id"), and each call is answered by a {"role": "tool",
"tool_call_id": ...} message. Standard library only.
"""
import json

SUMMARY_PREFIX = "[Summary of earlier conversation]\n"


def count_tokens(message):
    """Rough estimate: about 4 characters per token. Swap in a real tokenizer."""
    return (len(json.dumps(message, ensure_ascii=False)) + 3) // 4


def group_units(messages):
    """Split into atomic units. An assistant message with tool calls and all of
    its tool results form ONE unit, so they are kept or dropped together.
    Raises ValueError on a broken pair."""
    units, i = [], 0
    while i < len(messages):
        m = messages[i]
        if m["role"] == "tool":
            raise ValueError(f"tool result {m.get('tool_call_id')!r} has no preceding tool call")
        unit = [m]
        i += 1
        if m["role"] == "assistant" and m.get("tool_calls"):
            want = {c["id"] for c in m["tool_calls"]}
            while want and i < len(messages) and messages[i]["role"] == "tool":
                tid = messages[i].get("tool_call_id")
                if tid not in want:
                    raise ValueError(f"unexpected tool result {tid!r}")
                want.discard(tid)
                unit.append(messages[i])
                i += 1
            if want:
                raise ValueError(f"tool calls without results: {sorted(want)}")
        units.append(unit)
    return units


def render(units):
    lines = []
    for unit in units:
        for m in unit:
            if m["role"] == "tool":
                lines.append(f"tool result: {m['content']}")
            else:
                if m.get("content"):
                    lines.append(f"{m['role']}: {m['content']}")
                for c in m.get("tool_calls") or []:
                    lines.append(f"assistant called {c['function']['name']}({c['function']['arguments']})")
    return "\n".join(lines)


def extractive_summary(text, width=100):
    """No-model fallback: first `width` characters of every line. Lossy but offline."""
    return "\n".join(l if len(l) <= width else l[:width - 3] + "..." for l in text.splitlines())


def compact(messages, budget, summarize=extractive_summary, count=count_tokens, summary_tokens=None):
    """Return (new_messages, changed). Leading system messages are always kept.
    The newest units are kept whole while they fit; everything older becomes one
    summary message. The newest unit is always kept, even if it alone is over budget."""
    n_head = 0
    while n_head < len(messages) and messages[n_head]["role"] == "system":
        n_head += 1
    head, units = messages[:n_head], group_units(messages[n_head:])
    cost = lambda unit: sum(count(m) for m in unit)
    if sum(count(m) for m in head) + sum(cost(u) for u in units) <= budget:
        return list(messages), False

    cap = summary_tokens or max(budget // 5, 40)
    used = sum(count(m) for m in head) + cap
    keep = []
    for unit in reversed(units):
        if keep and used + cost(unit) > budget:
            break
        keep.insert(0, unit)
        used += cost(unit)
    dropped = units[:len(units) - len(keep)]
    if not dropped:
        return list(messages), False

    text = summarize(render(dropped))
    summary = {"role": "user", "content": SUMMARY_PREFIX + text}
    while text and count(summary) > cap:  # measured, because quotes and newlines cost extra
        text = text[: len(text) * 9 // 10]
        summary["content"] = SUMMARY_PREFIX + text
    return head + [summary] + [m for u in keep for m in u], True


def check_pairs(messages):
    """True if every tool call has its result and every result has its call."""
    try:
        group_units([m for m in messages if m["role"] != "system"])
        return True
    except ValueError:
        return False


if __name__ == "__main__":
    def turn(i):
        cid = f"c{i}"
        return [{"role": "user", "content": f"question {i}: " + "x" * 200},
                {"role": "assistant", "content": None, "tool_calls": [
                    {"id": cid, "type": "function", "function": {"name": "lookup", "arguments": f'{{"q": {i}}}'}}]},
                {"role": "tool", "tool_call_id": cid, "content": f"result {i}: " + "y" * 200},
                {"role": "assistant", "content": f"answer {i}"}]
    history = [{"role": "system", "content": "You are an agent."}] + [m for i in range(10) for m in turn(i)]
    out, changed = compact(history, budget=1000)
    print("before:", len(history), "messages,", sum(map(count_tokens, history)), "tokens")
    print("after: ", len(out), "messages,", sum(map(count_tokens, out)), "tokens, changed:", changed)
    print("pairs intact:", check_pairs(out))
    print(out[1]["content"][:300])
