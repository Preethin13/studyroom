"""Run a short Python snippet for the 6.0001 sandbox."""

import ast
import resource
import subprocess
import sys
import tempfile
from pathlib import Path

BLOCKED = {"os", "subprocess", "socket", "shutil", "pathlib", "sys", "requests", "ctypes",
           "importlib", "builtins", "multiprocessing", "threading", "signal", "http", "urllib"}
BLOCKED_NAMES = {"open", "exec", "eval", "compile", "__import__", "globals", "locals", "vars",
                 "breakpoint", "input", "getattr", "setattr", "delattr"}


def _limits():
    """Applied in the child: 2s CPU, 256MB file size cap is moot, 5 MB output files, few processes."""
    resource.setrlimit(resource.RLIMIT_CPU, (2, 2))
    resource.setrlimit(resource.RLIMIT_FSIZE, (1_000_000, 1_000_000))
    try:
        resource.setrlimit(resource.RLIMIT_NPROC, (0, 0))
    except (ValueError, OSError):
        pass


def check_code(code):
    """Return a refusal message for risky code, else None. Defence in depth, not a security boundary."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return None  # let the interpreter report the syntax error
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names = [alias.name.split(".")[0] for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            names = [(node.module or "").split(".")[0]]
        else:
            names = []
        for name in names:
            if name in BLOCKED:
                return f"This sandbox does not import {name}."
        if isinstance(node, ast.Name) and node.id in BLOCKED_NAMES:
            return f"This sandbox does not allow {node.id}."
        if isinstance(node, ast.Attribute) and node.attr.startswith("__") and node.attr.endswith("__"):
            return "This sandbox does not allow double-underscore attributes."
    return None


def run_python(code):
    code = code or ""
    if len(code) > 4000:
        return {"ok": False, "output": "Keep the snippet under 4000 characters."}
    refusal = check_code(code)
    if refusal:
        return {"ok": False, "output": refusal}
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "snippet.py"
        path.write_text(code)
        try:
            result = subprocess.run(
                [sys.executable, "-I", str(path)],
                capture_output=True,
                text=True,
                timeout=2,
                cwd=folder,
                env={},
                preexec_fn=_limits,
            )
        except subprocess.TimeoutExpired:
            return {"ok": False, "output": "Stopped after 2 seconds."}
    output = (result.stdout + result.stderr).strip()
    if len(output) > 2000:
        output = output[:2000] + "…"
    return {"ok": result.returncode == 0, "output": output or "(no output)"}


def review_python(filename, code):
    notes = []
    if "def " not in code and "class " not in code:
        notes.append("The style guide asks for a function or a clear block. This file has neither yet.")
    if "#" not in code and '"""' not in code:
        notes.append("Problem set 1 says to include comments so a reader can follow the code.")
    ran = run_python(code)
    notes.append("Run result: " + ran["output"])
    return {"filename": filename or "snippet.py", "notes": notes, "ok": ran["ok"]}
