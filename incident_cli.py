"""Extended offline CLI for rolling latency incidents.

Use analyzer.py for the original backwards-compatible z-score demo.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import stat
import sys
import tempfile
from pathlib import Path
from typing import Iterator, Mapping, Sequence

from input_files import MAX_INPUT_BYTES, open_input
from incident_engine import (
    AnalysisConfig,
    analyze_incidents,
    render_markdown,
    render_sarif,
    render_summary,
)

MAX_JSONL_LINE_BYTES = 1_000_000


def parser() -> argparse.ArgumentParser:
    command = argparse.ArgumentParser(
        description="Offline rolling latency analysis; never sends telemetry"
    )
    command.add_argument("input", type=Path, help="CSV or JSONL file")
    command.add_argument("--input-format", choices=("csv", "jsonl"), default="csv")
    command.add_argument("--method", choices=("mad", "zscore", "iqr"), default="mad")
    command.add_argument("--threshold", type=float, default=3.5)
    command.add_argument("--min-samples", type=int, default=5)
    command.add_argument("--window-size", type=int, default=40)
    command.add_argument("--cooldown-seconds", type=int, default=0)
    command.add_argument("--max-rows", type=int, default=100_000)
    command.add_argument("--service", action="append", default=[],
                         help="include only this service; repeatable")
    command.add_argument("--strict", action="store_true",
                         help="fail on invalid rows instead of reporting them")
    command.add_argument("--format", choices=("json", "aggregate-json", "coverage-json", "ordering-json", "summary", "markdown", "sarif"),
                         default="json")
    command.add_argument("--output", type=Path,
                         help="write output atomically instead of stdout")
    command.add_argument("--fail-on", choices=("none", "warning", "critical"),
                         default="none")
    return command


def read_csv(path: Path, *, source_lines: list[int] | None = None) -> Iterator[Mapping | None]:
    with open_input(path, newline="") as stream:
        reader = csv.reader(stream, strict=True)
        columns = next(reader, None)
        if columns is None:
            raise ValueError("CSV is empty or has no header")
        if "service" not in columns or "latency_ms" not in columns:
            raise ValueError("CSV requires service and latency_ms columns")
        if any(not column.strip() for column in columns):
            raise ValueError("CSV header contains an empty column name")
        if len(columns) != len(set(columns)):
            raise ValueError("CSV contains duplicate column names")
        while True:
            start_line = reader.line_num + 1
            values = next(reader, None)
            if values is None:
                break
            if not values:
                continue
            if source_lines is not None:
                source_lines.append(start_line)
            # Keep one entry per physical record for audit/SARIF mapping.
            # Width mismatches are not recoverable by silently dropping columns
            # or substituting missing timestamp/request fields.
            yield dict(zip(columns, values)) if len(values) == len(columns) else None


def reject_nonstandard_json_number(token: str) -> None:
    raise ValueError(f"Non-standard JSON number: {token}")


def reject_duplicate_json_fields(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON field: {key}")
        result[key] = value
    return result


def read_jsonl(path: Path) -> Iterator[Mapping]:
    with open_input(path) as stream:
        for number, line in enumerate(stream, 1):
            if len(line.encode('utf-8')) > MAX_JSONL_LINE_BYTES:
                yield None
                continue
            if not line.strip():
                yield None
                continue
            try:
                value = json.loads(
                    line,
                    parse_constant=reject_nonstandard_json_number,
                    object_pairs_hook=reject_duplicate_json_fields,
                )
            except (json.JSONDecodeError, ValueError, RecursionError):
                yield None
                continue
            yield value


def read_input(
    path: Path, input_format: str, *, source_lines: list[int] | None = None,
) -> Iterator[Mapping | None]:
    if input_format == "csv":
        yield from read_csv(path, source_lines=source_lines)
    elif input_format == "jsonl":
        yield from read_jsonl(path)
    else:
        raise ValueError("unsupported input format")


def render(
    report, output_format: str, input_path: Path, input_format: str = "csv",
    *, source_lines: Sequence[int] | None = None,
) -> str:
    if output_format == "json":
        return json.dumps(report.as_dict(), indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    if output_format == "aggregate-json":
        return json.dumps(report.aggregate_dict(), indent=2, allow_nan=False) + "\n"
    if output_format == "coverage-json":
        return json.dumps(report.coverage_dict(), indent=2, allow_nan=False) + "\n"
    if output_format == "ordering-json":
        return json.dumps(report.ordering_dict(), indent=2, allow_nan=False) + "\n"
    if output_format == "summary":
        return render_summary(report)
    if output_format == "markdown":
        return render_markdown(report)
    if output_format == "sarif":
        return json.dumps(render_sarif(report, input_path.name,
                                            line_offset=1 if input_format == "csv" else 0,
                                            source_lines=source_lines),
                          indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    raise ValueError("unsupported output format")


def output_snapshot(destination: Path) -> tuple | None:
    """Allow a new path or an ordinary file with a single physical link."""
    try:
        info = destination.lstat()
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError("output must be a regular file without symbolic or multiple physical links")
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def safe_write(destination: Path, content: str, input_path: Path) -> None:
    temporary = None
    try:
        if not destination.parent.is_dir():
            raise ValueError("output parent directory does not exist")
        original = output_snapshot(destination)
        if destination.resolve() == input_path.resolve():
            raise ValueError("output must not overwrite the input file")
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=destination.parent,
            prefix=".incident-",
            suffix=".tmp",
            delete=False,
        ) as stream:
            temporary = Path(stream.name)
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        if output_snapshot(destination) != original:
            raise ValueError("output changed during report preparation")
        if original is None:
            # Publish new reports only if the destination is still absent.
            # The preceding snapshot is not atomic with replacement.
            try:
                os.link(temporary, destination)
            except FileExistsError as exc:
                raise ValueError("output changed during report preparation") from exc
        else:
            temporary.replace(destination)
            temporary = None
    except OSError as exc:
        raise ValueError("unable to write output report") from exc
    finally:
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError as exc:
                raise ValueError("unable to clean up temporary report") from exc


def run(argv: list[str] | None = None) -> int:
    command = parser()
    args = command.parse_args(argv)
    try:
        config = AnalysisConfig(
            method=args.method,
            threshold=args.threshold,
            min_samples=args.min_samples,
            window_size=args.window_size,
            cooldown_seconds=args.cooldown_seconds,
            services=tuple(args.service),
            strict=args.strict,
            max_rows=args.max_rows,
        )
        config.validate()
        source_lines = [] if args.format == "sarif" and args.input_format == "csv" else None
        rows = read_input(args.input, args.input_format, source_lines=source_lines)
        report = analyze_incidents(rows, config)
        content = render(report, args.format, args.input, args.input_format, source_lines=source_lines)
        if args.output:
            safe_write(args.output, content, args.input)
        else:
            sys.stdout.write(content)
        return 3 if report.has_incidents(args.fail_on) else 0
    except (OSError, UnicodeError, csv.Error, ValueError, OverflowError) as error:
        command.exit(2, f"incident analysis error: {error}\n")


if __name__ == "__main__":
    raise SystemExit(run())
