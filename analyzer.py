"""Statistical log latency anomaly detector, no ML claims or external telemetry."""
from __future__ import annotations
import argparse
import csv
import json
import math
import statistics
from pathlib import Path
from input_files import open_input

def analyze(rows: list[dict], threshold: float = 2.5, min_samples: int = 6) -> list[dict]:
    if isinstance(threshold, bool) or not isinstance(threshold, (int, float)) or not math.isfinite(threshold) or threshold <= 0:
        raise ValueError('invalid threshold')
    if isinstance(min_samples, bool) or not isinstance(min_samples, int) or not 2 <= min_samples <= 10000:
        raise ValueError('invalid minimum sample count')
    if not isinstance(rows, list) or len(rows) > 100_000:
        raise ValueError('rows must be a list with at most 100000 records')
    valid = []
    for row in rows:
        if not isinstance(row, dict) or isinstance(row.get('latency_ms'), bool):
            continue
        try: value = float(row['latency_ms'])
        except (KeyError, TypeError, ValueError, OverflowError): continue
        service = row.get('service', 'unknown')
        if not isinstance(service, str) or not service.strip() or len(service.strip()) > 100:
            continue
        if any(ord(character) < 32 or 127 <= ord(character) <= 159 or 0xD800 <= ord(character) <= 0xDFFF for character in service):
            continue
        if math.isfinite(value) and value >= 0: valid.append((service.strip(), value))
    by_service = {}
    for service, duration in valid: by_service.setdefault(service, []).append(duration)
    baselines = {}
    for service, samples in by_service.items():
        if len(samples) >= min_samples:
            mean = statistics.mean(samples)
            stddev = statistics.pstdev(samples)
            baselines[service] = (mean, stddev)
    output = []
    for service, duration in valid:
        if service not in baselines: continue
        mean, stddev = baselines[service]
        if stddev > 0 and duration > mean and (duration - mean) / stddev >= threshold:
            output.append({'service': service, 'latency_ms': duration, 'z_score': round((duration-mean)/stddev,3)})
    return output

def read_latency_csv(stream) -> list[dict]:
    """Read a CSV, rejecting missing fields instead of returning a misleading empty report."""
    reader = csv.DictReader(stream, strict=True)
    columns = reader.fieldnames
    if not columns:
        raise ValueError('CSV is empty or missing a header')
    if any(column is None or not column.strip() for column in columns):
        raise ValueError('CSV header contains an empty column name')
    if len(columns) != len(set(columns)):
        raise ValueError('CSV header contains duplicate column names')
    required = {'service', 'latency_ms'}
    missing = sorted(required.difference(columns))
    if missing:
        raise ValueError(f"missing required CSV columns: {', '.join(missing)}")
    rows = []
    for row in reader:
        if len(rows) >= 100_000:
            raise ValueError('CSV exceeds maximum 100000 records')
        if None in row or any(value is None for value in row.values()):
            raise ValueError(f'CSV row ending on line {reader.line_num} does not match the header')
        rows.append(row)
    return rows


def main():
    cli=argparse.ArgumentParser(description='Detect statistical high-latency anomalies')
    cli.add_argument('csv_file', help='CSV containing service,latency_ms')
    cli.add_argument('--threshold', type=float, default=2.5,
                     help='positive z-score threshold (default: 2.5)')
    cli.add_argument('--min-samples', type=int, default=6,
                     help='minimum samples per service to build a baseline (default: 6)')
    args=cli.parse_args()
    if not math.isfinite(args.threshold) or args.threshold <= 0:
        cli.error('threshold must be a positive finite number')
    if not 2 <= args.min_samples <= 10000:
        cli.error('min-samples must be between 2 and 10000')
    try:
        with open_input(Path(args.csv_file), newline='') as file:
            results=analyze(read_latency_csv(file), threshold=args.threshold, min_samples=args.min_samples)
    except (OSError, UnicodeError, csv.Error, ValueError) as error:
        cli.error(f'cannot read CSV: {error}')
    print(json.dumps({'anomalies':results},indent=2))

if __name__=='__main__': main()
