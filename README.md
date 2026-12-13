# bandwidth-calc

Zero-dependency Python CLI that answers the bandwidth questions that come up
when sizing a VPS, a backup job, or a file transfer:

- How long will this file take at this link speed?
- What speed do I need to finish within a deadline?
- How much of a monthly transfer allowance does a daily job eat?

It applies a configurable efficiency factor (default 95%) to account for
protocol overhead, so estimates are closer to what you actually see than the
raw line rate.

## Install

No dependencies. Requires Python 3.8+.

```bash
git clone https://github.com/heyzcx/bandwidth-calc.git
cd bandwidth-calc
```

## Usage

Sizes accept decimal (`KB/MB/GB/TB`) and binary (`KiB/MiB/GiB/TiB`) units.
Speeds accept bit rates (`Kbps/Mbps/Gbps`) and byte rates (`KB/s`, `MB/s`,
`MiB/s`); a bare number means Mbps. Deadlines accept `s/m/h/d/w`
(e.g. `30m`, `2h`, `1d`).

```bash
# How long does a 2 GiB backup take on a 100 Mbps link?
python3 bandwidth_calc.py --size 2GiB --speed 100Mbps

# What speed finishes 500 GB within 12 hours?
python3 bandwidth_calc.py --size 500GB --deadline 12h

# Daily 20 GB sync against a 1 TB monthly allowance
python3 bandwidth_calc.py --size 20GB --speed 1Gbps --allowance 1TB

# Twice a day, assume only 80% of line rate is usable
python3 bandwidth_calc.py --size 5GB --speed 200Mbps --per-day 2 --efficiency 0.8
```

## Example output

```
$ python3 bandwidth_calc.py --size 2GiB --speed 100Mbps --allowance 1TB
Size:            2.15 GB (2,147,483,648 bytes)
Speed:           100.00 Mbps (effective 95.00 Mbps at 95% efficiency)
Transfer time:   3m 1s (180.8s)
Monthly volume:  64.42 GB (1 run(s)/day x 30 days)
Allowance:       1.00 TB -> 6.4% used, within allowance
```

## Options

| Flag | Meaning |
| --- | --- |
| `--size` | File/job size (required), e.g. `500MB`, `2GiB`, `1.5TB` |
| `--speed` | Link speed, e.g. `100Mbps`, `1Gbps`, `50MB/s` |
| `--deadline` | Finish within this time, e.g. `30m`, `2h` |
| `--efficiency` | Usable fraction of line rate (default `0.95`) |
| `--per-day` | Runs per day for the monthly estimate (default `1`) |
| `--allowance` | Monthly transfer allowance, e.g. `1TB`, `20TB` |

Give `--speed`, `--deadline`, or both.
