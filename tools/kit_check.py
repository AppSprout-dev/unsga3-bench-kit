#!/usr/bin/env python3
"""Stdlib-only checker for the U-NSGA-III bench kit.

Commands:
  python tools/kit_check.py verify
  python tools/kit_check.py results FILE [FILE ...]
  python tools/kit_check.py compare FILE FILE [FILE ...]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

KIT_ROOT = Path(__file__).resolve().parent.parent
MANIFEST_NAME = "MANIFEST.sha256"
NDS_V1 = KIT_ROOT / "nds" / "v1"
CASES_DIR = NDS_V1 / "cases"
BENCH_DIR = NDS_V1 / "bench"
GOLDEN_TESTS_DIR = NDS_V1 / "golden_from_csharp_tests"
GOLDEN_CSHARP_DIR = NDS_V1 / "golden_csharp"
EXAMPLE_RESULTS = KIT_ROOT / "schema" / "results.example.json"

SPECIAL_FLOATS = {
    "nan": math.nan,
    "NaN": math.nan,
    "inf": math.inf,
    "+inf": math.inf,
    "Infinity": math.inf,
    "+Infinity": math.inf,
    "-inf": -math.inf,
    "-Infinity": -math.inf,
}

RESULTS_REQUIRED = ("port", "port_sha", "kit_tag", "machine", "toolchain", "cells", "parity")
MACHINE_REQUIRED = ("cpu", "cores", "ram", "os")
PARITY_REQUIRED = ("cases", "match", "mismatch", "pending", "exceptions")
CELL_REQUIRED = ("fixture", "runs", "median_ns", "limiter")


class CheckError(Exception):
    pass


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def data_files() -> list[Path]:
    files: list[Path] = []
    for directory, suffix in (
        (CASES_DIR, ".nds"),
        (BENCH_DIR, ".nds"),
        (GOLDEN_TESTS_DIR, ".json"),
        (GOLDEN_CSHARP_DIR, ".json"),
    ):
        if not directory.is_dir():
            raise CheckError(f"missing directory: {directory.relative_to(KIT_ROOT)}")
        files.extend(sorted(p for p in directory.iterdir() if p.is_file() and p.suffix == suffix))
    return files


def rel(path: Path) -> str:
    return path.relative_to(KIT_ROOT).as_posix()


def parse_manifest(path: Path) -> list[tuple[str, str]]:
    if not path.is_file():
        raise CheckError(f"missing {MANIFEST_NAME}")
    entries: list[tuple[str, str]] = []
    seen: set[str] = set()
    text = path.read_text(encoding="utf-8")
    if text and not text.endswith("\n"):
        raise CheckError(f"{MANIFEST_NAME} must end with a newline")
    for lineno, raw in enumerate(text.splitlines(), start=1):
        if not raw or raw.startswith("#"):
            continue
        parts = raw.split("  ", 1)
        if len(parts) != 2:
            parts = raw.split(" ", 1)
        if len(parts) != 2:
            raise CheckError(f"{MANIFEST_NAME}:{lineno}: expected '<sha256>  <path>'")
        digest, name = parts[0].strip(), parts[1].strip()
        if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            raise CheckError(f"{MANIFEST_NAME}:{lineno}: invalid sha256")
        if name in seen:
            raise CheckError(f"{MANIFEST_NAME}:{lineno}: duplicate path {name}")
        seen.add(name)
        entries.append((digest, name))
    names = [name for _, name in entries]
    if names != sorted(names):
        raise CheckError(f"{MANIFEST_NAME} paths are not sorted")
    return entries


def verify_manifest() -> None:
    entries = parse_manifest(KIT_ROOT / MANIFEST_NAME)
    listed = {name: digest for digest, name in entries}
    expected = {rel(path) for path in data_files()}
    missing = sorted(expected - set(listed))
    extra = sorted(set(listed) - expected)
    if missing:
        raise CheckError("MANIFEST.sha256 missing data files: " + ", ".join(missing))
    if extra:
        raise CheckError("MANIFEST.sha256 lists unknown files: " + ", ".join(extra))
    for digest, name in entries:
        path = KIT_ROOT / name
        if not path.is_file():
            raise CheckError(f"manifest path does not exist: {name}")
        actual = sha256_file(path)
        if actual != digest:
            raise CheckError(f"hash mismatch for {name}: manifest {digest} actual {actual}")


def parse_float_token(token: str, where: str) -> float:
    if token in SPECIAL_FLOATS:
        return SPECIAL_FLOATS[token]
    try:
        value = float(token)
    except ValueError as exc:
        raise CheckError(f"{where}: invalid float token {token!r}") from exc
    return value


def parse_fixture(path: Path) -> tuple[int, int, list[list[float]]]:
    try:
        text = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise CheckError(f"{rel(path)}: not UTF-8") from exc
    data_lines: list[str] = []
    for raw in text.splitlines():
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        data_lines.append(stripped)
    if len(data_lines) < 2:
        raise CheckError(f"{rel(path)}: missing n/m header")
    n_parts = data_lines[0].split()
    m_parts = data_lines[1].split()
    if len(n_parts) != 2 or n_parts[0] != "n":
        raise CheckError(f"{rel(path)}: first data line must be 'n <N>'")
    if len(m_parts) != 2 or m_parts[0] != "m":
        raise CheckError(f"{rel(path)}: second data line must be 'm <M>'")
    try:
        n = int(n_parts[1], 10)
        m = int(m_parts[1], 10)
    except ValueError as exc:
        raise CheckError(f"{rel(path)}: N and M must be decimal integers") from exc
    if n < 0 or m < 0:
        raise CheckError(f"{rel(path)}: N and M must be >= 0")
    point_lines = data_lines[2:]
    if len(point_lines) != n:
        raise CheckError(f"{rel(path)}: expected {n} point lines, found {len(point_lines)}")
    points: list[list[float]] = []
    for index, line in enumerate(point_lines):
        tokens = line.split()
        if len(tokens) != m + 1:
            raise CheckError(
                f"{rel(path)}: point {index} has {len(tokens)} tokens, expected {m + 1}"
            )
        where = f"{rel(path)} point {index}"
        points.append([parse_float_token(token, where) for token in tokens])
    return n, m, points


def validate_fixtures() -> dict[str, int]:
    counts = {"cases": 0, "bench": 0}
    for directory, key in ((CASES_DIR, "cases"), (BENCH_DIR, "bench")):
        files = sorted(p for p in directory.iterdir() if p.suffix == ".nds")
        if not files:
            raise CheckError(f"no fixtures in {rel(directory)}")
        for path in files:
            parse_fixture(path)
            counts[key] += 1
    return counts


def load_json(path: Path) -> object:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise CheckError(f"{rel(path) if path.is_relative_to(KIT_ROOT) else path}: invalid JSON: {exc}") from exc


def validate_test_golden(path: Path) -> None:
    payload = load_json(path)
    if not isinstance(payload, dict):
        raise CheckError(f"{rel(path)}: test golden must be an object")
    for key in ("source", "csharp_test", "checks"):
        if key not in payload:
            raise CheckError(f"{rel(path)}: missing {key}")
    if payload["source"] != "taken from C# tests":
        raise CheckError(f"{rel(path)}: source must be 'taken from C# tests'")
    if not isinstance(payload["csharp_test"], str) or not payload["csharp_test"]:
        raise CheckError(f"{rel(path)}: csharp_test must be a non-empty string")
    checks = payload["checks"]
    if not isinstance(checks, list) or not checks:
        raise CheckError(f"{rel(path)}: checks must be a non-empty array")
    for i, check in enumerate(checks):
        if not isinstance(check, dict):
            raise CheckError(f"{rel(path)}: checks[{i}] must be an object")
        keys = set(check)
        if keys == {"front_count"}:
            if not isinstance(check["front_count"], int) or check["front_count"] < 0:
                raise CheckError(f"{rel(path)}: checks[{i}].front_count must be an integer >= 0")
            continue
        if "front" not in check or not isinstance(check["front"], int) or check["front"] < 0:
            raise CheckError(f"{rel(path)}: checks[{i}] needs a non-negative integer front")
        if keys == {"front", "indices"}:
            indices = check["indices"]
            if not isinstance(indices, list) or any(not isinstance(v, int) or v < 0 for v in indices):
                raise CheckError(f"{rel(path)}: checks[{i}].indices must be integers >= 0")
            continue
        if keys == {"front", "count"}:
            if not isinstance(check["count"], int) or check["count"] < 0:
                raise CheckError(f"{rel(path)}: checks[{i}].count must be an integer >= 0")
            continue
        raise CheckError(f"{rel(path)}: checks[{i}] has unsupported keys {sorted(keys)}")


def validate_csharp_golden(path: Path, population: int) -> None:
    payload = load_json(path)
    if not isinstance(payload, list):
        raise CheckError(f"{rel(path)}: C# golden must be an array of fronts")
    seen: set[int] = set()
    for i, front in enumerate(payload):
        if not isinstance(front, list):
            raise CheckError(f"{rel(path)}: front {i} must be an array")
        for index in front:
            if not isinstance(index, int) or index < 0 or index >= population:
                raise CheckError(f"{rel(path)}: front {i} has invalid index {index!r}")
            if index in seen:
                raise CheckError(f"{rel(path)}: index {index} appears more than once")
            seen.add(index)
    if payload and len(seen) != population:
        raise CheckError(f"{rel(path)}: fronts cover {len(seen)} indices, expected {population}")
    if not payload and population != 0:
        raise CheckError(f"{rel(path)}: empty fronts for a non-empty population")


def validate_goldens() -> None:
    case_pops: dict[str, int] = {}
    for path in sorted(CASES_DIR.glob("*.nds")):
        n, _m, _points = parse_fixture(path)
        case_pops[path.stem] = n
    for path in sorted(GOLDEN_TESTS_DIR.glob("*.json")):
        if path.stem not in case_pops:
            raise CheckError(f"{rel(path)}: no matching case fixture")
        validate_test_golden(path)
    for path in sorted(GOLDEN_CSHARP_DIR.glob("*.json")):
        if path.stem not in case_pops:
            raise CheckError(f"{rel(path)}: no matching case fixture")
        validate_csharp_golden(path, case_pops[path.stem])


def is_unknown(value: object) -> bool:
    return value == "unknown"


def require_keys(obj: dict, keys: tuple[str, ...], where: str) -> None:
    missing = [key for key in keys if key not in obj]
    if missing:
        raise CheckError(f"{where}: missing {', '.join(missing)}")


def require_nonempty_str(value: object, where: str) -> None:
    if not isinstance(value, str) or not value:
        raise CheckError(f"{where}: must be a non-empty string")


def require_measured_number(value: object, where: str) -> None:
    if is_unknown(value):
        return
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise CheckError(f"{where}: must be a number or \"unknown\"")


def validate_results_obj(payload: object, where: str) -> dict:
    if not isinstance(payload, dict):
        raise CheckError(f"{where}: results must be an object")
    extra = sorted(set(payload) - set(RESULTS_REQUIRED))
    if extra:
        raise CheckError(f"{where}: unexpected keys {', '.join(extra)}")
    require_keys(payload, RESULTS_REQUIRED, where)
    require_nonempty_str(payload["port"], f"{where}.port")
    sha = payload["port_sha"]
    if not isinstance(sha, str) or len(sha) != 40 or any(c not in "0123456789abcdef" for c in sha):
        raise CheckError(f"{where}.port_sha: must be a 40-character lowercase hex SHA")
    require_nonempty_str(payload["kit_tag"], f"{where}.kit_tag")

    machine = payload["machine"]
    if not isinstance(machine, dict):
        raise CheckError(f"{where}.machine: must be an object")
    extra_machine = sorted(set(machine) - set(MACHINE_REQUIRED))
    if extra_machine:
        raise CheckError(f"{where}.machine: unexpected keys {', '.join(extra_machine)}")
    require_keys(machine, MACHINE_REQUIRED, f"{where}.machine")
    require_nonempty_str(machine["cpu"], f"{where}.machine.cpu")
    require_nonempty_str(machine["ram"], f"{where}.machine.ram")
    require_nonempty_str(machine["os"], f"{where}.machine.os")
    cores = machine["cores"]
    if not is_unknown(cores) and (isinstance(cores, bool) or not isinstance(cores, int) or cores < 1):
        raise CheckError(f"{where}.machine.cores: must be an integer >= 1 or \"unknown\"")

    toolchain = payload["toolchain"]
    if not isinstance(toolchain, dict) or not toolchain:
        raise CheckError(f"{where}.toolchain: must be a non-empty object")
    for key, value in toolchain.items():
        require_nonempty_str(key, f"{where}.toolchain key")
        require_nonempty_str(value, f"{where}.toolchain.{key}")

    cells = payload["cells"]
    if not isinstance(cells, list):
        raise CheckError(f"{where}.cells: must be an array")
    for i, cell in enumerate(cells):
        validate_cell(cell, f"{where}.cells[{i}]")

    parity = payload["parity"]
    if not isinstance(parity, dict):
        raise CheckError(f"{where}.parity: must be an object")
    extra_parity = sorted(set(parity) - set(PARITY_REQUIRED))
    if extra_parity:
        raise CheckError(f"{where}.parity: unexpected keys {', '.join(extra_parity)}")
    require_keys(parity, PARITY_REQUIRED, f"{where}.parity")
    for key in ("cases", "match", "mismatch", "pending"):
        value = parity[key]
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise CheckError(f"{where}.parity.{key}: must be an integer >= 0")
    exceptions = parity["exceptions"]
    if not isinstance(exceptions, list):
        raise CheckError(f"{where}.parity.exceptions: must be an array")
    for i, item in enumerate(exceptions):
        if not isinstance(item, dict):
            raise CheckError(f"{where}.parity.exceptions[{i}]: must be an object")
        extra_exc = sorted(set(item) - {"case", "reason"})
        if extra_exc:
            raise CheckError(
                f"{where}.parity.exceptions[{i}]: unexpected keys {', '.join(extra_exc)}"
            )
        require_keys(item, ("case", "reason"), f"{where}.parity.exceptions[{i}]")
        require_nonempty_str(item["case"], f"{where}.parity.exceptions[{i}].case")
        require_nonempty_str(item["reason"], f"{where}.parity.exceptions[{i}].reason")
    return payload


def validate_cell(cell: object, where: str) -> None:
    if not isinstance(cell, dict):
        raise CheckError(f"{where}: must be an object")
    allowed = {
        "fixture",
        "runs",
        "median_ns",
        "min_ns",
        "max_ns",
        "p25_ns",
        "p75_ns",
        "limiter",
    }
    extra = sorted(set(cell) - allowed)
    if extra:
        raise CheckError(f"{where}: unexpected keys {', '.join(extra)}")
    require_keys(cell, CELL_REQUIRED, where)
    require_nonempty_str(cell["fixture"], f"{where}.fixture")
    runs = cell["runs"]
    if not is_unknown(runs) and (isinstance(runs, bool) or not isinstance(runs, int) or runs < 12):
        raise CheckError(f"{where}.runs: must be an integer >= 12 or \"unknown\"")
    require_measured_number(cell["median_ns"], f"{where}.median_ns")
    require_nonempty_str(cell["limiter"], f"{where}.limiter")
    has_iqr = "p25_ns" in cell and "p75_ns" in cell
    has_minmax = "min_ns" in cell and "max_ns" in cell
    if not has_iqr and not has_minmax:
        raise CheckError(f"{where}: spread requires p25_ns/p75_ns or min_ns/max_ns")
    for key in ("min_ns", "max_ns", "p25_ns", "p75_ns"):
        if key in cell:
            require_measured_number(cell[key], f"{where}.{key}")
    if ("p25_ns" in cell) != ("p75_ns" in cell):
        raise CheckError(f"{where}: p25_ns and p75_ns must appear together")
    if ("min_ns" in cell) != ("max_ns" in cell):
        raise CheckError(f"{where}: min_ns and max_ns must appear together")


def validate_results_file(path: Path) -> dict:
    payload = load_json(path)
    label = str(path)
    return validate_results_obj(payload, label)


def machine_key(machine: dict) -> tuple:
    return (machine["cpu"], machine["cores"], machine["ram"], machine["os"])


def format_cell_value(value: object) -> str:
    if is_unknown(value):
        return "unknown"
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def compare_results(paths: list[Path]) -> str:
    if len(paths) < 2:
        raise CheckError("compare needs at least two results files")
    loaded = [(path, validate_results_file(path)) for path in paths]
    tags = {item[1]["kit_tag"] for item in loaded}
    machines = {machine_key(item[1]["machine"]) for item in loaded}
    if len(tags) != 1:
        detail = ", ".join(f"{path.name}={payload['kit_tag']}" for path, payload in loaded)
        raise CheckError(f"refusing speed table: kit tags differ ({detail})")
    if len(machines) != 1:
        detail = ", ".join(
            f"{path.name}={payload['machine']['cpu']}/{payload['machine']['os']}"
            for path, payload in loaded
        )
        raise CheckError(f"refusing speed table: machines differ ({detail})")

    fixtures: list[str] = []
    seen: set[str] = set()
    for _path, payload in loaded:
        for cell in payload["cells"]:
            name = cell["fixture"]
            if name not in seen:
                seen.add(name)
                fixtures.append(name)

    headers = ["fixture"] + [payload["port"] for _path, payload in loaded]
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for fixture in fixtures:
        row = [fixture]
        for _path, payload in loaded:
            match = next((cell for cell in payload["cells"] if cell["fixture"] == fixture), None)
            if match is None:
                row.append("unknown")
            else:
                row.append(format_cell_value(match["median_ns"]))
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines) + "\n"


def cmd_verify() -> int:
    verify_manifest()
    counts = validate_fixtures()
    validate_goldens()
    if EXAMPLE_RESULTS.is_file():
        validate_results_file(EXAMPLE_RESULTS)
    print(
        "ok: manifest, "
        f"{counts['cases']} cases, {counts['bench']} bench fixtures, goldens, example results"
    )
    return 0


def cmd_results(paths: list[Path]) -> int:
    for path in paths:
        validate_results_file(path)
        print(f"ok: {path}")
    return 0


def cmd_compare(paths: list[Path]) -> int:
    sys.stdout.write(compare_results(paths))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check the U-NSGA-III bench kit")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("verify", help="verify manifest, fixtures, goldens, and the example results")
    results_parser = sub.add_parser("results", help="validate results JSON files")
    results_parser.add_argument("files", nargs="+", type=Path)
    compare_parser = sub.add_parser("compare", help="print a side-by-side median table")
    compare_parser.add_argument("files", nargs="+", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "verify":
            return cmd_verify()
        if args.command == "results":
            return cmd_results(args.files)
        if args.command == "compare":
            return cmd_compare(args.files)
        raise CheckError(f"unknown command {args.command}")
    except CheckError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
