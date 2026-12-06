#!/usr/bin/env python3
"""SQ5 analysis: turns runs.csv from sq5.py into a summary table and plots.

Usage:
    python3 test_framework/sq5_analyse.py                       # newest results folder
    python3 test_framework/sq5_analyse.py test_framework/results/sq5_<date>

Writes into the same folder:
    summary.csv, summary.md   one row per configuration, averaged over repetitions
    sq5_size.png/.pdf         lateness against attested size (fixed T_M)
    sq5_interval.png/.pdf     lateness against T_M (fixed size)
"""

import csv
import glob
import math
import os
import sys
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")  # only write files, never open a window
import matplotlib.pyplot as plt

RESULTS_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")

MEASURED_COLOUR = "#257de0"
PREDICTED_COLOUR = "#666666"
BASELINE_COLOUR = "#9c9c9c"


def mean(values):
    return sum(values) / len(values)


def load_runs(path):
    """Reads runs.csv, converts the numbers, adds the jitter (std deviation)."""
    runs = []
    with open(path, newline="") as file:
        for row in csv.DictReader(file):
            run = {
                "kind": row["kind"],
                "hashed_len": int(row["hashed_len"]) if row["hashed_len"] else None,
                "interval_ms": int(row["interval_ms"]) if row["interval_ms"] else None,
                "count": int(row["count"]),
                "mean_us": float(row["mean_us"]),
                "jitter_us": math.sqrt(float(row["variance_us2"])),
                "max_us": int(row["max_us"]),
                "missed_runs": int(row["missed_runs"]),
                "measurements": int(row["measurements"]),
                "duration_us": float(row["mean_duration_us"]) if row["mean_duration_us"] else None,
            }
            runs.append(run)
    return runs


def summarise(runs):
    """One entry per configuration: mean, min and max over the repetitions."""
    groups = defaultdict(list)
    for run in runs:
        groups[(run["kind"], run["hashed_len"], run["interval_ms"])].append(run)

    summary = []
    for (kind, hashed_len, interval_ms), reps in groups.items():
        entry = {"kind": kind, "hashed_len": hashed_len, "interval_ms": interval_ms,
                 "reps": len(reps)}
        for field in ["mean_us", "jitter_us", "max_us"]:
            values = [r[field] for r in reps]
            entry[field] = mean(values)
            entry[field + "_min"] = min(values)
            entry[field + "_max"] = max(values)

        measurements = sum(r["measurements"] for r in reps)
        entry["missed_per_measurement"] = (
            sum(r["missed_runs"] for r in reps) / measurements if measurements else 0.0)
        durations = [r["duration_us"] for r in reps if r["duration_us"] is not None]
        entry["duration_us"] = mean(durations) if durations else None
        summary.append(entry)
    return summary


def add_predictions(summary, baseline, app_period_us):
    """The model: max = D, mean = baseline + D^2 / (2 T_M), missed = D / P - 1."""
    for entry in summary:
        d = entry["duration_us"]
        if d is None:
            entry["pred_max_us"] = entry["pred_mean_us"] = entry["pred_missed"] = None
            continue
        t_m_us = entry["interval_ms"] * 1000
        entry["pred_max_us"] = d
        entry["pred_mean_us"] = baseline["mean_us"] + d * d / (2 * t_m_us)
        entry["pred_missed"] = max(d / app_period_us - 1, 0)


def write_tables(summary, folder):
    """summary.csv for further processing, summary.md to paste into the report."""
    columns = ["kind", "hashed_len", "interval_ms", "reps", "duration_us",
               "max_us", "max_us_min", "max_us_max", "pred_max_us",
               "mean_us", "mean_us_min", "mean_us_max", "pred_mean_us",
               "jitter_us", "missed_per_measurement", "pred_missed"]
    with open(os.path.join(folder, "summary.csv"), "w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(summary)

    def ms(us):
        if us is None:
            return "–"
        return f"{us / 1000:.1f}" if us >= 1000 else f"{us / 1000:.3f}"

    def num(value, digits=1):
        return "–" if value is None else f"{value:.{digits}f}"

    lines = [
        "| Setting | D (ms) | Max lateness (ms) | Max / D | Mean lateness (µs) | "
        "Predicted mean (µs) | Jitter, std (ms) | Missed runs per measurement |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for e in summary:
        if e["kind"] == "baseline":
            setting = "Baseline (no attestation)"
        elif e["kind"] == "size":
            setting = f"{e['hashed_len'] // 1024} KB, T_M {e['interval_ms']} ms"
        else:
            setting = f"T_M {e['interval_ms']} ms, {e['hashed_len'] // 1024} KB"
        ratio = "–" if e["duration_us"] is None else f"{e['max_us'] / e['duration_us']:.2f}"
        lines.append(
            f"| {setting} | {ms(e['duration_us'])} | {ms(e['max_us'])} | {ratio} | "
            f"{num(e['mean_us'])} | {num(e['pred_mean_us'])} | {ms(e['jitter_us'])} | "
            f"{num(e['missed_per_measurement'], 2)} |")
    with open(os.path.join(folder, "summary.md"), "w") as file:
        file.write("\n".join(lines) + "\n")
    print("\n".join(lines))


def error_bars(entries, field, scale):
    """Distance from the mean to the lowest and highest repetition."""
    low = [(e[field] - e[field + "_min"]) * scale for e in entries]
    high = [(e[field + "_max"] - e[field]) * scale for e in entries]
    return [low, high]


def plot_sweep(entries, baseline, x_field, x_scale, x_label, title, path):
    """Three panels (max, mean, jitter) against one swept parameter."""
    entries = sorted(entries, key=lambda e: e[x_field])
    x = [e[x_field] * x_scale for e in entries]

    panels = [
        # field, unit scale, y label, prediction field
        ("max_us", 1 / 1000, "Max lateness (ms)", "pred_max_us"),
        ("mean_us", 1, "Mean lateness (µs)", "pred_mean_us"),
        ("jitter_us", 1 / 1000, "Jitter, std of lateness (ms)", None),
    ]

    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2))
    for ax, (field, scale, y_label, pred_field) in zip(axes, panels):
        y = [e[field] * scale for e in entries]
        # Measured: dots with the spread over repetitions. Predicted: a line on
        # top, so it stays visible where it lies exactly on the dots
        ax.errorbar(x, y, yerr=error_bars(entries, field, scale), color=MEASURED_COLOUR,
                    marker="o", markersize=8, linestyle="none", capsize=3,
                    label="Measured (mean, min-max of 3 runs)", zorder=2)
        if pred_field:
            pred = [e[pred_field] * scale for e in entries]
            label = "Predicted: D" if pred_field == "pred_max_us" else "Predicted: 9 µs + D²/(2·T_M)"
            ax.plot(x, pred, color=PREDICTED_COLOUR, linestyle="--", linewidth=1.5,
                    label=label, zorder=3)
        # A log axis cannot show 0 (the baseline jitter), so only draw it if > 0
        if baseline[field] > 0:
            ax.axhline(baseline[field] * scale, color=BASELINE_COLOUR, linestyle=":",
                       linewidth=1.5, label="Baseline (no attestation)", zorder=1)
        else:
            ax.plot([], [], " ", label="Baseline (no attestation): 0")

        ax.set_xscale("log", base=2 if x_field == "hashed_len" else 10)
        ax.set_yscale("log")
        ax.set_xticks(x)
        # T_M is 1 ms above a round value (5001 ms), label it as the round value
        ax.set_xticklabels([f"{round(v, 1):g}" for v in x])
        ax.minorticks_off()
        ax.set_xlabel(x_label)
        ax.set_ylabel(y_label)
        ax.grid(True, color="#e5e5e5", linewidth=0.8)
        for side in ["top", "right"]:
            ax.spines[side].set_visible(False)
        ax.legend(frameon=False, fontsize=8, loc="best")

    fig.suptitle(title)
    fig.tight_layout()
    fig.savefig(path + ".png", dpi=200)
    fig.savefig(path + ".pdf")
    plt.close(fig)
    print(f"Saved {path}.png and .pdf")


def main():
    if len(sys.argv) > 1:
        folder = sys.argv[1]
    else:
        folders = sorted(glob.glob(os.path.join(RESULTS_FOLDER, "sq5_*")))
        if not folders:
            sys.exit("No results folder found, run sq5.py first.")
        folder = folders[-1]
    print(f"Analysing {folder}")

    runs = load_runs(os.path.join(folder, "runs.csv"))
    summary = summarise(runs)

    baseline = next(e for e in summary if e["kind"] == "baseline")
    add_predictions(summary, baseline, app_period_us=10000)
    write_tables(summary, folder)

    sizes = [e for e in summary if e["kind"] == "size"]
    intervals = [e for e in summary if e["kind"] == "interval"]
    plot_sweep(sizes, baseline, "hashed_len", 1 / 1024, "Attested size (KB)",
               f"Application task lateness against attested size (T_M = {sizes[0]['interval_ms']} ms)",
               os.path.join(folder, "sq5_size"))
    plot_sweep(intervals, baseline, "interval_ms", 1 / 1000, "Measurement interval T_M (s, +1 ms)",
               f"Application task lateness against T_M ({intervals[0]['hashed_len'] // 1024} KB attested)",
               os.path.join(folder, "sq5_interval"))


if __name__ == "__main__":
    main()