# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SPIKE-QUALITY-GATE — event data quality report wire schema validation
"""Validate a report's bytes against the byte-hosted ``event_data_quality.report.v1`` schema.

The schema refers to one external resource, the claims part of the EVIDENCE-MANIFEST-TOOLKIT
manifest schema. This repository's Python range cannot install that package, so it carries one
copy of the manifest schema, taken from the toolkit's main ``079b476``. Both files are pinned by
SHA-256 and checked before use. The report schema names the manifest by that schema's own
``$id``, ``urn:gotm:schema:evidence_manifest_toolkit.manifest.v1``; the registry binds exactly that
identifier to the pinned copy and holds nothing else, so every reference resolves offline and an
unknown one is refused, never fetched.

Every refusal is an authored, stable message located by an RFC 6901 pointer: a parse failure or
a bound overrun is one issue at the root, and a schema failure names its keyword and its location in
the pinned schema. No interpreter or library text reaches the caller, and validation never raises
for any input.

A valid report is structurally admissible only. Acceptance of its measurements, policy and claims
needs the quality gate's domain checks, which this module does not perform.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final, NoReturn, TextIO, cast

from jsonschema import Draft202012Validator, ValidationError
from referencing import Registry
from referencing.jsonschema import DRAFT202012, Schema

REPORT_SCHEMA_ID: Final = "event_data_quality.report.v1"
REPORT_SCHEMA_SHA256: Final = "98ad9540d0997eb0a38ea5b27a67d5310990d361e1a4c94c3f97862b19cf10ca"
MANIFEST_SCHEMA_URI: Final = "urn:gotm:schema:evidence_manifest_toolkit.manifest.v1"
MANIFEST_SCHEMA_SHA256: Final = "06028ae6f76b8be9ef313827ed384bb9412e75b04fb33365d572c7e784282f9d"
ROOT: Final = Path(__file__).resolve().parents[1]
REPORT_SCHEMA_RELATIVE: Final = Path("schemas") / f"{REPORT_SCHEMA_ID}.schema.json"
MANIFEST_SCHEMA_RELATIVE: Final = (
    Path("schemas") / "vendor" / "evidence_manifest_toolkit.manifest.v1.schema.json"
)
REPORT_SCHEMA_PATH: Final = ROOT / REPORT_SCHEMA_RELATIVE
MANIFEST_SCHEMA_PATH: Final = ROOT / MANIFEST_SCHEMA_RELATIVE
MAX_REPORT_BYTES: Final = 4_194_304
MAX_REPORT_DEPTH: Final = 64
SAFE_INTEGER: Final = 2**53 - 1
EXIT_VALID: Final = 0
EXIT_INVALID: Final = 1
EXIT_USAGE: Final = 2
EXIT_UNAVAILABLE: Final = 3


@dataclass(frozen=True, slots=True)
class SchemaIssue:
    """One located reason a report is not admissible.

    Attributes
    ----------
    pointer : str
        RFC 6901 pointer into the report; empty for the whole document.
    keyword : str
        The failing JSON Schema keyword, or ``json`` and ``limit`` for refusals before validation.
    message : str
        A short description of the failure.
    """

    pointer: str
    keyword: str
    message: str


class SchemaUnavailableError(Exception):
    """A pinned schema file is missing or its bytes differ from the pinned digest."""


class _RepeatedMemberError(ValueError):
    """An object member name repeats."""


class _ConstantError(ValueError):
    """The input uses NaN or Infinity."""


class _IntegerRangeError(ValueError):
    """An integer lies outside the IEEE 754 safe range."""


class _NumberRangeError(ValueError):
    """A number lies outside the binary64 range."""


class _Parser(argparse.ArgumentParser):
    """An argument parser that reports a usage error instead of exiting."""

    def error(self, message: str) -> NoReturn:
        """Raise the usage error so that the caller chooses the exit status.

        Parameters
        ----------
        message : str
            The parser's description of the error.

        Raises
        ------
        argparse.ArgumentError
            Always.
        """
        raise argparse.ArgumentError(None, message)


def _pointer(tokens: Iterable[str | int]) -> str:
    """Encode a path of keys and indices as an RFC 6901 pointer.

    Parameters
    ----------
    tokens : Iterable[str | int]
        The path from the document root.

    Returns
    -------
    str
        The pointer, empty for the root.
    """
    return "".join("/" + str(token).replace("~", "~0").replace("/", "~1") for token in tokens)


def pinned_bytes(path: Path, digest: str) -> bytes:
    """Read a pinned schema file and check its SHA-256.

    Parameters
    ----------
    path : Path
        The schema file.
    digest : str
        Its pinned lowercase hexadecimal SHA-256.

    Returns
    -------
    bytes
        The file's bytes.

    Raises
    ------
    SchemaUnavailableError
        If the file cannot be read or its digest differs.
    """
    try:
        data = path.read_bytes()
    except OSError as error:
        raise SchemaUnavailableError(f"{path.name} cannot be read") from error
    if hashlib.sha256(data).hexdigest() != digest:
        raise SchemaUnavailableError(f"{path.name} differs from its pinned digest")
    return data


def _refuse_constant(_name: str) -> None:
    """Refuse the non-standard JSON constants NaN and Infinity.

    Parameters
    ----------
    _name : str
        The constant the parser met.

    Raises
    ------
    _ConstantError
        Always.
    """
    raise _ConstantError


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Build an object and refuse a repeated member name.

    Parameters
    ----------
    pairs : list[tuple[str, object]]
        The members in document order.

    Returns
    -------
    dict[str, object]
        The object.

    Raises
    ------
    _RepeatedMemberError
        If a member name repeats.
    """
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise _RepeatedMemberError
        result[key] = value
    return result


def _safe_integer(text: str) -> int:
    """Convert an integer literal that lies within the IEEE 754 safe range.

    Parameters
    ----------
    text : str
        The literal as written, at most one sign and decimal digits.

    Returns
    -------
    int
        Its value.

    Raises
    ------
    _IntegerRangeError
        If the value lies outside the safe range; a literal too long to be safe is never converted.
    """
    if len(text.removeprefix("-")) > len(str(SAFE_INTEGER)) or abs(int(text)) > SAFE_INTEGER:
        raise _IntegerRangeError
    return int(text)


def _finite_number(text: str) -> float:
    """Convert a number literal with a fraction or exponent that is finite in binary64.

    Parameters
    ----------
    text : str
        The literal as written.

    Returns
    -------
    float
        Its nearest binary64 value.

    Raises
    ------
    _NumberRangeError
        If the value overflows binary64.
    """
    value = float(text)
    if not math.isfinite(value):
        raise _NumberRangeError
    return value


def _structure_issue(document: object, max_depth: int) -> SchemaIssue | None:
    """Find nesting deeper than the bound or a string holding a lone surrogate.

    The walk keeps its own stack, so it needs no interpreter recursion.

    Parameters
    ----------
    document : object
        The parsed JSON value.
    max_depth : int
        The deepest nesting admitted, 1 for a scalar document.

    Returns
    -------
    SchemaIssue | None
        The root issue, or None.
    """
    stack: list[tuple[object, int]] = [(document, 1)]
    while stack:
        value, depth = stack.pop()
        if depth > max_depth:
            return SchemaIssue("", "limit", f"nesting deeper than {max_depth}")
        strings: list[str] = []
        if isinstance(value, dict):
            strings = list(value)
            stack.extend((child, depth + 1) for child in value.values())
        elif isinstance(value, list):
            stack.extend((child, depth + 1) for child in value)
        elif isinstance(value, str):
            strings = [value]
        for text in strings:
            try:
                text.encode("utf-8")
            except UnicodeEncodeError:
                return SchemaIssue("", "json", "a string holds a lone surrogate")
    return None


def _parse(data: bytes, max_depth: int) -> object | SchemaIssue:
    """Parse strict JSON and check its structural bounds.

    Parameters
    ----------
    data : bytes
        The input.
    max_depth : int
        The deepest nesting admitted.

    Returns
    -------
    object | SchemaIssue
        The parsed document, or the single root issue that refuses it.
    """
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return SchemaIssue("", "json", "the bytes are not UTF-8")
    try:
        document: object = json.loads(
            text,
            object_pairs_hook=_unique_object,
            parse_constant=_refuse_constant,
            parse_int=_safe_integer,
            parse_float=_finite_number,
        )
    except _RepeatedMemberError:
        return SchemaIssue("", "json", "an object member name repeats")
    except _ConstantError:
        return SchemaIssue("", "json", "NaN and Infinity are not JSON")
    except _IntegerRangeError:
        return SchemaIssue("", "limit", "an integer outside the IEEE 754 safe range")
    except _NumberRangeError:
        return SchemaIssue("", "limit", "a number outside the binary64 range")
    except ValueError:
        return SchemaIssue("", "json", "the bytes are not exactly one JSON value")
    except RecursionError:
        return SchemaIssue("", "limit", "nesting too deep to parse")
    issue = _structure_issue(document, max_depth)
    return document if issue is None else issue


def _schema_issue(error: ValidationError) -> SchemaIssue:
    """Describe one schema failure in authored words.

    Parameters
    ----------
    error : ValidationError
        The failure.

    Returns
    -------
    SchemaIssue
        Located in the report, naming the keyword and its location in the pinned schema; a missing
        required member is named from the schema, never from the report.
    """
    keyword = str(error.validator)
    pointer = _pointer(error.absolute_path)
    if keyword == "required":
        present = cast(dict[str, object], error.instance)
        names = [n for n in cast(list[str], error.validator_value) if n not in present]
        return SchemaIssue(pointer, keyword, "lacks " + ", ".join(json.dumps(n) for n in names))
    location = _pointer(error.absolute_schema_path)
    return SchemaIssue(pointer, keyword, f"does not meet {keyword} at schema {location or '/'}")


def _validator(root: Path) -> Draft202012Validator:
    """Build the offline validator over the two pinned schema resources.

    Parameters
    ----------
    root : Path
        The repository root holding ``schemas/``.

    Returns
    -------
    Draft202012Validator
        A validator whose registry holds only the report schema and the pinned manifest copy.
    """
    report = json.loads(pinned_bytes(root / REPORT_SCHEMA_RELATIVE, REPORT_SCHEMA_SHA256))
    manifest = json.loads(pinned_bytes(root / MANIFEST_SCHEMA_RELATIVE, MANIFEST_SCHEMA_SHA256))
    registry: Registry[Schema] = Registry().with_resources(
        [
            (str(report["$id"]), DRAFT202012.create_resource(report)),
            (MANIFEST_SCHEMA_URI, DRAFT202012.create_resource(manifest)),
        ]
    )
    return Draft202012Validator(report, registry=registry)


def validate_report(
    data: bytes,
    *,
    root: Path = ROOT,
    max_bytes: int = MAX_REPORT_BYTES,
    max_depth: int = MAX_REPORT_DEPTH,
) -> tuple[SchemaIssue, ...]:
    """Validate a report's exact bytes against the pinned report schema.

    Parameters
    ----------
    data : bytes
        The report as UTF-8 JSON.
    root : Path
        The repository root holding the pinned ``schemas/``.
    max_bytes : int
        The largest report admitted, at most ``MAX_REPORT_BYTES``.
    max_depth : int
        The deepest nesting admitted, at most ``MAX_REPORT_DEPTH``.

    Returns
    -------
    tuple[SchemaIssue, ...]
        The issues sorted by pointer, keyword and message; empty when the report is admissible.

    Raises
    ------
    ValueError
        If a bound is a boolean, not positive or loosens the default; no input raises.
    SchemaUnavailableError
        If a pinned schema is missing or altered.
    """
    if (
        isinstance(max_bytes, bool)
        or isinstance(max_depth, bool)
        or not 0 < max_bytes <= MAX_REPORT_BYTES
        or not 0 < max_depth <= MAX_REPORT_DEPTH
    ):
        raise ValueError("the bounds may only be tightened")
    validator = _validator(root)
    if len(data) > max_bytes:
        return (SchemaIssue("", "limit", f"more than {max_bytes} bytes"),)
    document = _parse(data, max_depth)
    if isinstance(document, SchemaIssue):
        return (document,)
    issues = {_schema_issue(error) for error in validator.iter_errors(document)}
    return tuple(sorted(issues, key=lambda issue: (issue.pointer, issue.keyword, issue.message)))


def _emit(out: TextIO, outcome: dict[str, object]) -> None:
    """Print one outcome as canonical JSON: sorted members, no insignificant space, ASCII.

    Parameters
    ----------
    out : TextIO
        The stream.
    outcome : dict[str, object]
        The outcome.
    """
    print(json.dumps(outcome, sort_keys=True, separators=(",", ":")), file=out)


def main(argv: Sequence[str] | None = None, stdout: TextIO | None = None, root: Path = ROOT) -> int:
    """Validate one report file and print the outcome as canonical JSON.

    Every outcome, an error included, is one canonical JSON object in authored words. There is no
    help option, so nothing else is ever printed. At most one byte more than ``MAX_REPORT_BYTES`` is read,
    so a larger file is refused without being read whole.

    Parameters
    ----------
    argv : Sequence[str] | None
        The arguments: the schema id and the report file.
    stdout : TextIO | None
        Where the outcome goes; standard output by default.
    root : Path
        The repository root holding the pinned ``schemas/``.

    Returns
    -------
    int
        0 valid, 1 invalid, 2 usage error, 3 a pinned schema unavailable.
    """
    out = stdout if stdout is not None else sys.stdout
    parser = _Parser(add_help=False)
    parser.add_argument("schema_id")
    parser.add_argument("file", type=Path)
    try:
        arguments = parser.parse_args(argv)
    except argparse.ArgumentError:
        _emit(out, {"error": "usage: report_schema.py SCHEMA_ID FILE"})
        return EXIT_USAGE
    schema_id = cast(str, arguments.schema_id)
    if schema_id != REPORT_SCHEMA_ID:
        _emit(out, {"error": "unknown schema id"})
        return EXIT_USAGE
    try:
        with cast(Path, arguments.file).open("rb") as handle:
            data = handle.read(MAX_REPORT_BYTES + 1)
    except OSError:
        _emit(out, {"error": "the report file cannot be read"})
        return EXIT_USAGE
    try:
        issues = validate_report(data, root=root)
    except SchemaUnavailableError as error:
        _emit(out, {"error": str(error)})
        return EXIT_UNAVAILABLE
    _emit(
        out,
        {
            "issues": [
                {"keyword": i.keyword, "message": i.message, "pointer": i.pointer} for i in issues
            ],
            "schema_id": schema_id,
            "valid": not issues,
        },
    )
    return EXIT_VALID if not issues else EXIT_INVALID


if __name__ == "__main__":
    raise SystemExit(main())
