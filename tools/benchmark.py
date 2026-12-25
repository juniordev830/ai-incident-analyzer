"""Local synthetic benchmark, no operational data."""
from pathlib import Path
from statistics import median
from time import perf_counter
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from incident_engine import analyze_incidents

for n in (10, 1000, 5000):
    rows = [{"service": "sample", "latency_ms": 100 + i % 5} for i in range(n)]
    times = []
    for _ in range(4):
        start = perf_counter()
        report = analyze_incidents(rows)
        times.append(1000 * (perf_counter() - start))
        assert report.accepted == n
    print(n, f"{median(times[1:]):.3f} ms")
