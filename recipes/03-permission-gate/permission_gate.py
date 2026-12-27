"""Ask/allow/deny policy in front of tool calls. Standard library only.

The gate sits between the model's tool call and the tool. It looks only at the
tool name and arguments, never at text the model produced or read, so file
content cannot talk its way past it.
"""
import copy
import fnmatch
import json
import os

ALLOW, ASK, DENY = "allow", "ask", "deny"
_RANK = {ALLOW: 0, ASK: 1, DENY: 2}


class Rule:
    """Match a tool name (glob) and an optional predicate over the arguments."""
    def __init__(self, tool, decision, when=None, reason=""):
        self.tool, self.decision, self.when, self.reason = tool, decision, when, reason

    def matches(self, name, args):
        return fnmatch.fnmatchcase(name, self.tool) and (self.when is None or bool(self.when(args)))


class Gate:
    """Strictest matching rule wins (deny > ask > allow). No match means ask.
    Only an approver that returns exactly True approves. Anything else, a missing
    approver, malformed input or a rule that raises is a deny."""
    def __init__(self, rules, approver=None):
        self.rules, self.approver, self.log = rules, approver, []

    def decide(self, name, args):
        hits = [r for r in self.rules if r.matches(name, args)]
        if not hits:
            return ASK, "no rule matched"
        top = max(hits, key=lambda r: _RANK[r.decision])
        return top.decision, top.reason or f"rule for {top.tool}"

    def check(self, name, args):
        """Return (allowed, reason) and record it in the audit log."""
        try:
            if not isinstance(name, str) or not isinstance(args, dict):
                raise TypeError("a call needs a text name and an arguments object")
            decision, reason = self.decide(name, args)
        except Exception as e:
            decision, reason = DENY, f"malformed call: {e}"
        if decision == ASK:
            try:
                # The approver gets a copy, so what it saw is exactly what runs.
                ok = self.approver is not None and self.approver(name, copy.deepcopy(args)) is True
            except Exception:
                ok = False
            decision, reason = (ALLOW, "approved by human") if ok else (DENY, "not approved")
        self.log.append({"tool": name, "args": copy.deepcopy(args), "decision": decision, "reason": reason})
        return decision == ALLOW, reason


def inside(root, path):
    """True if path stays under root after resolving '..' and symlinks."""
    root = os.path.realpath(root)
    full = os.path.realpath(os.path.join(root, path))
    return full == root or full.startswith(root + os.sep)


def make_tools(root):
    root = os.path.realpath(root)
    def read_file(path):
        with open(os.path.join(root, path), encoding="utf-8") as f:
            return f.read()
    def write_file(path, content):
        with open(os.path.join(root, path), "w", encoding="utf-8") as f:
            f.write(content)
        return f"wrote {len(content)} chars"
    def delete_file(path):
        os.remove(os.path.join(root, path))
        return "deleted"
    return root, {"read_file": read_file, "write_file": write_file, "delete_file": delete_file}


def default_policy(root):
    outside = lambda a: not isinstance(a.get("path"), str) or not inside(root, a["path"])
    return [
        Rule("read_file", ALLOW, reason="reads inside the workspace are safe"),
        Rule("read_file", DENY, when=outside, reason="path escapes the workspace"),
        Rule("write_file", ASK, reason="writes need a human"),
        Rule("write_file", DENY, when=outside, reason="path escapes the workspace"),
        Rule("delete_file", DENY, reason="deleting is never allowed"),
    ]


def run_agent(model, gate, tools, task, max_steps=6):
    """Same loop shape as recipe 01, with the gate in front of every call.
    model(messages) -> {"content": str|None, "tool_calls": [{"id","name","arguments":dict}]}"""
    messages = [{"role": "user", "content": task}]
    for _ in range(max_steps):
        reply = model(messages)
        calls = reply.get("tool_calls") or [] if isinstance(reply, dict) else None
        if not isinstance(calls, list) or not all(isinstance(c, dict) for c in calls):
            raise ValueError("malformed model reply")  # nothing from it has run
        messages.append({"role": "assistant", **reply})
        if not calls:
            return reply.get("content"), messages
        for c in calls:
            name, args = c.get("name"), c.get("arguments")
            allowed, reason = gate.check(name, args)
            if not allowed:
                out = f"error: call blocked by policy ({reason})"
            elif name not in tools:
                out = f"error: unknown tool '{name}'"
            else:
                try:
                    out = str(tools[name](**args))
                except Exception as e:
                    out = f"error: {type(e).__name__}: {e}"
            messages.append({"role": "tool", "tool_call_id": c.get("id"), "content": out})
    return None, messages
