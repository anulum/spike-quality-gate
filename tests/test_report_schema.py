# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SPIKE-QUALITY-GATE — event data quality report wire schema validation
"""Exercise the pinned report schema, its offline manifest reference and the validator's refusals."""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import threading
from pathlib import Path

import pytest

from report_schema import (
    EXIT_INVALID,
    EXIT_UNAVAILABLE,
    EXIT_USAGE,
    EXIT_VALID,
    MANIFEST_SCHEMA_PATH,
    MANIFEST_SCHEMA_RELATIVE,
    MANIFEST_SCHEMA_SHA256,
    MANIFEST_SCHEMA_URI,
    MAX_REPORT_BYTES,
    MAX_REPORT_DEPTH,
    REPORT_SCHEMA_ID,
    REPORT_SCHEMA_PATH,
    REPORT_SCHEMA_RELATIVE,
    REPORT_SCHEMA_SHA256,
    SchemaIssue,
    SchemaUnavailableError,
    main,
    pinned_bytes,
    validate_report,
)

SHAPE_CASES = Path(__file__).parent / "fixtures" / f"{REPORT_SCHEMA_ID}.shape_cases.json"
CASES = json.loads(SHAPE_CASES.read_text(encoding="utf-8"))["shape_cases"]
_STATED = "does not meet {0} at schema {1}"
EXPECTED: dict[str, tuple[SchemaIssue, ...]] = {
    "structure-available": (),
    "missing-owned-id": (SchemaIssue("", "required", 'lacks "schema_id"'),),
    "wrong-owned-id": (
        SchemaIssue("/schema_id", "const", _STATED.format("const", "/properties/schema_id/const")),
    ),
    "unknown-top-member": (
        SchemaIssue(
            "",
            "additionalProperties",
            _STATED.format("additionalProperties", "/additionalProperties"),
        ),
    ),
    "bad-reference-digest": (
        SchemaIssue(
            "/source_ref/digest",
            "pattern",
            _STATED.format("pattern", "/properties/source_ref/properties/digest/pattern"),
        ),
    ),
    "unknown-origin": (
        SchemaIssue(
            "/claims/0/origin",
            "enum",
            _STATED.format("enum", "/properties/claims/items/properties/origin/enum"),
        ),
    ),
    "architecture-positive-claim": (
        SchemaIssue(
            "/claims/0/verdict",
            "const",
            _STATED.format(
                "const", "/properties/claims/items/allOf/6/then/properties/verdict/const"
            ),
        ),
    ),
    "independent-record-missing": (
        SchemaIssue(
            "/claims/0/evidence_maturity",
            "const",
            _STATED.format(
                "const", "/properties/claims/items/allOf/1/then/properties/evidence_maturity/const"
            ),
        ),
        SchemaIssue(
            "/claims/0/origin",
            "enum",
            _STATED.format("enum", "/properties/claims/items/allOf/1/then/properties/origin/enum"),
        ),
        SchemaIssue(
            "/claims/0/validation",
            "required",
            'lacks "record_ref", "runner_id", "independent_of_producer"',
        ),
    ),
    "noncanonical-byte-count": (
        SchemaIssue(
            "/source_ref/byte_length",
            "pattern",
            _STATED.format("pattern", "/properties/source_ref/properties/byte_length/pattern"),
        ),
    ),
}


def _case(case_id: str) -> bytes:
    """Return one shape case's input bytes.

    Parameters
    ----------
    case_id : str
        The case's identifier in the vector specification.

    Returns
    -------
    bytes
        The case input.
    """
    case = next(case for case in CASES if case["case_id"] == case_id)
    return json.dumps(case["input"]).encode()


def test_both_schema_files_are_the_pinned_bytes() -> None:
    """The report schema and the manifest copy hash to their pins and are what they claim to be."""
    report = REPORT_SCHEMA_PATH.read_bytes()
    manifest = MANIFEST_SCHEMA_PATH.read_bytes()
    assert hashlib.sha256(report).hexdigest() == REPORT_SCHEMA_SHA256
    assert hashlib.sha256(manifest).hexdigest() == MANIFEST_SCHEMA_SHA256
    assert json.loads(report)["$id"] == f"urn:gotm:schema:{REPORT_SCHEMA_ID}"
    assert MANIFEST_SCHEMA_URI + "#/properties/claims" in report.decode("utf-8")
    assert "claims" in json.loads(manifest)["properties"]


def test_the_vector_specification_has_one_admitted_and_eight_refused_shapes() -> None:
    """The nine shape cases keep the specification's expectations."""
    expected = {case["case_id"]: case["expected_schema"] for case in CASES}
    assert len(expected) == 9
    assert [case for case, outcome in expected.items() if outcome == "accept"] == [
        "structure-available"
    ]


@pytest.mark.parametrize("case", CASES, ids=[case["case_id"] for case in CASES])
def test_each_shape_case_yields_exactly_its_expected_issues(case: dict[str, str]) -> None:
    """An ``accept`` case gives no issue, and a ``refuse`` case gives exactly the issues it names.

    Parameters
    ----------
    case : dict[str, str]
        One shape case and its expected schema outcome.
    """
    issues = validate_report(_case(case["case_id"]))
    assert issues == EXPECTED[case["case_id"]]
    assert (issues == ()) is (case["expected_schema"] == "accept")


def test_every_shape_case_has_its_expected_issues() -> None:
    """The expectations cover the nine cases and nothing else."""
    assert sorted(EXPECTED) == sorted(case["case_id"] for case in CASES)


def test_schema_issues_carry_no_text_from_the_report() -> None:
    """A refused member's name and value appear in the pointer at most, never in a message."""
    document = json.loads(_case("structure-available"))
    document["zz-report-member-zz"] = "zz-report-value-zz"
    document["schema_id"] = "zz-report-id-zz"
    issues = validate_report(json.dumps(document).encode())
    assert {issue.keyword for issue in issues} == {"additionalProperties", "const"}
    assert all("zz-" not in issue.message for issue in issues)


def test_a_wrong_claims_member_is_refused_through_the_manifest_reference() -> None:
    """The claims part is checked against the pinned manifest schema, resolved offline."""
    document = json.loads(_case("structure-available"))
    document["claims"] = "not an array of claims"
    issues = validate_report(json.dumps(document).encode())
    assert any(issue.pointer == "/claims" for issue in issues)


def test_an_unknown_member_is_located() -> None:
    """A refusal names the keyword and the location it applies to."""
    issues = validate_report(_case("unknown-top-member"))
    assert any(issue.keyword == "additionalProperties" for issue in issues)


_UNSAFE = "an integer outside the IEEE 754 safe range"


@pytest.mark.parametrize(
    ("data", "keyword", "message"),
    [
        (b"\xff", "json", "the bytes are not UTF-8"),
        (b"\xed\xa0\x80", "json", "the bytes are not UTF-8"),
        (b"{", "json", "the bytes are not exactly one JSON value"),
        (b"\xef\xbb\xbf{}", "json", "the bytes are not exactly one JSON value"),
        (b'{"a": 1, "a": 2}', "json", "an object member name repeats"),
        (b'{"a": NaN}', "json", "NaN and Infinity are not JSON"),
        (b'{"a": -Infinity}', "json", "NaN and Infinity are not JSON"),
        (b'{"a": "\\ud800"}', "json", "a string holds a lone surrogate"),
        (b'{"\\udc00": 1}', "json", "a string holds a lone surrogate"),
        (b'{"a": 9007199254740992}', "limit", _UNSAFE),
        (b'{"a": -9007199254740992}', "limit", _UNSAFE),
        (b"1" + b"0" * 5000, "limit", _UNSAFE),
        (b'{"a": 1e400}', "limit", "a number outside the binary64 range"),
        (b'{"a": -1e400}', "limit", "a number outside the binary64 range"),
        (b"[" * 70 + b"]" * 70, "limit", "nesting deeper than 64"),
        (b"[" * 100_000, "limit", "nesting too deep to parse"),
    ],
    ids=[
        "not-utf8",
        "encoded-surrogate",
        "truncated",
        "byte-order-mark",
        "repeated-member",
        "nan",
        "negative-infinity",
        "lone-surrogate-value",
        "lone-surrogate-name",
        "above-safe",
        "below-safe",
        "beyond-conversion",
        "overflow",
        "negative-overflow",
        "too-deep",
        "beyond-parser-depth",
    ],
)
def test_input_the_schema_cannot_see_is_one_authored_root_issue(
    data: bytes, keyword: str, message: str
) -> None:
    """Input that is not strict, bounded JSON is one root issue in authored words; nothing raises.

    Parameters
    ----------
    data : bytes
        The refused input.
    keyword : str
        The expected keyword, ``json`` or ``limit``.
    message : str
        The expected authored message.
    """
    assert validate_report(data) == (SchemaIssue("", keyword, message),)


def test_values_within_the_bounds_reach_schema_validation() -> None:
    """Booleans, null, the safe integer limits and finite numbers raise no json or limit issue."""
    data = b'{"a": true, "b": 9007199254740991, "c": -9007199254740991, "d": 1.5e300, "e": null}'
    issues = validate_report(data)
    assert issues
    assert all(issue.keyword not in ("json", "limit") for issue in issues)


@pytest.mark.parametrize(
    ("max_bytes", "max_depth"),
    [(0, 1), (MAX_REPORT_BYTES + 1, 1), (1, 0), (1, MAX_REPORT_DEPTH + 1), (True, 1), (1, True)],
    ids=["no-bytes", "more-bytes", "no-depth", "more-depth", "boolean-bytes", "boolean-depth"],
)
def test_the_bounds_may_only_be_tightened(max_bytes: int, max_depth: int) -> None:
    """A boolean bound, or one that is not positive or loosens the default, is a programming error.

    Parameters
    ----------
    max_bytes : int
        The byte bound passed.
    max_depth : int
        The depth bound passed.
    """
    with pytest.raises(ValueError, match="only be tightened"):
        validate_report(b"{}", max_bytes=max_bytes, max_depth=max_depth)


def test_a_tightened_depth_applies() -> None:
    """A caller may lower the depth bound."""
    assert validate_report(b"[[1]]", max_depth=2) == (
        SchemaIssue("", "limit", "nesting deeper than 2"),
    )


def test_an_oversized_report_is_refused_before_parsing() -> None:
    """A report above the byte bound is refused without being parsed."""
    assert validate_report(b"{}", max_bytes=1) == (SchemaIssue("", "limit", "more than 1 bytes"),)


def _copied_root(tmp_path: Path) -> Path:
    """Copy the two pinned schema files into a private repository root.

    Parameters
    ----------
    tmp_path : Path
        The private directory.

    Returns
    -------
    Path
        The copied root.
    """
    root = tmp_path / "root"
    for relative, source in (
        (REPORT_SCHEMA_RELATIVE, REPORT_SCHEMA_PATH),
        (MANIFEST_SCHEMA_RELATIVE, MANIFEST_SCHEMA_PATH),
    ):
        (root / relative).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, root / relative)
    return root


def test_an_exact_copy_of_the_schemas_validates_the_same(tmp_path: Path) -> None:
    """A root holding byte-identical copies admits the same report.

    Parameters
    ----------
    tmp_path : Path
        Holds the copied root.
    """
    assert validate_report(_case("structure-available"), root=_copied_root(tmp_path)) == ()


def test_a_changed_pinned_schema_is_unavailable(tmp_path: Path) -> None:
    """A copy of the report schema with one changed byte is refused before any report is read.

    Parameters
    ----------
    tmp_path : Path
        Holds the copied root with the changed schema.
    """
    root = _copied_root(tmp_path)
    (root / REPORT_SCHEMA_RELATIVE).write_bytes(REPORT_SCHEMA_PATH.read_bytes() + b"\n")
    with pytest.raises(SchemaUnavailableError, match="differs from its pinned digest"):
        validate_report(_case("structure-available"), root=root)


def test_a_missing_pinned_schema_is_unavailable(tmp_path: Path) -> None:
    """A schema file that cannot be read is unavailable.

    Parameters
    ----------
    tmp_path : Path
        A directory without the file.
    """
    with pytest.raises(SchemaUnavailableError, match="cannot be read"):
        pinned_bytes(tmp_path / "absent.json", REPORT_SCHEMA_SHA256)


def _run(arguments: list[str], root: Path | None = None) -> tuple[int, str]:
    """Run the command line and capture its output.

    Parameters
    ----------
    arguments : list[str]
        The command-line arguments.
    root : Path | None
        Another repository root, or None for this repository.

    Returns
    -------
    tuple[int, str]
        The exit status and the printed output.
    """
    out = io.StringIO()
    status = main(arguments, stdout=out) if root is None else main(arguments, stdout=out, root=root)
    printed = out.getvalue()
    assert printed.endswith("\n") and printed.count("\n") == 1
    canonical = json.dumps(json.loads(printed), sort_keys=True, separators=(",", ":"))
    assert printed == canonical + "\n"
    return status, printed


def test_the_command_line_reports_a_valid_report(tmp_path: Path) -> None:
    """A valid report exits 0 with canonical JSON naming no issue.

    Parameters
    ----------
    tmp_path : Path
        Holds the report file.
    """
    report = tmp_path / "report.json"
    report.write_bytes(_case("structure-available"))
    status, output = _run([REPORT_SCHEMA_ID, str(report)])
    assert status == EXIT_VALID
    assert json.loads(output) == {"issues": [], "schema_id": REPORT_SCHEMA_ID, "valid": True}


def test_the_command_line_reports_an_invalid_report(tmp_path: Path) -> None:
    """An invalid report exits 1 and lists its located issues.

    Parameters
    ----------
    tmp_path : Path
        Holds the report file.
    """
    report = tmp_path / "report.json"
    report.write_bytes(_case("missing-owned-id"))
    status, output = _run([REPORT_SCHEMA_ID, str(report)])
    assert status == EXIT_INVALID
    outcome = json.loads(output)
    assert outcome["valid"] is False
    assert outcome["issues"] == [
        {"keyword": "required", "message": 'lacks "schema_id"', "pointer": ""}
    ]


def test_the_command_line_stops_reading_one_byte_beyond_the_bound(tmp_path: Path) -> None:
    """The command line reads at most one byte beyond the bound and does not wait for the end.

    A writer sends one byte more than the bound through a named pipe and keeps it open; a reader
    that waits for the end of the stream would block until the writer is released.

    Parameters
    ----------
    tmp_path : Path
        Holds the named pipe.
    """
    pipe = tmp_path / "report.json"
    os.mkfifo(pipe)
    release = threading.Event()

    def write_and_hold() -> None:
        """Write one byte beyond the bound, then hold the pipe open until released."""
        with pipe.open("wb") as stream:
            stream.write(b" " * (MAX_REPORT_BYTES + 1))
            stream.flush()
            release.wait(60)

    writer = threading.Thread(target=write_and_hold)
    writer.start()
    out = io.StringIO()
    statuses: list[int] = []
    reader = threading.Thread(
        target=lambda: statuses.append(main([REPORT_SCHEMA_ID, str(pipe)], stdout=out))
    )
    reader.start()
    reader.join(30)
    stopped_reading = not reader.is_alive()
    release.set()
    reader.join()
    writer.join()
    assert stopped_reading
    assert statuses == [EXIT_INVALID]
    assert json.loads(out.getvalue())["issues"] == [
        {"keyword": "limit", "message": f"more than {MAX_REPORT_BYTES} bytes", "pointer": ""}
    ]


def test_the_command_line_refuses_nesting_beyond_the_parser_as_invalid(tmp_path: Path) -> None:
    """Input nested beyond what the parser can follow exits 1 with one limit issue, not a crash.

    Parameters
    ----------
    tmp_path : Path
        Holds the report file.
    """
    report = tmp_path / "report.json"
    report.write_bytes(b"[" * 100_000)
    status, output = _run([REPORT_SCHEMA_ID, str(report)])
    assert status == EXIT_INVALID
    assert json.loads(output)["issues"] == [
        {"keyword": "limit", "message": "nesting too deep to parse", "pointer": ""}
    ]


@pytest.mark.parametrize(
    "arguments",
    [
        [],
        ["-h"],
        [REPORT_SCHEMA_ID, "report.json", "extra"],
        ["other.schema.v1", "report.json"],
        [REPORT_SCHEMA_ID, "absent.json"],
    ],
    ids=["no-arguments", "no-help", "extra-argument", "unknown-schema", "unreadable-file"],
)
def test_the_command_line_refuses_a_usage_error(arguments: list[str], tmp_path: Path) -> None:
    """Missing or extra arguments, a help request, another schema id or an unreadable file exit 2.

    Parameters
    ----------
    arguments : list[str]
        The arguments, relative to a private directory.
    tmp_path : Path
        The private directory.
    """
    located = [str(tmp_path / a) if a.endswith(".json") else a for a in arguments]
    status, output = _run(located)
    assert status == EXIT_USAGE
    assert json.loads(output)["error"] in {
        "usage: report_schema.py SCHEMA_ID FILE",
        "unknown schema id",
        "the report file cannot be read",
    }


def test_the_command_line_reports_an_unavailable_schema(tmp_path: Path) -> None:
    """A changed manifest copy exits 3.

    Parameters
    ----------
    tmp_path : Path
        Holds the copied root with the changed manifest, and the report.
    """
    root = _copied_root(tmp_path)
    manifest = root / MANIFEST_SCHEMA_RELATIVE
    manifest.write_bytes(manifest.read_bytes().replace(b"claims", b"claimz", 1))
    report = tmp_path / "report.json"
    report.write_bytes(_case("structure-available"))
    status, output = _run([REPORT_SCHEMA_ID, str(report)], root=root)
    assert status == EXIT_UNAVAILABLE
    assert "pinned digest" in json.loads(output)["error"]


def test_the_tool_runs_as_a_program(tmp_path: Path) -> None:
    """Run as a program, the tool validates a report file and exits with its status.

    Parameters
    ----------
    tmp_path : Path
        Holds the report file.
    """
    report = tmp_path / "report.json"
    report.write_bytes(_case("structure-available"))
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "coverage",
            "run",
            "--branch",
            "--parallel-mode",
            "--source=tools",
            str(Path(__file__).resolve().parents[1] / "tools" / "report_schema.py"),
            REPORT_SCHEMA_ID,
            str(report),
        ],
        cwd=Path(__file__).resolve().parents[1],
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert result.returncode == EXIT_VALID, result.stderr
    assert json.loads(result.stdout)["valid"] is True


def test_the_hosted_schema_is_its_reviewed_design_under_the_schema_namespace() -> None:
    """Restoring the draft prefix restores the reviewed design's bytes, and nothing else differs."""
    hosted = REPORT_SCHEMA_PATH.read_bytes()
    design = hosted.replace(b"urn:gotm:schema:", b"urn:gotm:design:")
    assert design != hosted
    assert (
        hashlib.sha256(design).hexdigest()
        == "37611295d642ed1ade536366501769fa785b34d402a9fc66a3e95d9f0150efcf"
    )


def test_every_reference_target_is_a_pinned_dependency_id() -> None:
    """Each ``$ref`` is local or names the pinned EMT copy by its own ``$id`` (EMT's binding rule)."""
    references = re.findall(r'"\$ref": "([^"]+)"', REPORT_SCHEMA_PATH.read_text(encoding="utf-8"))
    external = {ref.split("#", 1)[0] for ref in references if not ref.startswith("#")}
    assert (
        external == {json.loads(MANIFEST_SCHEMA_PATH.read_bytes())["$id"]} == {MANIFEST_SCHEMA_URI}
    )
