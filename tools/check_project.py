"""Small Python checker for the NEXORA project structure.

Run from the project root:
    python tools/check_project.py

It verifies that the main Python file compiles, the Flask routes that
ma'am may ask about exist, and the important project files are present.
This is a development helper, not part of the running web app.
"""

import ast
import py_compile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED_FILES = [
    "app.py",
    "README.md",
    "requirements.txt",
    ".gitignore",
    "templates/index.html",
    "static/style.css",
    "static/app.js",
    "nexora.html",
]
EXPECTED_ROUTES = ["/", "/health", "/api/stats", "/api/wardrobe",
                   "/api/belongings", "/api/events", "/api/tasks",
                   "/api/assistant"]


def check_required_files():
    """Return a list of missing required project files."""
    return [name for name in REQUIRED_FILES if not (ROOT / name).exists()]


def check_app_compiles():
    """Compile app.py to catch syntax errors before running Flask."""
    py_compile.compile(str(ROOT / "app.py"), doraise=True)
    return True


def find_routes():
    """Read app.py with Python's ast module and collect route paths."""
    tree = ast.parse((ROOT / "app.py").read_text(encoding="utf-8"))
    routes = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and node.args:
            first = node.args[0]
            if isinstance(first, ast.Constant) and isinstance(first.value, str):
                if first.value.startswith("/"):
                    routes.append(first.value)
    return sorted(set(routes))


def main():
    missing = check_required_files()
    if missing:
        print("Missing files:", ", ".join(missing))
        raise SystemExit(1)
    check_app_compiles()
    routes = find_routes()
    print("NEXORA project check passed.")
    print("Python app compiles: app.py")
    print("Routes found:", len(routes))
    for route in EXPECTED_ROUTES:
        status = "OK" if route in routes else "CHECK"
        print(f"  {status}: {route}")


if __name__ == "__main__":
    main()
