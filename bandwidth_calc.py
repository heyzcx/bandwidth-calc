#!/usr/bin/env python3
"""Bandwidth / transfer-time calculator (zero dependencies).

Answers the questions that come up when sizing a VPS or a backup job:
  * How long will this file take at this link speed?
  * What speed do I need to finish within a deadline?
  * How much of a monthly transfer allowance does a daily job eat?

Sizes accept decimal (KB/MB/GB/TB) and binary (KiB/MiB/GiB/TiB) units.
Speeds accept bit rates (Kbps/Mbps/Gbps) and byte rates (KB/s, MB/s, MiB/s).
"""
import argparse
import re
import sys

SIZE_UNITS = {
    "b": 1,
    "kb": 10**3, "mb": 10**6, "gb": 10**9, "tb": 10**12, "pb": 10**15,
    "kib": 1024, "mib": 1024**2, "gib": 1024**3, "tib": 1024**4, "pib": 1024**5,
    "k": 10**3, "m": 10**6, "g": 10**9, "t": 10**12,
}
BIT_UNITS = {"bps": 1, "kbps": 10**3, "mbps": 10**6, "gbps": 10**9, "tbps": 10**12}
BYTE_RATE_UNITS = {
    "b/s": 1, "kb/s": 10**3, "mb/s": 10**6, "gb/s": 10**9, "tb/s": 10**12,
    "kib/s": 1024, "mib/s": 1024**2, "gib/s": 1024**3,
}
TIME_UNITS = {"s": 1, "sec": 1, "m": 60, "min": 60, "h": 3600, "hr": 3600,
              "d": 86400, "day": 86400, "w": 604800}

_NUM = r"([0-9]*\.?[0-9]+)\s*([a-z/]+)?"


def _parse(value, units, what, default_unit):
    m = re.fullmatch(_NUM, value.strip().lower())
    if not m:
        raise ValueError(f"cannot parse {what}: {value!r}")
    number = float(m.group(1))
    unit = m.group(2) or default_unit
    if unit not in units:
        raise ValueError(f"unknown {what} unit {unit!r} in {value!r}; "
                         f"expected one of {', '.join(sorted(units))}")
    return number * units[unit]


def parse_size(value):
    """Return size in bytes. Bare numbers are bytes."""
    return _parse(value, SIZE_UNITS, "size", "b")


def parse_speed(value):
    """Return speed in bits per second. Bare numbers are Mbps."""
    text = value.strip().lower()
    m = re.fullmatch(_NUM, text)
    if not m:
        raise ValueError(f"cannot parse speed: {value!r}")
    unit = m.group(2)
    if unit is None:
        return float(m.group(1)) * BIT_UNITS["mbps"]
    if unit in BIT_UNITS:
        return float(m.group(1)) * BIT_UNITS[unit]
    if unit in BYTE_RATE_UNITS:
        return float(m.group(1)) * BYTE_RATE_UNITS[unit] * 8
    raise ValueError(f"unknown speed unit {unit!r} in {value!r}; expected "
                     "Kbps/Mbps/Gbps or KB/s, MB/s, MiB/s")


def parse_duration(value):
    """Return duration in seconds. Bare numbers are seconds."""
    return _parse(value, TIME_UNITS, "duration", "s")


def fmt_duration(seconds):
    if seconds < 60:
        return f"{seconds:.1f}s"
    if seconds < 3600:
        return f"{int(seconds // 60)}m {seconds % 60:.0f}s"
    if seconds < 86400:
        return f"{int(seconds // 3600)}h {int(seconds % 3600 // 60)}m"
    return f"{seconds / 86400:.2f} days"


def fmt_size(num_bytes):
    for unit, factor in (("TB", 10**12), ("GB", 10**9), ("MB", 10**6), ("KB", 10**3)):
        if abs(num_bytes) >= factor:
            return f"{num_bytes / factor:.2f} {unit}"
    return f"{num_bytes:.0f} B"


def fmt_speed(bits_per_sec):
    for unit, factor in (("Gbps", 10**9), ("Mbps", 10**6), ("Kbps", 10**3)):
        if abs(bits_per_sec) >= factor:
            return f"{bits_per_sec / factor:.2f} {unit}"
    return f"{bits_per_sec:.0f} bps"


def transfer_seconds(size_bytes, speed_bps, efficiency=1.0):
    if speed_bps <= 0:
        raise ValueError("speed must be positive")
    return size_bytes * 8 / (speed_bps * efficiency)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Estimate transfer time, required speed, and monthly "
                    "transfer-allowance usage.")
    parser.add_argument("--size", required=True,
                        help="file/job size, e.g. 500MB, 2GiB, 1.5TB")
    parser.add_argument("--speed",
                        help="link speed, e.g. 100Mbps, 1Gbps, 50MB/s (bare = Mbps)")
    parser.add_argument("--deadline",
                        help="finish within this time, e.g. 30m, 2h, 1d")
    parser.add_argument("--efficiency", type=float, default=0.95,
                        help="usable fraction of line rate (default 0.95, "
                             "accounts for protocol overhead)")
    parser.add_argument("--per-day", type=float, default=1,
                        help="runs per day for the monthly estimate (default 1)")
    parser.add_argument("--allowance",
                        help="monthly transfer allowance, e.g. 1TB, 20TB")
    args = parser.parse_args(argv)

    if not 0 < args.efficiency <= 1:
        parser.error("--efficiency must be in (0, 1]")
    if not args.speed and not args.deadline:
        parser.error("give --speed, --deadline, or both")

    try:
        size = parse_size(args.size)
        print(f"Size:            {fmt_size(size)} ({size:,.0f} bytes)")

        if args.speed:
            speed = parse_speed(args.speed)
            secs = transfer_seconds(size, speed, args.efficiency)
            print(f"Speed:           {fmt_speed(speed)} "
                  f"(effective {fmt_speed(speed * args.efficiency)} "
                  f"at {args.efficiency:.0%} efficiency)")
            print(f"Transfer time:   {fmt_duration(secs)} ({secs:,.1f}s)")

        if args.deadline:
            window = parse_duration(args.deadline)
            need = size * 8 / (window * args.efficiency)
            print(f"Deadline:        {fmt_duration(window)}")
            print(f"Required speed:  {fmt_speed(need)} line rate "
                  f"({fmt_size(need / 8)}/s)")

        monthly = size * args.per_day * 30
        print(f"Monthly volume:  {fmt_size(monthly)} "
              f"({args.per_day:g} run(s)/day x 30 days)")
        if args.allowance:
            allowance = parse_size(args.allowance)
            pct = monthly / allowance * 100 if allowance else float("inf")
            verdict = "within allowance" if monthly <= allowance else "OVER allowance"
            print(f"Allowance:       {fmt_size(allowance)} -> {pct:.1f}% used, {verdict}")
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
