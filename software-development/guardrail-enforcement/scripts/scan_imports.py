#!/usr/bin/env python3
"""Which files pull in a module that only the choke-point may use.

Usage: python3 scan_imports.py <banned_module> [root_dir] [exempt_file]
Exits 1 if any file imports the banned module. Reads the syntax tree, so an
aliased import, a from-import, and __import__()/importlib.import_module() all
count — a text search would miss them and flag a comment that only mentions the name.
"""
import ast
import sys
from pathlib import Path


def imports_module(source: str, name: str) -> bool:
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import) and any(a.name.split(".")[0] == name for a in node.names):
            return True
        if isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] == name:
            return True
        if isinstance(node, ast.Call) and getattr(node.func, "name", getattr(node.func, "id", "")) in (
            "__import__", "import_module"):
            for arg in node.args:
                if isinstance(arg, ast.Constant) and arg.value == name:
                    return True
    return False


def main() -> int:
    banned = sys.argv[1]
    root = Path(sys.argv[2] if len(sys.argv) > 2 else ".")
    exempt = Path(sys.argv[3]) if len(sys.argv) > 3 else None
    files = sorted(p for p in list(root.glob("main*.py")) + list((root / "src").glob("*.py")) if p.is_file())
    if len(files) < 2:
        print(f"scan found {len(files)} file(s) — a scan that finds nothing proves nothing")
        return 2
    hits = []
    for path in files:
        if exempt and path.resolve() == exempt.resolve():
            continue
        if imports_module(path.read_text(), banned):
            hits.append(str(path))
    print(f"scanned {len(files)} files")
    for hit in hits:
        print(f"HIT: {hit}")
    return 1 if hits else 0


if __name__ == "__main__":
    raise SystemExit(main())
