"""Stubs of a Python reference, built with `ast`: no LLM, and always the right signatures.

Every function, class and method keeps its decorators, signature and
docstring; each body becomes `pass`. Imports stay, and module-level names an
annotation uses; everything else, including `if __name__ == "__main__":`, goes.
A leading PEP 723 block stays, so the stub runs with `uv run` like the
reference.
"""

import ast
import re
import tomllib

SCRIPT_BLOCK = re.compile(r"\A(# /// script\n(?:#.*\n)*?# ///\n)")
DEFS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)


def python_stub(source: str) -> str | None:
    """The stub of `source`, or None when it does not parse."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return None
    needed = _annotation_names(tree)
    body = [node for node in tree.body if _keep(node, needed)]
    docstring = _docstring(tree.body)
    tree.body = [*([docstring] if docstring else []), *(_stub(node) for node in body)]
    block = SCRIPT_BLOCK.match(source)
    return (block[1] if block else "") + ast.unparse(tree) + "\n"


def _keep(node: ast.stmt, needed: set[str]) -> bool:
    if isinstance(node, (ast.Import, ast.ImportFrom, *DEFS)):
        return True
    if isinstance(node, ast.TypeAlias):
        return isinstance(node.name, ast.Name) and node.name.id in needed
    targets = node.targets if isinstance(node, ast.Assign) else []
    if isinstance(node, ast.AnnAssign):
        targets = [node.target]
    return any(isinstance(t, ast.Name) and t.id in needed for t in targets)


def _stub(node: ast.stmt) -> ast.stmt:
    """A def with its body emptied; a class with its methods stubbed."""
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        node.body = [n for n in (_docstring(node.body), ast.Pass()) if n is not None]
    elif isinstance(node, ast.ClassDef):
        kept = [_stub(n) for n in node.body if isinstance(n, (*DEFS, ast.AnnAssign))]
        node.body = [n for n in (_docstring(node.body), *kept) if n is not None] or [ast.Pass()]
    return node


def _docstring(body: list[ast.stmt]) -> ast.stmt | None:
    first = body[0] if body else None
    if (
        isinstance(first, ast.Expr)
        and isinstance(first.value, ast.Constant)
        and isinstance(first.value.value, str)
    ):
        return first
    return None


def _annotation_names(tree: ast.Module) -> set[str]:
    """Names used in any annotation, default or decorator of a def or class."""
    names: set[str] = set()
    for node in ast.walk(tree):
        parts: list[ast.AST | None] = []
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            args = node.args
            every = [*args.posonlyargs, *args.args, *args.kwonlyargs, args.vararg, args.kwarg]
            parts = [a.annotation for a in every if a is not None]
            parts += [node.returns, *args.defaults, *args.kw_defaults, *node.decorator_list]
        elif isinstance(node, ast.ClassDef):
            parts = [*node.bases, *node.decorator_list]
        elif isinstance(node, ast.AnnAssign):
            parts = [node.annotation]
        for part in parts:
            if part is not None:
                names |= {n.id for n in ast.walk(part) if isinstance(n, ast.Name)}
    return names


def script_dependencies(source: str) -> list[str]:
    """The `dependencies` of `source`'s leading PEP 723 block; none without one."""
    block = SCRIPT_BLOCK.match(source)
    if not block:
        return []
    toml = "".join(line[2:] + "\n" for line in block[1].splitlines()[1:-1])
    try:
        found = tomllib.loads(toml).get("dependencies", [])
    except tomllib.TOMLDecodeError:
        return []
    return [d for d in found if isinstance(d, str)] if isinstance(found, list) else []
