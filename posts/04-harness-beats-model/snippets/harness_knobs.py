"""Which arguments of a small harness are the model, which the task, and which the harness?

Post 24 builds a minimal harness, and its function run() starts it. This script reads the source code of run()
without running it, and sorts its parameters into three groups. Look at how long the third group is: one name is
the model, one is the task, and everything else is harness.
"""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "posts" / "24-build-minimal-harness" / "snippets" / "project" / "minimal-harness" / "src" / "minimal_harness" / "harness.py"


def run_parameters(source=SOURCE):
    # ast turns the source text into a tree that we can search, so nothing of the harness is executed
    tree = ast.parse(source.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "run":
            args = node.args
            return [a.arg for a in args.args] + [a.arg for a in args.kwonlyargs]
    raise LookupError("no run() in " + str(source))


def split(params):
    model = [p for p in params if p == "model"]
    task = [p for p in params if p == "task"]
    harness = [p for p in params if p not in ("model", "task")]
    return model, task, harness


if __name__ == "__main__":
    params = run_parameters()
    model, task, harness = split(params)
    print(f"run() takes {len(params)} parameters")
    print(f"the model:   {', '.join(model)}")
    print(f"the task:    {', '.join(task)}")
    print(f"the harness: {', '.join(harness)} ({len(harness)})")
