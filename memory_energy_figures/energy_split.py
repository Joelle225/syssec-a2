# SQ2 and SQ3: energy split and battery life 
# SQ2: for a few (T_M, T_C) pairs, how much energy per hour goes to measuring, collecting and idling
# SQ3: how long a battery lasts for different T_M
# measured: measure_ms 
# estimated: all power numbers, COLLECTION_MS, the battery

import csv
import os
import sys

import matplotlib.pyplot as plt

import energy

# attested size
HASHED_LEN = 65536

# @todo estimated
COLLECTION_MS = 5

# a normal no losses battery
BATTERY_MAH = 2000
BATTERY_V = 3.7

# pairs for the bar chart
combos = [(1000, 10), (1000, 60), (10000, 60), (60000, 600)]

# T_M values for the battery chart
battery_tm_list = [100, 250, 500, 1000, 2000, 5000, 10000, 30000, 60000]
BATTERY_TC_S = 60

# 1 hour in ms
HOUR_MS = 3600 * 1000

# folder of this script, files go next to it
here = os.path.dirname(os.path.abspath(__file__))


def read_measure_ms(log_path):
    times = energy.read_log(log_path)

    # average
    total = 0
    count = 0
    for size, measure_ms in times:
        if size == HASHED_LEN:
            total = total + measure_ms
            count = count + 1

    if count == 0:
        return None

    measure_ms = total / count
    return measure_ms


def energy_hour(power, measure_ms, tm_ms, tc_s, idle_state):
    measures_per_hour = HOUR_MS / tm_ms
    collects_per_hour = 3600 / tc_s

    measure_time = measures_per_hour * measure_ms
    collect_time = collects_per_hour * COLLECTION_MS

    # hour pico waits
    idle_ms = HOUR_MS - measure_time - collect_time
    if idle_ms < 0:
        idle_ms = 0

    measure_mj = energy.energy_mj(power["active"], measure_time)
    collect_mj = energy.energy_mj(power["usb_send"], collect_time)
    idle_mj = energy.energy_mj(power[idle_state], idle_ms)

    return measure_mj, collect_mj, idle_mj


def battery_hours(total_mj):
    # battery energy in mJ: mAh x V = mWh, x 3600 = mJ
    battery_mj = BATTERY_MAH * BATTERY_V * 3600

    # total_mj is the energy of 1 hour
    hours = battery_mj / total_mj
    return hours


def printing(rows, measure_ms):
    print(f"ENERGY PER HOUR, size {HASHED_LEN} bytes, measure {measure_ms:.3f} ms (measured)")
    print(f"collection {COLLECTION_MS} ms and all power numbers are ESTIMATED")
    print(f"  {'T_M ms':>7} {'T_C s':>6} {'measure mJ':>11} {'collect mJ':>11} {'idle mJ':>10} {'measure %':>10} {'collect %':>10} {'idle %':>7}")
    for row in rows:
        tm_ms = row[0]
        tc_s = row[1]
        measure_mj = row[2]
        collect_mj = row[3]
        idle_mj = row[4]
        total_mj = measure_mj + collect_mj + idle_mj
        print(f"  {tm_ms:7} {tc_s:6} {measure_mj:11.1f} {collect_mj:11.1f} {idle_mj:10.1f} {measure_mj * 100 / total_mj:9.2f}% {collect_mj * 100 / total_mj:9.2f}% {idle_mj * 100 / total_mj:6.2f}%")
    print()


def make_bar_chart(rows, figure_path):
    labels = []
    measure_list = []
    collect_list = []
    idle_list = []

    for row in rows:
        labels.append(f"T_M {row[0]} ms\nT_C {row[1]} s")
        # J 
        measure_list.append(row[2] / 1000)
        collect_list.append(row[3] / 1000)
        idle_list.append(row[4] / 1000)

    # collect and idle start
    collect_bottom = []
    idle_bottom = []
    for i in range(len(rows)):
        collect_bottom.append(measure_list[i])
        idle_bottom.append(measure_list[i] + collect_list[i])

    plt.figure(figsize=(8, 5))
    plt.bar(labels, measure_list, label="measuring")
    plt.bar(labels, collect_list, bottom=collect_bottom, label="collecting")
    plt.bar(labels, idle_list, bottom=idle_bottom, label="idling")
    plt.ylabel("energy per hour (J)")
    plt.title(f"SQ2: energy split per hour ({HASHED_LEN} bytes attested)")
    plt.legend()
    plt.tight_layout()
    plt.savefig(figure_path)
    plt.close()
    print(f"Saved the bar chart in {figure_path}")


def make_battery_chart(power, measure_ms, figure_path):
    built_hours = []
    sleep_hours = []

    for tm_ms in battery_tm_list:
        # the pico never sleeps
        measure_mj, collect_mj, idle_mj = energy_hour(power, measure_ms, tm_ms, BATTERY_TC_S, "idle")
        built_hours.append(battery_hours(measure_mj + collect_mj + idle_mj))

        # what if sleep while idle
        measure_mj, collect_mj, idle_mj = energy_hour(power, measure_ms, tm_ms, BATTERY_TC_S, "sleep")
        sleep_hours.append(battery_hours(measure_mj + collect_mj + idle_mj))

    plt.figure(figsize=(8, 5))
    plt.plot(battery_tm_list, built_hours, marker="o", label="as built (never sleeps)")
    plt.plot(battery_tm_list, sleep_hours, marker="o", label="if it slept while idle")
    plt.xscale("log")
    plt.yscale("log")
    plt.xlabel("T_M (ms)")
    plt.ylabel("battery life (hours)")
    plt.title(f"SQ3: battery life, {BATTERY_MAH} mAh at {BATTERY_V} V, T_C {BATTERY_TC_S} s")
    plt.legend()
    plt.grid(True)
    plt.tight_layout()
    plt.savefig(figure_path)
    plt.close()
    print(f"Saved the battery chart in {figure_path}")

    print("BATTERY LIFE (hours)")
    for i in range(len(battery_tm_list)):
        print(f"  T_M {battery_tm_list[i]:6} ms: as built {built_hours[i]:8.1f}   if it slept {sleep_hours[i]:8.1f}")
    print()


def save_csv(rows, csv_path):
    csv_file = open(csv_path, "w", newline="")
    writer = csv.writer(csv_file)
    writer.writerow(["tm_ms", "tc_s", "measure_mj", "collect_mj", "idle_mj", "battery_hours"])
    for row in rows:
        total_mj = row[2] + row[3] + row[4]
        writer.writerow([row[0], row[1], round(row[2], 3), round(row[3], 3), round(row[4], 3), round(battery_hours(total_mj), 1)])
    csv_file.close()
    print(f"Saved the table in {csv_path}")


# FAKE TEST
fake_log = [
    "1765000000.000000 measure_time,65536,28000",
]


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: py memory_energy_figures/energy_split.py test_framework/pico_log.txt")
        print("   or: py memory_energy_figures/energy_split.py --fake")
        sys.exit(1)

    power = energy.read_power(os.path.join(here, "power_numbers.csv"))

    if sys.argv[1] == "--fake":
        log_path = os.path.join(here, "fake_log.txt")
        fake_file = open(log_path, "w")
        for line in fake_log:
            fake_file.write(f"{line}\n")
        fake_file.close()
    else:
        log_path = sys.argv[1]

    measure_ms = read_measure_ms(log_path)
    if measure_ms is None:
        print(f"no measure_time line for {HASHED_LEN} bytes in {log_path}")
        sys.exit(1)

    rows = []
    for tm_ms, tc_s in combos:
        measure_mj, collect_mj, idle_mj = energy_hour(power, measure_ms, tm_ms, tc_s, "idle")
        rows.append([tm_ms, tc_s, measure_mj, collect_mj, idle_mj])

    printing(rows, measure_ms)
    make_bar_chart(rows, os.path.join(here, "sq2_energy_split.png"))
    make_battery_chart(power, measure_ms, os.path.join(here, "sq3_battery_life.png"))
    save_csv(rows, os.path.join(here, "energy_split.csv"))
