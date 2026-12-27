"""
Audit ofxtools' tax 1099 models against the OFX Tax Extension XML schemas.

FDX publishes a new version of the OFX Tax Extension most years, with XML
schemas (``*.xsd``) alongside the PDF spec.  Download them, then point this
script at the folder holding them::

    python tools/audit_tax_schema.py ~/Downloads/OFXTax.v2026.1

It walks the 1099 message set down from its top-level aggregates
(``TAX1099RQ``, ``TAX1099RS`` and ``TAX1099MSGSETV1``), comparing each model
with the schema type its parent uses there, and reports:

* elements the schema has but the model lacks (``*`` marks required ones),
  and elements the model has but the schema doesn't;
* elements out of the schema's order;
* elements that repeat in one but not the other;
* value types that differ (amount, boolean, integer, date, or text);
* where the model is stricter than the schema: an element required in the
  model but optional in the schema, or a shorter maximum length;
* schema choices that no ``optionalMutexes``/``requiredMutexes`` group covers.

Elements required in the schema but optional in the model aren't reported,
since ofxtools is deliberately lenient about those.  The exit status is 1 if
anything is reported.

``--skeleton TYPE[=CLASSNAME]`` prints a draft model class for a schema type,
e.g. for a new form, to finish by hand.
"""

from __future__ import annotations

import argparse
import keyword
import sys
import xml.etree.ElementTree as ET
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path

from ofxtools.models import tax1099
from ofxtools.models.base import Aggregate
from ofxtools.Types import (
    Bool,
    DateTime,
    Decimal,
    Element,
    Integer,
    ListAggregate,
    ListElement,
    OneOf,
    String,
    SubAggregate,
)

XS = "{http://www.w3.org/2001/XMLSchema}"

# Top-level model classes, and the schema elements they correspond to
ROOTS = ("TAX1099RQ", "TAX1099RS", "TAX1099MSGSETV1")

# Differences from the schemas that ofxtools keeps on purpose, by model class
# and element, with the reason.  The audit lists them apart, and they don't
# fail it.
ACCEPTED = {
    ("MSGSETCORE", "VER"): "the main OFX spec makes VER a number (N-5)",
}

# Named simple types whose values aren't text
DECIMAL_TYPES = {"AmountType", "RateType", "DigitalAssetUnitsType"}
INTEGER_TYPES = {"YearType", "CountType"}


@dataclass
class SchemaElement:
    name: str
    type: str  # Type name; "" for an inline simple type
    required: bool
    many: bool
    choice: int | None  # Index of the choice it's an alternative of
    branch: int | None  # Which alternative of that choice
    node: ET.Element


@dataclass
class SimpleType:
    kind: str  # "decimal", "bool", "int", "datetime", "enum" or "str"
    maxlength: int | None
    enum: list[str]


class Schema:
    def __init__(self, folder: Path) -> None:
        self.complex: dict[str, ET.Element] = {}
        self.simple: dict[str, ET.Element] = {}
        self.elements: dict[str, str] = {}  # Global element name -> type
        # Element name -> types it's declared with, anywhere
        self.declared: dict[str, set[str]] = {}
        paths = sorted(folder.glob("*.xsd"))
        if not paths:
            raise SystemExit(f"No *.xsd files in {folder}")
        for path in paths:
            for node in ET.parse(path).getroot():
                name = node.get("name")
                if name is None:
                    continue
                if node.tag == XS + "complexType":
                    self.complex[name] = node
                elif node.tag == XS + "simpleType":
                    self.simple[name] = node
                elif node.tag == XS + "element" and node.get("type"):
                    self.elements[name] = local(node.get("type", ""))
            for node in ET.parse(path).getroot().iter(XS + "element"):
                name, type_ = node.get("name"), node.get("type")
                if name and type_:
                    self.declared.setdefault(name, set()).add(local(type_))

    def flatten(self, type_name: str) -> list[SchemaElement]:
        """A complex type's elements, in order, with inherited ones first"""
        out: list[SchemaElement] = []
        choices = [0]

        def walk(
            node: ET.Element,
            required: bool,
            many: bool,
            choice: int | None,
            branch: int | None,
        ) -> None:
            for child in node:
                tag = child.tag.removeprefix(XS)
                min_ = child.get("minOccurs", "1") != "0"
                max_ = child.get("maxOccurs", "1") != "1"
                if tag == "complexContent":
                    walk(child, required, many, choice, branch)
                elif tag == "extension":
                    out.extend(self.flatten(local(child.get("base", ""))))
                    walk(child, required, many, choice, branch)
                elif tag == "sequence":
                    walk(child, required and min_, many or max_, choice, branch)
                elif tag == "choice":
                    index = choices[0]
                    choices[0] += 1
                    for n, alternative in enumerate(child):
                        wrapper = ET.Element(XS + "sequence")
                        wrapper.append(alternative)
                        walk(wrapper, False, many or max_, index, n)
                elif tag == "element":
                    name = child.get("name") or local(child.get("ref", ""))
                    type_ = local(child.get("type", "")) or self.elements.get(name, "")
                    out.append(
                        SchemaElement(
                            name=name,
                            type=type_,
                            required=required and min_,
                            many=many or max_,
                            choice=choice,
                            branch=branch,
                            node=child,
                        )
                    )

        walk(self.complex[type_name], True, False, None, None)
        return out

    def simple_type(self, element: SchemaElement) -> SimpleType:
        if element.type in DECIMAL_TYPES:
            return SimpleType("decimal", None, [])
        if element.type in INTEGER_TYPES:
            return SimpleType("int", None, [])
        if element.type == "BooleanType":
            return SimpleType("bool", None, [])
        if element.type == "DateTimeType":
            return SimpleType("datetime", None, [])
        node = self.simple.get(element.type)
        if node is None:
            node = element.node.find(XS + "simpleType")
        restriction = node.find(XS + "restriction") if node is not None else None
        if restriction is None:
            return SimpleType("str", None, [])
        maxlength = next(
            (int(f.get("value", "")) for f in restriction if f.tag == XS + "maxLength"),
            None,
        )
        enum = [f.get("value", "") for f in restriction if f.tag == XS + "enumeration"]
        return SimpleType("enum" if enum else "str", maxlength, enum)


def local(qname: str) -> str:
    return qname.rpartition(":")[2]


###############################################################################
# AUDIT
###############################################################################
def model_kind(element: Element[object]) -> str:
    if isinstance(element, Bool):
        return "bool"
    if isinstance(element, DateTime):
        return "datetime"
    if isinstance(element, Decimal):
        return "decimal"
    if isinstance(element, Integer):
        return "int"
    if isinstance(element, OneOf):
        return "enum"
    return "str"


def model_length(element: Element[object]) -> int | None:
    if isinstance(element, String):
        return element.length
    if isinstance(element, Integer):
        return element.length
    return None


def audit_class(
    schema: Schema, cls: type[Aggregate], type_name: str
) -> Iterator[tuple[type[Aggregate], str, str]]:
    """Findings for one model class, then (class, schema type) pairs to visit"""
    elements = schema.flatten(type_name)
    spec = {name.upper(): element for name, element in cls.spec.items()}
    names = [e.name for e in elements]
    findings: list[str] = []

    missing = [
        e.name + ("*" if e.required and e.choice is None else "")
        for e in elements
        if e.name not in spec
    ]
    if missing:
        findings.append("missing: " + ", ".join(missing))
    extra = [name for name in spec if name not in names]
    if extra:
        findings.append("not in schema: " + ", ".join(extra))

    # List items may come in any order; compare the order of the rest
    def single(name: str) -> bool:
        return not isinstance(spec[name], (ListAggregate, ListElement))

    schema_order = [n for n in names if n in spec and single(n)]
    model_order = [n for n in spec if n in names and single(n)]
    if schema_order != model_order:
        findings.append("order differs from the schema's")

    for e in elements:
        element = spec.get(e.name)
        if element is None:
            continue
        repeats = isinstance(element, (ListAggregate, ListElement))
        groomed = repeats != e.many and getattr(cls, "groom") is not Aggregate.groom
        if e.many and not repeats and not groomed:
            findings.append(f"{e.name}: repeats in the schema, not in the model")
        elif repeats and not e.many:
            findings.append(f"{e.name}: repeats in the model, not in the schema")
        if element.required and not e.required:
            findings.append(f"{e.name}: required in the model, optional in the schema")

        if e.type in schema.complex:
            if not isinstance(element, SubAggregate):
                findings.append(
                    f"{e.name}: an aggregate in the schema, not in the model"
                )
                continue
            child = element.aggregate_type
            if issubclass(child, Aggregate):
                yield child, e.type, ""
            continue
        if isinstance(element, SubAggregate):
            findings.append(f"{e.name}: an aggregate in the model, not in the schema")
            continue
        if isinstance(element, ListElement):
            element = element.converter
        simple = schema.simple_type(e)
        kind = model_kind(element)
        if simple.kind != kind and not (simple.kind == "enum" and kind == "str"):
            findings.append(
                f"{e.name}: {simple.kind} in the schema, {kind} in the model"
            )
        length = model_length(element)
        if simple.maxlength and length and length < simple.maxlength:
            findings.append(
                f"{e.name}: maximum length {length} in the model, {simple.maxlength} in the schema"
            )

    # Choices: some exclusion rule should hold an element of each pair of
    # alternatives
    groups = [set(g) for g in (*cls.optionalMutexes, *cls.requiredMutexes)]
    alternatives: dict[int, dict[int, set[str]]] = {}
    for e in elements:
        if e.choice is not None and e.branch is not None and e.name in spec:
            alternatives.setdefault(e.choice, {}).setdefault(e.branch, set()).add(
                e.name.lower()
            )
    for branches in alternatives.values():
        alts = list(branches.values())
        if len(alts) < 2 or all(
            isinstance(spec[n.upper()], ListAggregate) for alt in alts for n in alt
        ):
            # A choice of list items, e.g. TAX1099RS's forms
            continue
        for i, first in enumerate(alts):
            for second in alts[i + 1 :]:
                if not any(group & first and group & second for group in groups):
                    findings.append(
                        "no mutex for the schema choice between "
                        + " and ".join(
                            "/".join(sorted(a)).upper() for a in (first, second)
                        )
                    )

    for finding in findings:
        yield cls, type_name, finding


def audit(schema: Schema) -> tuple[list[str], list[str]]:
    """Findings, and accepted differences"""
    report: list[str] = []
    accepted: list[str] = []
    seen: set[tuple[type[Aggregate], str]] = set()
    todo: list[tuple[type[Aggregate], str]] = []
    for root in ROOTS:
        types = schema.declared.get(root, set())
        if len(types) != 1:
            report.append(
                f"{root}: declared {len(types)} times in the schemas, not once"
            )
            continue
        todo.append((getattr(tax1099, root), types.pop()))
    while todo:
        cls, type_name = todo.pop(0)
        if (cls, type_name) in seen:
            continue
        seen.add((cls, type_name))
        for model, schema_type, finding in audit_class(schema, cls, type_name):
            if not finding:
                todo.append((model, schema_type))
                continue
            line = f"{model.__name__} ({schema_type}): {finding}"
            element = finding.partition(":")[0]
            reason = ACCEPTED.get((model.__name__, element))
            if reason:
                accepted.append(f"{line} - {reason}")
            else:
                report.append(line)
    return report, accepted


###############################################################################
# SKELETON
###############################################################################
def skeleton(schema: Schema, type_name: str, classname: str) -> str:
    """Draft model class source for a schema type"""
    doc = schema.complex[type_name].find(f"{XS}annotation/{XS}documentation")
    docstring = " ".join((doc.text or "").split()) if doc is not None else type_name
    lines: list[str] = []
    items: list[str] = []
    notes: list[str] = []
    for e in schema.flatten(type_name):
        name = e.name.lower()
        if keyword.iskeyword(name):
            notes.append(f"{name} is a Python keyword: rename it in groom()")
        if e.type in schema.complex:
            annotation = e.name
        else:
            simple = schema.simple_type(e)
            annotation = {
                "decimal": "decimal.Decimal",
                "bool": "bool",
                "datetime": "datetime.datetime",
                "int": "int",
            }.get(simple.kind, "str")
            if simple.kind == "enum":
                annotation = "Literal[" + ", ".join(f'"{v}"' for v in simple.enum) + "]"
            elif simple.kind == "int" and e.type == "YearType":
                annotation = "Annotated[int, Length(4)]"
            elif simple.kind == "str" and simple.maxlength:
                annotation = f"Annotated[str, Length({simple.maxlength})]"
        if e.choice is not None:
            notes.append(f"{name} is in a schema choice: add optionalMutexes")
        if e.many:
            if e.type in schema.complex:
                items.append(e.name)
                lines.append(f"    {name}: ClassVar = ListAggregate({e.name})")
            else:
                notes.append(f"{name} repeats: model it as an ElementList, or groom()")
                lines.append(f"    {name}: {annotation}")
            continue
        if e.required and e.choice is None:
            lines.append(f"    {name}: {annotation}")
        elif annotation.startswith("Annotated["):
            inner, rest = annotation.removeprefix("Annotated[").split(", ", 1)
            lines.append(f"    {name}: Annotated[{inner} | None, {rest} = None")
        else:
            lines.append(f"    {name}: {annotation} | None = None")
    base = f"Aggregate[{' | '.join(dict.fromkeys(items))}]" if items else "Aggregate"
    decorators = "@final\n" if items else "@final\n@typed_init\n"
    source = (
        f'{decorators}class {classname}({base}):\n    """{docstring}"""\n\n'
        + "\n".join(lines)
        + "\n"
    )
    if notes:
        source += "".join(f"\n# TODO: {note}" for note in notes) + "\n"
    return source


###############################################################################
# CLI
###############################################################################
def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(__doc__ or "").strip().partition("\n")[0]
    )
    parser.add_argument("schemas", type=Path, help="folder holding the *.xsd files")
    parser.add_argument(
        "--skeleton",
        metavar="TYPE[=CLASSNAME]",
        action="append",
        default=[],
        help="print a draft model class for a schema type (repeatable)",
    )
    args = parser.parse_args(argv)
    schema = Schema(args.schemas)

    if args.skeleton:
        for spec in args.skeleton:
            type_name, _, classname = spec.partition("=")
            if type_name not in schema.complex:
                raise SystemExit(f"No complex type {type_name} in the schemas")
            print(skeleton(schema, type_name, classname or type_name.upper()))
        return 0

    report, accepted = audit(schema)
    print("\n".join(report) if report else "No differences found.")
    if accepted:
        print("\nAccepted differences:\n" + "\n".join(accepted))
    return 1 if report else 0


if __name__ == "__main__":
    sys.exit(main())
