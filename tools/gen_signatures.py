#!/usr/bin/env python
"""
Write out, for type checkers, the constructors of models that hold list items.

``typed_init()`` (PEP 681) gives type checkers a model's constructor from its
annotations, but can't express list items, which are passed positionally.  So
each model that holds list items spells out its constructor in an
``if TYPE_CHECKING:`` block, which type checkers use instead, e.g.

    @final
    @typed_init
    class BANKTRANLIST(TranList[STMTTRN]):
        stmttrn: ClassVar = ListAggregate(STMTTRN)

        if TYPE_CHECKING:
            # Written by tools/gen_signatures.py
            def __init__(
                self,
                *items: STMTTRN,
                dtstart: datetime.datetime,
                dtend: datetime.datetime,
            ) -> None: ...

This script writes those blocks from the models' annotations and the type
parameters of their base classes.  Rerun it after adding or changing a model
that holds list items:

    python tools/gen_signatures.py

With ``--check``, it changes nothing, and fails if any block is missing or
stale; ``tests/test_models_annotations.py`` checks the same.
"""

from __future__ import annotations

import argparse
import ast
import datetime
import decimal
import importlib
import inspect
import pkgutil
import shutil
import subprocess
import sys
import types
import typing
from collections.abc import Iterator
from pathlib import Path

import ofxtools.models
from ofxtools.models.base import _NOT_ELEMENTS, Aggregate, _resolve_annotation

COMMENT = "# Written by tools/gen_signatures.py"


def list_holders() -> Iterator[type[Aggregate]]:
    """Models in ofxtools.models that hold list items"""
    for info in pkgutil.walk_packages(
        ofxtools.models.__path__, ofxtools.models.__name__ + "."
    ):
        module = importlib.import_module(info.name)
        for obj in vars(module).values():
            if (
                isinstance(obj, type)
                and issubclass(obj, Aggregate)
                and obj.__module__ == module.__name__
                and (obj.listaggregates or obj.listelements)
            ):
                yield obj


def signature(cls: type[Aggregate], classdef: ast.ClassDef, source: str) -> str:
    """The block declaring cls's constructor, indented for its class body"""
    namespace = vars(sys.modules[cls.__module__])
    params = ["self", f"*items: {_item_type(cls, classdef, source)}"]
    for name, annotation in _fields(cls):
        param = f"{name}: {_render(annotation, namespace, f'{cls.__name__}.{name}')}"
        if not cls.spec[name].required:
            param += " = None"
        params.append(param)
    lines = [
        "if TYPE_CHECKING:",
        f"    {COMMENT}",
        "    def __init__(",
        *(f"        {param}," for param in params),
        "    ) -> None: ...",
    ]
    return "".join(f"    {line}\n" for line in lines)


def _item_type(cls: type, classdef: ast.ClassDef, source: str) -> str:
    """The type parameter of cls's base class, as written"""
    for base in classdef.bases:
        if isinstance(base, ast.Subscript):
            segment = ast.get_source_segment(source, base.slice)
            assert segment is not None
            return " ".join(segment.split())
    raise TypeError(f"{cls.__name__}: base class has no type parameter")


def _fields(cls: type[Aggregate]) -> Iterator[tuple[str, object]]:
    """
    The elements that typed_init() gives type checkers as keyword arguments:
    annotations of the decorated classes in the MRO, bases first
    """
    fields: dict[str, object] = {}
    for base in reversed(cls.__mro__):
        if not base.__dict__.get("_typed_init"):
            continue
        for name, annotation in inspect.get_annotations(base).items():
            if name in _NOT_ELEMENTS:
                continue
            resolved = _resolve_annotation(base, annotation)
            if typing.ClassVar in (resolved, typing.get_origin(resolved)):
                continue
            fields[name] = resolved
    # Cross-check with the elements the model actually has
    expected = set(cls.spec_no_listaggregates) - set(cls.unsupported)
    if set(fields) != expected:
        raise TypeError(
            f"{cls.__name__}: annotations {sorted(fields)} "
            + f"don't match elements {sorted(expected)}"
        )
    yield from fields.items()


def _render(annotation: object, namespace: dict[str, object], where: str) -> str:
    """Spell out an annotation as a type, in names defined in namespace"""
    origin = typing.get_origin(annotation)
    if origin is typing.Annotated:
        # Metadata such as Length() matters only at runtime
        return _render(typing.get_args(annotation)[0], namespace, where)
    if origin in (typing.Union, types.UnionType):
        return " | ".join(
            _render(arg, namespace, where) for arg in typing.get_args(annotation)
        )
    if annotation is type(None):
        return "None"
    if annotation in (str, int, bool):
        return annotation.__name__
    for module in (datetime, decimal):
        if isinstance(annotation, type) and annotation.__module__ == module.__name__:
            name = f"{module.__name__}.{annotation.__name__}"
            _require(module.__name__, module, namespace, where)
            return name
    if origin is typing.Literal:
        # Spelled as its alias, if the module has one
        for name, value in namespace.items():
            if value is annotation and not name.startswith("_"):
                return name
        _require("Literal", typing.Literal, namespace, where)
        values = ", ".join(repr(value) for value in typing.get_args(annotation))
        return f"Literal[{values}]"
    if isinstance(annotation, type) and issubclass(annotation, Aggregate):
        _require(annotation.__name__, annotation, namespace, where)
        return annotation.__name__
    raise TypeError(f"{where}: can't render type {annotation!r}")


def _require(
    name: str, value: object, namespace: dict[str, object], where: str
) -> None:
    if namespace.get(name) is not value:
        raise NameError(f"{where}: import {name} in its module, to spell out its type")


def _existing(classdef: ast.ClassDef) -> ast.If | None:
    """The class's ``if TYPE_CHECKING:`` block declaring __init__, if any"""
    for stmt in classdef.body:
        if (
            isinstance(stmt, ast.If)
            and isinstance(stmt.test, ast.Name)
            and stmt.test.id == "TYPE_CHECKING"
            and any(
                isinstance(s, ast.FunctionDef) and s.name == "__init__"
                for s in stmt.body
            )
        ):
            return stmt
    return None


def _same(existing: ast.If, block: str) -> bool:
    """Whether existing declares the same as block, however formatted"""
    expected = ast.parse(inspect.cleandoc("\n" + block)).body[0]
    return ast.dump(existing) == ast.dump(expected)


def update(check: bool = False) -> list[str]:
    """
    Write any missing or stale blocks, unless check; either way, return the
    names of the models whose blocks were missing or stale.
    """
    stale: list[str] = []
    by_file: dict[Path, list[type[Aggregate]]] = {}
    for cls in list_holders():
        by_file.setdefault(Path(inspect.getfile(cls)), []).append(cls)

    changed: list[Path] = []
    for path, classes in by_file.items():
        source = path.read_text()
        lines = source.splitlines(keepends=True)
        classdefs = {
            node.name: node
            for node in ast.parse(source).body
            if isinstance(node, ast.ClassDef)
        }
        # (first line, last line, text) to replace, 0-based, end exclusive
        edits: list[tuple[int, int, str]] = []
        for cls in classes:
            classdef = classdefs[cls.__name__]
            block = signature(cls, classdef, source)
            existing = _existing(classdef)
            if existing is not None:
                if _same(existing, block):
                    continue
                assert existing.end_lineno is not None
                edits.append((existing.lineno - 1, existing.end_lineno, block))
            else:
                # After the element declarations, or failing that the docstring
                anchors = [s for s in classdef.body if isinstance(s, ast.AnnAssign)]
                anchor = anchors[-1] if anchors else classdef.body[0]
                assert anchor.end_lineno is not None
                edits.append((anchor.end_lineno, anchor.end_lineno, "\n" + block))
            stale.append(cls.__name__)
        if edits and not check:
            for start, end, text in sorted(edits, reverse=True):
                lines[start:end] = [text]
            path.write_text("".join(lines))
            changed.append(path)

    if changed:
        ruff = shutil.which("ruff") or str(Path(sys.executable).parent / "ruff")
        subprocess.run([ruff, "format", "--quiet", *map(str, changed)], check=True)
    return stale


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(__doc__ or "").split("\n\n")[0].strip()
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="change nothing; fail if any signature is missing or stale",
    )
    args = parser.parse_args()
    stale = update(check=args.check)
    if args.check and stale:
        sys.exit(f"Signatures missing or stale: {', '.join(stale)}")
    for name in stale:
        print(f"Wrote {name}")


if __name__ == "__main__":
    main()
