"""Poll an OHLC CSV for changes and run bounded historical research."""
import hashlib
import io
import math
import sys
import time
from pathlib import Path

from .data import parse_csv
from .research_agent import run_research, save_report


def watch_research(csv_path, report_path, *, cycles=3, train_bars=120, test_bars=40,
                   config=None, poll_seconds=30, max_runs=0):
    if not math.isfinite(poll_seconds) or poll_seconds < 1 or max_runs < 0:
        raise ValueError("poll_seconds must be at least 1 and max_runs nonnegative")
    if not 1 <= cycles <= 100 or train_bars < 1 or test_bars < 2:
        raise ValueError("Invalid cycle or window settings")
    source, destination = Path(csv_path), Path(report_path)
    if source.resolve() == destination.resolve():
        raise ValueError("Report path must differ from the input CSV")
    seen = None
    completed = 0
    try:
        while not max_runs or completed < max_runs:
            try:
                raw = source.read_bytes()
            except OSError as exc:
                print(f"Waiting for CSV: {exc}", file=sys.stderr, flush=True)
                time.sleep(poll_seconds)
                continue
            digest = hashlib.sha256(raw).hexdigest()
            if digest != seen:
                seen = digest
                try:
                    bars = parse_csv(io.StringIO(raw.decode("utf-8-sig"), newline=""))
                    report = run_research(bars, cycles=cycles, train_bars=train_bars,
                                          test_bars=test_bars, config=config)
                    report["data_source"] = "csv"
                    report["input_sha256"] = digest
                    output = destination.with_name(
                        f"{destination.stem}-{digest[:12]}{destination.suffix or '.json'}")
                    if output.resolve() == source.resolve():
                        raise ValueError("Report path collides with input CSV")
                    save_report(report, output)
                    completed += 1
                    print(f"Research run {completed}: {output}", flush=True)
                except (ValueError, UnicodeError, OSError) as exc:
                    print(f"Skipping CSV snapshot: {exc}", file=sys.stderr, flush=True)
            if not max_runs or completed < max_runs:
                time.sleep(poll_seconds)
    except KeyboardInterrupt:
        print("Research watch stopped.", flush=True)
    return completed
