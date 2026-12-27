"""Minimal tool-calling agent loop. Standard library only.

The model is any callable: model(messages, tool_schemas) -> assistant message
(an OpenAI-style dict with optional "tool_calls"). Tests use a scripted fake.
"""
import ast
import json
import operator

MAX_RESULT_CHARS = 2000


class Tool:
    def __init__(self, name, description, parameters, fn):
        self.name, self.description, self.parameters, self.fn = name, description, parameters, fn

    def schema(self):
        return {"type": "function", "function": {
            "name": self.name, "description": self.description, "parameters": self.parameters}}


def _check_args(tool, args):
    """Tiny validator: required keys present, simple types match."""
    types = {"string": str, "number": (int, float), "integer": int, "boolean": bool}
    props = tool.parameters.get("properties", {})
    for key in tool.parameters.get("required", []):
        if key not in args:
            raise ValueError(f"missing required argument '{key}'")
    for key, value in args.items():
        if key not in props:
            raise ValueError(f"unexpected argument '{key}'")
        want = types.get(props[key].get("type"))
        if want and (not isinstance(value, want) or (want is not bool and isinstance(value, bool))):
            raise ValueError(f"argument '{key}' must be {props[key]['type']}")


def execute_tool_call(tools, call):
    """Run one tool call. Never raises: every failure becomes text for the model."""
    try:
        name = call["function"]["name"]
        tool = tools.get(name)
        if tool is None:
            return f"error: unknown tool '{name}'. Available: {', '.join(sorted(tools))}"
        args = json.loads(call["function"].get("arguments") or "{}")
        if not isinstance(args, dict):
            raise ValueError("arguments must be a JSON object")
        _check_args(tool, args)
        out = str(tool.fn(**args))
        if len(out) > MAX_RESULT_CHARS:  # never cut silently
            return f"{out[:MAX_RESULT_CHARS]}\n[cut: showing {MAX_RESULT_CHARS} of {len(out)} characters]"
        return out
    except json.JSONDecodeError as e:
        return f"error: arguments are not valid JSON ({e.msg})"
    except Exception as e:  # tool bugs and bad input are reported, not fatal
        return f"error: {type(e).__name__}: {e}"


def run_agent(model, tools, task, system="You are a helpful agent.", max_steps=8):
    """Loop until the model answers without tool calls, or max_steps is hit.

    Returns {"answer", "stop_reason", "steps", "messages"}.
    stop_reason: "done" | "max_steps" | "model_error" | "cut_off".
    """
    tools = {t.name: t for t in tools}
    schemas = [t.schema() for t in tools.values()]
    messages = [{"role": "system", "content": system}, {"role": "user", "content": task}]
    for step in range(1, max_steps + 1):
        try:
            reply = {"role": "assistant", **model(messages, schemas)}
            finish = reply.pop("finish_reason", None)  # for us, not part of the history
            calls = reply.get("tool_calls") or []
            ids = [call["id"] for call in calls]
        except Exception as e:
            return {"answer": None, "stop_reason": "model_error", "steps": step,
                    "messages": messages, "error": f"{type(e).__name__}: {e}"}
        if finish == "length":  # half an answer, or half a tool call: use neither
            return {"answer": None, "stop_reason": "cut_off", "steps": step, "messages": messages,
                    "partial": reply.get("content")}
        messages.append(reply)
        if not calls:
            return {"answer": reply.get("content"), "stop_reason": "done",
                    "steps": step, "messages": messages}
        for call_id, call in zip(ids, calls):
            messages.append({"role": "tool", "tool_call_id": call_id,
                             "content": execute_tool_call(tools, call)})
    return {"answer": None, "stop_reason": "max_steps", "steps": max_steps, "messages": messages}


# ---- demo tools (no shell, no network, no file access) ----

_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
        ast.Div: operator.truediv, ast.USub: operator.neg}


def calculate(expression):
    """Evaluate + - * / on numbers only, via the ast module (never eval)."""
    def ev(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](ev(node.left), ev(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](ev(node.operand))
        raise ValueError("only numbers and + - * / are allowed")
    return ev(ast.parse(expression, mode="eval").body)


def demo_tools():
    return [Tool("calculate", "Evaluate an arithmetic expression.",
                 {"type": "object", "properties": {"expression": {"type": "string"}},
                  "required": ["expression"]}, calculate)]


def tool_call(call_id, name, **args):
    return {"id": call_id, "type": "function",
            "function": {"name": name, "arguments": json.dumps(args)}}


def scripted_model(replies):
    """Fake model: returns the given assistant messages in order."""
    it = iter(replies)
    return lambda messages, schemas: next(it)


if __name__ == "__main__":
    demo = scripted_model([
        {"role": "assistant", "content": None, "tool_calls": [tool_call("c1", "calculate", expression="6 * 7")]},
        {"role": "assistant", "content": "6 * 7 = 42."},
    ])
    result = run_agent(demo, demo_tools(), "What is 6 * 7?")
    for m in result["messages"]:
        print(m["role"], "->", m.get("content") or m.get("tool_calls"))
    print("stop_reason:", result["stop_reason"], "steps:", result["steps"])
