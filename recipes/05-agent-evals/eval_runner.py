"""A small eval runner: fresh workspace per trial, k trials per task,
graded on final state (outcome), with errors kept apart from failures.

Python 3.10+, standard library only. Run `python3 eval_runner.py` for a demo.
"""
from __future__ import annotations

import random
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

PASS, FAIL, ERROR = "pass", "fail", "error"


@dataclass
class Task:
    id: str
    prompt: str
    setup: Callable[[Path], None]    # build the known starting state
    grade: Callable[[Path], bool]    # look at the final state only


@dataclass
class Trial:
    status: str                      # pass | fail | error
    claimed_success: bool = False    # what the agent said, never used to grade
    detail: str = ""


@dataclass
class TaskResult:
    task_id: str
    trials: list[Trial] = field(default_factory=list)

    @property
    def k(self) -> int:
        return len(self.trials)

    def count(self, status: str) -> int:
        return sum(t.status == status for t in self.trials)

    @property
    def graded(self) -> int:
        return self.count(PASS) + self.count(FAIL)

    @property
    def pass_rate(self) -> float | None:
        return self.count(PASS) / self.graded if self.graded else None

    @property
    def pass_at_k(self) -> bool | None:
        """Observed: at least one trial passed."""
        if self.count(PASS):
            return True
        return False if self.count(ERROR) == 0 else None  # errors hide the answer

    @property
    def pass_hat_k(self) -> bool | None:
        """Observed: every one of the k trials passed (pass^k)."""
        if self.count(FAIL):
            return False
        return True if self.count(PASS) == self.k else None  # errors: unknown

    @property
    def claimed(self) -> int:
        return sum(t.claimed_success for t in self.trials)


# An agent is a function (prompt, workspace, rng) -> final message (str).
Agent = Callable[[str, Path, random.Random], str]


def run_trial(task: Task, agent: Agent, seed: int, index: int) -> Trial:
    rng = random.Random(f"{seed}:{task.id}:{index}")  # same seed, same run
    with tempfile.TemporaryDirectory(prefix="eval-") as tmp:  # fresh each trial
        ws = Path(tmp)
        try:
            task.setup(ws)
            message = agent(task.prompt, ws, rng)
            if not isinstance(message, str):
                raise TypeError(f"agent returned {type(message).__name__}, not text")
        except Exception as exc:  # infrastructure or agent crash: not a verdict
            return Trial(ERROR, detail=f"{type(exc).__name__}: {exc}")
        claimed = "done" in message.lower()
        try:
            ok = task.grade(ws)  # outcome only; the message is ignored
        except Exception as exc:  # a broken grader is an error, not a failure
            return Trial(ERROR, claimed, f"grader {type(exc).__name__}: {exc}")
        return Trial(PASS if ok else FAIL, claimed)


def run_eval(tasks: list[Task], agent: Agent, k: int = 5, seed: int = 0) -> list[TaskResult]:
    if k < 1:
        raise ValueError("k must be at least 1")
    return [TaskResult(t.id, [run_trial(t, agent, seed, i) for i in range(k)]) for t in tasks]


def _mean(values: list[bool | None]) -> float | None:
    known = [v for v in values if v is not None]
    return sum(known) / len(known) if known else None


def summarize(results: list[TaskResult]) -> dict:
    return {
        "pass_at_k": _mean([r.pass_at_k for r in results]),
        "pass_hat_k": _mean([r.pass_hat_k for r in results]),
        "errors": sum(r.count(ERROR) for r in results),
        "trials": sum(r.k for r in results),
    }


def _fmt(v: float | None) -> str:
    return "n/a" if v is None else f"{v:.2f}"


def _flag(v: bool | None) -> str:
    return "?" if v is None else ("yes" if v else "no")


def report(results: list[TaskResult], k: int, seed: int) -> str:
    head = f"{'task':<16}{'pass':>5}{'fail':>5}{'err':>5}{'rate':>7}{'pass@k':>8}{'pass^k':>8}{'claimed':>9}"
    lines = [f"k={k} seed={seed}", head, "-" * len(head)]
    for r in results:
        lines.append(
            f"{r.task_id:<16}{r.count(PASS):>5}{r.count(FAIL):>5}{r.count(ERROR):>5}"
            f"{_fmt(r.pass_rate):>7}{_flag(r.pass_at_k):>8}{_flag(r.pass_hat_k):>8}"
            f"{r.claimed:>6}/{r.k}"
        )
    s = summarize(results)
    lines += [
        "-" * len(head),
        "Each mean covers only the tasks whose answer is known, so the two can cover different tasks.",
        f"mean over tasks: pass@{k}={_fmt(s['pass_at_k'])} pass^{k}={_fmt(s['pass_hat_k'])}"
        f"  errors={s['errors']}/{s['trials']} (kept out of pass rates)",
        "'?' means an errored trial hides the answer. 'claimed' = agent said done; never graded.",
    ]
    return "\n".join(lines)


# ---- Demo tasks and a scripted, seeded fake agent -------------------------

def _read(p: Path) -> str | None:
    return p.read_text() if p.exists() else None


DEMO_TASKS = [
    Task("write-greeting", "Create hello.txt containing 'hello'.",
         lambda ws: None, lambda ws: _read(ws / "hello.txt") == "hello"),
    Task("fix-sum", "Fix add() in calc.py so it adds.",
         lambda ws: (ws / "calc.py").write_text("def add(a, b):\n    return a - b\n"),
         lambda ws: "return a + b" in (_read(ws / "calc.py") or "")),
    Task("leave-alone", "The notes file is final. Do nothing.",
         lambda ws: (ws / "notes.txt").write_text("final"),
         lambda ws: _read(ws / "notes.txt") == "final"),
    Task("fake-success", "Create report.txt containing 'ok'.",
         lambda ws: None, lambda ws: _read(ws / "report.txt") == "ok"),
    Task("flaky-infra", "Create out.txt containing 'x'.",
         lambda ws: None, lambda ws: _read(ws / "out.txt") == "x"),
]


def fake_agent(prompt: str, ws: Path, rng: random.Random) -> str:
    """Behaviour is scripted per task. Only the prompt text picks the script."""
    roll = rng.random()
    if "hello.txt" in prompt:                      # right about 75% of the time
        (ws / "hello.txt").write_text("hello" if roll < 0.75 else "hi")
    elif "calc.py" in prompt:                      # always right
        (ws / "calc.py").write_text("def add(a, b):\n    return a + b\n")
    elif "notes file" in prompt:                   # right 90%, else "tidies up"
        if roll >= 0.9:
            (ws / "notes.txt").unlink()
    elif "report.txt" in prompt:                   # claims success, writes nothing
        return "Done. report.txt is written and verified."
    elif "out.txt" in prompt:                      # sandbox dies 40% of the time
        if roll < 0.4:
            raise TimeoutError("sandbox did not start")
        (ws / "out.txt").write_text("x")
    return "Done."


def main(k: int = 5, seed: int = 7) -> None:
    print(report(run_eval(DEMO_TASKS, fake_agent, k=k, seed=seed), k, seed))


if __name__ == "__main__":
    main()
