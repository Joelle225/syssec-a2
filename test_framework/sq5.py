#!/usr/bin/env python3
"""SQ5: how much do self-measurements delay a periodic application task?

Runs on the laptop, talks to the Pico over USB serial. For every configuration
(baseline, attested size sweep, T_M sweep) it resets the app task's lateness
stats, lets the Pico run for a fixed time and saves the stats as one CSV row.

Usage:
    python3 test_framework/sq5_sweep.py              # full sweep, about 75 min
    python3 test_framework/sq5_sweep.py --quick      # 10 s runs, 1 repetition
    python3 test_framework/sq5_sweep.py --port /dev/cu.usbmodem1401

Close picocom first, only one program can use the serial port.
"""

import argparse
import csv
import glob
import os
import subprocess
import sys
import time

import serial

# App task period in microseconds (the default in periodic_app_task.h). Sent
# to the Pico at the start so every run uses the same value
APP_PERIOD_US = 10000

# T_M values are on purpose not multiples of the app period (10 ms). Each
# measurement then starts 1 ms later in the app's schedule, so a run covers
# every phase and sees the real worst case. With a T_M of exactly 5000 ms every
# measurement starts right after an app run, which is the mildest case.
FIXED_INTERVAL_MS = 5001
FIXED_HASHED_LEN = 64 * 1024

SIZES_KB = [16, 32, 64, 128, 256, 512]
INTERVALS_MS = [501, 1001, 2001, 5001, 10001]

RESULTS_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")

CSV_COLUMNS = [
    "repetition", "kind", "hashed_len", "interval_ms", "run_s",
    "count", "mean_us", "variance_us2", "max_us", "missed_runs",
    "measurements", "mean_duration_us", "max_duration_us",
]


class Pico:
    """Sends commands to the Pico and reads its replies over USB serial."""

    def __init__(self, port, raw_log):
        # USB serial ignores the baud rate, 115200 is just a valid value.
        # timeout: readline gives up after 0.5 s without a full line
        self.serial = serial.Serial(port, 115200, timeout=0.5)
        self.raw_log = raw_log
        self.durations = []  # duration_us of every measured line since cleared

    def read_line(self):
        """Reads one line. Measured lines are stored and not returned."""
        line = self.serial.readline()
        if not line:
            return None
        text = line.decode(errors="replace").strip()
        if not text:
            return None

        self.raw_log.write(f"{time.time():.6f} < {text}\n")

        # measured,seq,hashed_len,timestamp,duration,hash,hmac
        if text.startswith("measured,"):
            self.durations.append(int(text.split(",")[4]))
            return None
        return text

    def command(self, cmd, expect, timeout_s=5):
        """Sends cmd and returns the first reply line starting with expect."""
        self.raw_log.write(f"{time.time():.6f} > {cmd}\n")
        self.serial.write((cmd + "\n").encode())

        deadline = time.monotonic() + timeout_s
        while time.monotonic() < deadline:
            text = self.read_line()
            if text is None:
                continue
            if text.startswith("error,"):
                raise RuntimeError(f"Pico refused '{cmd}': {text}")
            if text.startswith(expect):
                return text
            # Anything else is unrelated output, skip it
        raise TimeoutError(f"No reply to '{cmd}' within {timeout_s} s")

    def wait(self, seconds):
        """Keeps reading (and storing measured lines) for the given time."""
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            self.read_line()


def find_port():
    """The Pico's USB serial port: /dev/cu.usbmodem* on macOS, ttyACM* on Linux."""
    ports = glob.glob("/dev/cu.usbmodem*") + glob.glob("/dev/ttyACM*")
    if not ports:
        sys.exit("No Pico found. Is it plugged in? Use --port to choose one.")
    return ports[0]


def make_configs():
    """(kind, hashed_len, interval_ms) for every run of one repetition."""
    configs = [("baseline", None, None)]
    for kb in SIZES_KB:
        configs.append(("size", kb * 1024, FIXED_INTERVAL_MS))
    for interval_ms in INTERVALS_MS:
        configs.append(("interval", FIXED_HASHED_LEN, interval_ms))
    return configs


def run_once(pico, kind, hashed_len, interval_ms, run_s):
    """Sets up one configuration, runs it for run_s seconds, returns its stats."""
    # Off first, so the parameters change while nothing is measured
    pico.command("measuring off", "Stopped measurment")

    if kind != "baseline":
        pico.command(f"set_hashed_len {hashed_len}", "done")
        pico.command(f"set_interval {interval_ms}", "done")
        pico.command("measuring on", "Started measurment")

    # Check that the Pico really uses these settings: params,interval,len,enabled
    params = pico.command("params", "params,").split(",")
    enabled = params[3] == "1"
    if enabled != (kind != "baseline"):
        raise RuntimeError(f"Measuring should be {'off' if kind == 'baseline' else 'on'}: {params}")
    if kind != "baseline" and (int(params[1]) != interval_ms or int(params[2]) != hashed_len):
        raise RuntimeError(f"Parameters were not applied: {params}")

    # Start counting from here
    pico.command("reset", "done")
    pico.durations = []
    pico.wait(run_s)

    # stats,count,mean,variance,max_lateness,missed_runs
    stats = pico.command("stats", "stats,").split(",")
    if len(stats) < 6:
        raise RuntimeError(f"The app task did not run: {stats}")

    durations = pico.durations
    return {
        "kind": kind,
        "hashed_len": hashed_len if hashed_len is not None else "",
        "interval_ms": interval_ms if interval_ms is not None else "",
        "run_s": run_s,
        "count": int(stats[1]),
        "mean_us": float(stats[2]),
        "variance_us2": float(stats[3]),
        "max_us": int(stats[4]),
        "missed_runs": int(stats[5]),
        "measurements": len(durations),
        "mean_duration_us": round(sum(durations) / len(durations), 1) if durations else "",
        "max_duration_us": max(durations) if durations else "",
    }


def save_parameters(folder, args, port):
    """Writes down everything needed to repeat this experiment."""
    try:
        commit = subprocess.run(["git", "describe", "--always", "--dirty"],
                                capture_output=True, text=True).stdout.strip()
    except OSError:
        commit = "unknown"

    with open(os.path.join(folder, "parameters.txt"), "w") as file:
        file.write(f"date: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        file.write(f"firmware commit: {commit}\n")
        file.write(f"port: {port}\n")
        file.write(f"app period us: {APP_PERIOD_US}\n")
        file.write(f"run s: {args.run_s}\n")
        file.write(f"repetitions: {args.reps}\n")
        file.write(f"sizes kb (at T_M {FIXED_INTERVAL_MS} ms): {SIZES_KB}\n")
        file.write(f"intervals ms (at {FIXED_HASHED_LEN} bytes): {INTERVALS_MS}\n")


def main():
    parser = argparse.ArgumentParser(description="SQ5 application interference sweep")
    parser.add_argument("--port", help="serial port (default: first Pico found)")
    parser.add_argument("--run-s", type=int, default=120, help="seconds per run (default 120)")
    parser.add_argument("--reps", type=int, default=3, help="repetitions (default 3)")
    parser.add_argument("--quick", action="store_true", help="10 s runs, 1 repetition, to test the script")
    args = parser.parse_args()
    if args.quick:
        args.run_s, args.reps = 10, 1

    port = args.port or find_port()
    configs = make_configs()
    total_min = len(configs) * args.reps * args.run_s / 60
    print(f"{len(configs)} configurations x {args.reps} repetitions x {args.run_s} s "
          f"= about {total_min:.0f} min")

    folder = os.path.join(RESULTS_FOLDER, "sq5_" + time.strftime("%Y-%m-%d_%H-%M-%S"))
    os.makedirs(folder)
    save_parameters(folder, args, port)

    with open(os.path.join(folder, "raw.log"), "w") as raw_log, \
         open(os.path.join(folder, "runs.csv"), "w", newline="") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=CSV_COLUMNS)
        writer.writeheader()

        pico = Pico(port, raw_log)
        pico.serial.reset_input_buffer()  # drop old output from before we connected
        pico.command(f"set_period {APP_PERIOD_US}", "done")

        try:
            for rep in range(1, args.reps + 1):
                for kind, hashed_len, interval_ms in configs:
                    print(f"[rep {rep}] {kind:8} hashed_len={hashed_len} "
                          f"interval_ms={interval_ms} ...", end=" ", flush=True)
                    row = run_once(pico, kind, hashed_len, interval_ms, args.run_s)
                    row["repetition"] = rep
                    writer.writerow(row)
                    csv_file.flush()  # keep finished runs even if we crash later
                    print(f"max {row['max_us']} us, mean {row['mean_us']:.1f} us, "
                          f"missed {row['missed_runs']}")
        except KeyboardInterrupt:
            print("\nStopped. Finished runs are saved.")
        finally:
            # Leave the Pico measuring again, as after a reboot
            pico.command("measuring on", "Started measurment")
            pico.serial.close()

    print(f"Results in {folder}")


if __name__ == "__main__":
    main()